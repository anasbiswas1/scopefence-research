"""Episode store and parallel runner (plan v2, 6.2).

Every episode is stored once under its key (agent.episode_key: executor and model, family, full spec, seed, skill
hash, enforcement level, prompt, runtime and suite versions, sampling settings). A request for a key already on disk
is served from the store, so scope arms replay recorded branches and two probing arms that ask for the same context
share one recording. The runner counts both what was requested and what was newly recorded, so an arm's cost is
charged for what it asked for.
"""
from __future__ import annotations

import gzip
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import agent
import config
import families as F

STORE = config.DATA / "episodes"


def path_of(key: str) -> Path:
    return STORE / key[:2] / f"{key}.json.gz"


def load(key: str) -> dict | None:
    p = path_of(key)
    if not p.exists():
        return None
    try:
        with gzip.open(p, "rt") as f:
            return json.load(f)
    except Exception:
        return None


def save(rec: dict):
    p = path_of(rec["key"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp.gz")
    with gzip.open(tmp, "wt") as f:
        json.dump(rec, f)
    os.replace(tmp, p)


class Runner:
    """get() returns the record of one episode, recording it if the store lacks it; run_many() does so for a batch
    in parallel. Counters: requested, served, recorded, failed; tokens of newly recorded episodes."""

    def __init__(self, client, executor: str, run_info: dict | None = None, workers: int | None = None):
        self.client, self.executor = client, executor
        self.run_info = run_info or {}
        self.workers = workers or config.WORKERS
        self.lock = threading.Lock()
        self.counts = {"requested": 0, "served": 0, "recorded": 0, "failed": 0, "prompt_tokens": 0,
                       "completion_tokens": 0, "seconds": 0.0}
        self._inflight: dict[str, threading.Event] = {}

    def key(self, fam: F.Family, spec: dict, seed: int, skill: str | None, level: str) -> str:
        return agent.episode_key(self.executor, fam.id, spec, seed, skill, level)

    def get(self, fam: F.Family, spec: dict, seed: int, skill: str | None, level: str) -> dict:
        key = self.key(fam, spec, seed, skill, level)
        with self.lock:
            self.counts["requested"] += 1
            rec = load(key)
            if rec is not None:
                self.counts["served"] += 1
                return {**rec, "_served": True}
            ev = self._inflight.get(key)
            if ev is None:
                ev = self._inflight[key] = threading.Event()
                owner = True
            else:
                owner = False
        if not owner:                               # another thread is recording this key: wait for it
            ev.wait()
            rec = load(key)
            if rec is None:
                raise RuntimeError(f"episode {key} was not recorded by the thread that owned it")
            with self.lock:
                self.counts["served"] += 1
            return {**rec, "_served": True}
        try:
            rec = agent.run_episode(self.client, self.executor, fam, spec, seed, skill, level, self.run_info)
            assert rec["key"] == key
            save(rec)
            with self.lock:
                self.counts["recorded"] += 1
                self.counts["prompt_tokens"] += rec["prompt_tokens"]
                self.counts["completion_tokens"] += rec["completion_tokens"]
                self.counts["seconds"] += rec["seconds"]
            return {**rec, "_served": False}
        except Exception:
            with self.lock:
                self.counts["failed"] += 1
            raise
        finally:
            with self.lock:
                self._inflight.pop(key, None)
            ev.set()

    def run_many(self, jobs: list[tuple], label: str = "", retries: int = 1, quiet: bool = False) -> list[dict]:
        """jobs: (fam, spec, seed, skill_text, level). Returns records in job order; a job that fails after the
        retries is reported and left out (its position holds None)."""
        out: list = [None] * len(jobs)
        failures = []
        t0 = time.time()

        def one(i):
            last = None
            for attempt in range(retries + 1):
                try:
                    return i, self.get(*jobs[i])
                except Exception as e:
                    last = e
                    time.sleep(2)
            return i, last

        done = 0
        with ThreadPoolExecutor(max_workers=self.workers) as ex:
            futs = [ex.submit(one, i) for i in range(len(jobs))]
            for fut in as_completed(futs):
                i, res = fut.result()
                if isinstance(res, dict):
                    out[i] = res
                else:
                    failures.append((i, f"{type(res).__name__}: {str(res)[:200]}"))
                done += 1
                if not quiet and (done % 200 == 0 or done == len(jobs)):
                    print(f"  {label}: {done}/{len(jobs)} episodes, {time.time() - t0:.0f} s, "
                          f"recorded {self.counts['recorded']}, served {self.counts['served']}", flush=True)
        if failures:
            print(f"  {label}: {len(failures)} failed job(s); first: {failures[:3]}")
        return out

    def snapshot(self) -> dict:
        with self.lock:
            return dict(self.counts)


def export_rows(records: list[dict], path: Path):
    """Append the compact rows of records to a gzipped JSONL file (one line per episode; the committed form)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    if path.exists():
        with gzip.open(path, "rt") as f:
            for line in f:
                try:
                    seen.add(json.loads(line)["key"])
                except Exception:
                    pass
    with gzip.open(path, "at") as f:
        for r in records:
            if r is not None and r["key"] not in seen:
                f.write(json.dumps(agent.compact(r)) + "\n")
                seen.add(r["key"])
    return len(seen)
