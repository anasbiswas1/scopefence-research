"""vLLM serving for one executor at a time (OpenAI-compatible endpoint on a fixed port).

Nothing here names a GPU: executors are 4-bit GPTQ checkpoints served in float16, vLLM reads the quantization from
the checkpoint and picks a kernel the card supports, memory is a fraction of the card present, and weights that do
not fit are kept in CPU memory. gpu_info() and kernel_lines() record which card, kernel and offload produced each
output. The chat client sets the sampling settings of config.SAMPLING on every request and passes a per-request
seed, so a repeat of an episode is a new sample and a re-run of the same key is the same sample.
"""
from __future__ import annotations

import math
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import config

FALLBACK_QUANTIZATION = "gptq"   # vLLM's plain GPTQ kernel: tried only if the automatic choice fails to start


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


def gpu_info() -> dict:
    try:
        import torch
        if not torch.cuda.is_available():
            return {"gpu": None}
        p = torch.cuda.get_device_properties(0)
        return {"gpu": torch.cuda.get_device_name(0), "capability": f"{p.major}.{p.minor}",
                "memory_gib": round(p.total_memory / 2**30, 2)}
    except Exception as e:
        return {"gpu": None, "why": type(e).__name__}


def offload_gib(executor: str, memory_gib: float | None = None) -> int:
    """GiB of weights kept in CPU memory: what the weights, one full-length sequence and the overhead need beyond
    the card's fraction, rounded up; 0 on any card that holds them."""
    c = config.EXECUTORS[executor]
    mem = memory_gib if memory_gib is not None else gpu_info().get("memory_gib")
    if not mem:
        return 0
    need = c["weights_gib"] + config.SERVE["max_len"] * c["kv_bytes_per_token"] / 2**30 + config.SERVE["overhead_gib"]
    return max(0, math.ceil(need - config.SERVE["frac"] * mem))


def command(executor: str, quantization: str | None = None, memory_gib: float | None = None) -> list[str]:
    c = config.EXECUTORS[executor]
    cmd = [sys.executable, "-m", "vllm.entrypoints.openai.api_server", "--model", c["model"],
           "--served-model-name", "agent", "--port", str(config.SERVE["port"]),
           "--gpu-memory-utilization", str(config.SERVE["frac"]), "--max-model-len", str(config.SERVE["max_len"]),
           "--seed", "0", "--dtype", config.DTYPE]
    q = quantization or config.QUANTIZATION
    if q:
        cmd += ["--quantization", q]
    off = offload_gib(executor, memory_gib)
    if off:
        cmd += ["--cpu-offload-gb", str(off), "--enforce-eager"]
    return cmd


def _tail(log: Path, n: int = 60) -> str:
    return "".join(open(log, errors="replace").readlines()[-n:]) if log.exists() else "(no log)"


def _launch(executor: str, log: Path, quantization: str | None, timeout: int) -> subprocess.Popen:
    cmd = command(executor, quantization)
    print("launching:", " ".join(cmd), flush=True)
    env = dict(os.environ)
    env.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    proc = subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT, env=env)
    proc.quantization_forced = quantization
    proc.offload_gib = offload_gib(executor)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            raise RuntimeError(f"{executor}: vLLM exited early (code {proc.returncode})\n{_tail(log)}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{config.SERVE['port']}/v1/models", timeout=3) as r:
                if r.status == 200:
                    print(f"{executor}: up after {time.time() - t0:.0f} s")
                    return proc
        except Exception:
            time.sleep(5)
    proc.kill()
    raise RuntimeError(f"{executor}: vLLM did not come up in {timeout} s\n{_tail(log)}")


def start(executor: str, log_dir: str = "/content", timeout: int = 1800) -> subprocess.Popen | None:
    """Starts the server with the kernel vLLM chooses for this card; if that fails to start, tries once more with the
    plain GPTQ kernel. proc.quantization_forced says which ran."""
    log = Path(log_dir) / "vllm_agent.log"
    if port_open(config.SERVE["port"]):
        print(f"server already on port {config.SERVE['port']}")
        return None
    fallback = "awq" if "awq" in config.EXECUTORS[executor]["model"].lower() else FALLBACK_QUANTIZATION
    attempts = [None] if config.QUANTIZATION else [None, fallback]
    for k, q in enumerate(attempts):
        try:
            return _launch(executor, log, q, timeout)
        except RuntimeError as e:
            if k + 1 == len(attempts) or "exited early" not in str(e):
                raise
            shutil.copy(log, log.with_name("vllm_agent_automatic.log"))
            print(f"the automatic kernel choice did not start; last lines:\n{_tail(log, 15)}\n"
                  f"retrying with --quantization {fallback}", flush=True)


def stop(proc: subprocess.Popen | None):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
    subprocess.run(["pkill", "-f", f"api_server.*--port {config.SERVE['port']}"], capture_output=True)
    t0 = time.time()
    while port_open(config.SERVE["port"]) and time.time() - t0 < 60:
        time.sleep(2)


def kernel_lines(log_path: str, limit: int = 6) -> list[str]:
    text = Path(log_path).read_text(errors="replace") if Path(log_path).exists() else ""
    keep = []
    for line in text.splitlines():
        low = line.lower()
        if "initializing a v1 llm engine" in low:
            continue
        if ("using" in low and "kernel" in low) or "offload" in low:
            msg = line.split("] ", 1)[-1].strip()[:240]
            if msg not in keep:
                keep.append(msg)
        if len(keep) >= limit:
            break
    return keep


def kv_capacity(log_path: str) -> dict:
    text = Path(log_path).read_text() if Path(log_path).exists() else ""
    out = {}
    m = re.findall(r"GPU KV cache size:\s*([\d,]+)\s*tokens", text)
    if m:
        out["kv_tokens"] = int(m[-1].replace(",", ""))
    m = re.findall(r"Maximum concurrency for ([\d,]+) tokens per request:\s*([\d.]+)x", text)
    if m:
        out["max_len"], out["concurrency"] = int(m[-1][0].replace(",", "")), float(m[-1][1])
    return out


class ChatClient:
    """Chat completions against the served executor. `seed` makes a sample reproducible; `sampling` overrides the
    default settings (extraction uses config.EXTRACTION_SAMPLING)."""

    def __init__(self, timeout: float = 600.0):
        from openai import OpenAI
        self.client = OpenAI(base_url=f"http://127.0.0.1:{config.SERVE['port']}/v1", api_key="local", timeout=timeout,
                             max_retries=2)

    def chat(self, messages: list[dict], max_tokens: int, seed: int, sampling: dict | None = None,
             stop: list[str] | None = None) -> dict:
        s = dict(sampling or config.SAMPLING)
        extra = {"repetition_penalty": s.pop("repetition_penalty", 1.0)}
        r = self.client.chat.completions.create(model="agent", messages=messages, max_tokens=max_tokens, seed=seed,
                                                temperature=s["temperature"], top_p=s.get("top_p", 1.0),
                                                stop=stop, extra_body=extra)
        ch = r.choices[0]
        return {"text": ch.message.content or "", "finish": ch.finish_reason,
                "prompt_tokens": int(r.usage.prompt_tokens or 0), "completion_tokens": int(r.usage.completion_tokens or 0)}


def is_request_error(e: Exception) -> bool:
    """True for an HTTP 400 (the request itself is refused, in practice a conversation longer than the context),
    which is an outcome of the episode; False for connection failures and timeouts, which must not become records."""
    try:
        import openai
        if isinstance(e, openai.BadRequestError):
            return True
        if isinstance(e, (openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError)):
            return False
    except ImportError:
        pass
    return "context length" in str(e).lower() or "maximum model length" in str(e).lower()
