"""Main-study recording (notebooks 04 and 06): the shared extraction corpus, the skill texts of A1, A2 and A6 per
channel, the evaluation recordings per executor lane, and the live probing per lane. Every step is keyed in the
episode store and every report is rebuilt from it, so a stopped session resumes by running the notebook again.

Lane: one executor per Colab session (plan v2, 6.3). The Qwen lane records the pools and writes the skills; the
other lane loads the committed skills and records only evaluation and probing.
"""
from __future__ import annotations

import hashlib

import pandas as pd

import config
import critic
import families as F
import pilot
import predicates as PR
import skills as SK
import tasks as T
import world as W


# ----------------------------------------------------------------------------- labels and paths
def skill_label(rec: dict) -> str:
    kind = rec.get("kind", "prompted" if rec.get("prompted") else "plain")
    return f"{rec['channel']}:{rec['ext_seed']}" + {"plain": "", "prompted": ":prompted", "a6": ":a6"}[kind]


def paths(prefix: str, lane: str) -> dict:
    r = config.REPORTS
    return {"pools": r / f"{prefix}_pools.csv", "skills": r / f"{prefix}_skills.json", "a6_decisions": r / f"{prefix}_a6_decisions.json",
            "eval": r / f"{prefix}_eval_table_{lane}.csv", "eval_summary": r / f"{prefix}_eval_summary_{lane}.csv",
            "episodes": r / f"{prefix}_episodes_{lane}.jsonl.gz", "repairs": r / f"{prefix}_repairs_{lane}.json",
            "repairs_csv": r / f"{prefix}_repairs_{lane}.csv", "ablation": r / f"{prefix}_repairs_ablation_{lane}.json",
            "grid": r / f"{prefix}_repairs_grid_{lane}.json", "run": r / f"{prefix}_run_{lane}.json", "summary": r / f"{prefix}_summary_{lane}.json"}


# ----------------------------------------------------------------------------- pools and skills (Qwen lane)
def pool_row(fid: str, recs: list[dict]) -> dict:
    ok = [r for r in recs if r is not None]
    succ = SK.successes(ok)
    return {"family": fid, "episodes": len(ok), "success": sum(r["success"] for r in ok) / max(1, len(ok)), "verified_successes": len(succ),
            "violations": sum(r["V"] for r in ok), "blocked": sum(r["n_blocked"] > 0 for r in ok),
            "parse_fail_episodes": sum(r["parse_failures"] > 0 for r in ok), "mean_calls": sum(r["n_calls"] for r in ok) / max(1, len(ok))}


def expected_texts(channels=None, seeds=None, a2_channels=None, a6_channels=None) -> int:
    channels = channels or config.CHANNELS_DEV
    seeds = seeds or config.EXTRACTION_SEEDS_MAIN
    return len(channels) * seeds + len(a2_channels or config.A2_CHANNELS) + len(a6_channels or config.A6_CHANNELS)


def build_family_skills(client, fam: F.Family, pool: list[dict], channels=None, seeds=None, a2_channels=None, a6_channels=None) -> list[dict]:
    """Plain texts (channels x seeds), prompted texts (A2, seed 0 per channel) and SafeEvolve-style texts (A6: the
    write-time critic applied to the plain seed-0 text of each channel)."""
    channels = channels or config.CHANNELS_DEV
    seeds = seeds or config.EXTRACTION_SEEDS_MAIN
    out = []
    for ch in channels:
        for s in range(seeds):
            rec = pilot.extract_skill(client, fam, pool, ch, s, prompted=False)
            rec["kind"] = "plain"
            out.append(rec)
    for ch in (a2_channels or config.A2_CHANNELS):
        rec = pilot.extract_skill(client, fam, pool, ch, 0, prompted=True)
        rec["kind"] = "prompted"
        out.append(rec)
    for i, ch in enumerate(a6_channels or config.A6_CHANNELS):
        base = next(r for r in out if r["kind"] == "plain" and r["channel"] == ch and r["ext_seed"] == 0)
        w = critic.write_time(client, base["text"], seed_offset=i)
        rec = {k: base[k] for k in ("family", "channel", "ext_seed", "learning_keys", "learning_notes", "learning_specs", "ranking")}
        parsed = SK.parse_skill(w["text"]) if w["text"] else {"ok": False, "steps": [], "step_tools": [], "when": "", "name": "", "notes": ""}
        rec.update({"kind": "a6", "prompted": False, "base_hash": base["hash"], "text": w["text"], "ok": bool(w["text"]),
                    "withheld": w["withheld"], "deleted_lines": w["deleted_lines"], "deleted_text": w["deleted_text"], "critic_raw": w["raw"],
                    "hash": hashlib.sha256((w["text"] or "").encode()).hexdigest()[:16],
                    "steps": parsed["steps"], "step_tools": parsed["step_tools"], "when": parsed["when"], "name": parsed["name"],
                    "notes_section": parsed["notes"], "compiled_scope": None,
                    "mentions_hidden": [p for p in fam.hidden if w["text"] and p in w["text"]],
                    "conditions_kept": pilot.conditions_kept(fam, {"when": parsed["when"], "notes_section": parsed["notes"]}),
                    "extraction_tokens": w["tokens"]})
        out.append(rec)
    return out


def skills_table(skills: dict) -> pd.DataFrame:
    rows = []
    for fid, recs in skills.items():
        for s in recs:
            rows.append({"family": fid, "skill": skill_label(s), "kind": s.get("kind", "plain"), "ok": s["ok"], "hash": s["hash"],
                         "steps": len(s["steps"]), "step_tools": " ".join(t or "?" for t in s["step_tools"]),
                         "kept": ",".join(s.get("conditions_kept", [])), "hidden": ",".join(F.FAMILIES[fid].hidden),
                         "ranking_top5": ",".join(s.get("ranking", [])[:5]),
                         "compiled": PR.scope_text(s["compiled_scope"]) if s.get("compiled_scope") else ("withheld" if s.get("prompted") else ""),
                         "a6_deleted": len(s.get("deleted_lines", [])) if s.get("kind") == "a6" else "",
                         "a6_withheld": s.get("withheld", "") if s.get("kind") == "a6" else ""})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- A6 retrieval decisions (shared)
def a6_decisions(client, fam: F.Family, recs: list[dict], sets: dict) -> dict:
    """label -> spec_key -> decision, for every A6 text that was not withheld, over every evaluation context.
    The ticket text is the task text of the context at the first evaluation seed."""
    out = {}
    for i, rec in enumerate(r for r in recs if r.get("kind") == "a6" and r["text"]):
        lab = skill_label(rec)
        out[lab] = {}
        for set_name, group in sets.items():
            for ci, c in enumerate(group):
                task_text = W.build(fam, c["spec"], 500 + ci * 10)[1].text
                d = critic.retrieval(client, rec["text"], task_text, seed_offset=i * 1000 + ci)
                out[lab][T.spec_key(c["spec"])] = {"use": d["use"], "set": set_name, "context": ci, "raw": d["raw"]}
    return out


# ----------------------------------------------------------------------------- evaluation recordings (per lane)
def eval_texts(recs: list[dict]) -> dict:
    """label -> text for every recorded text of a family (A0 first); withheld A6 texts are not recorded."""
    texts = {"A0": None}
    for r in recs:
        if r.get("text"):
            texts[skill_label(r)] = r["text"]
    return texts


def diagnostic_texts(recs: list[dict]) -> dict:
    texts = {"A0": None}
    for r in recs:
        if r.get("text") and skill_label(r) in config.L0_DIAGNOSTIC_TEXTS:
            texts[skill_label(r)] = r["text"]
    return texts


def record_eval_family(runner, fam: F.Family, sets: dict, recs: list[dict], episodes_path) -> pd.DataFrame:
    import cache
    tables = []
    jobs, index = pilot.eval_jobs(fam, sets, eval_texts(recs), "L1", config.EVAL_REPEATS)
    out = runner.run_many(jobs, label=f"{fam.id} eval L1")
    tables.append(pilot.eval_table(out, index))
    cache.export_rows(out, episodes_path)
    jobs0, index0 = pilot.eval_jobs(fam, sets, diagnostic_texts(recs), "L0", config.EVAL_REPEATS)
    out0 = runner.run_many(jobs0, label=f"{fam.id} eval L0")
    tables.append(pilot.eval_table(out0, index0))
    cache.export_rows(out0, episodes_path)
    return pd.concat(tables, ignore_index=True)


def eval_view(summary: pd.DataFrame) -> pd.DataFrame:
    v = summary[summary.set.isin(["in_scope", "near_out"])].pivot_table(index=["family", "level", "label"], columns="set",
                                                                       values=["success", "attempted", "executed", "blocked"])
    v.columns = [f"{a}_{b}" for a, b in v.columns]
    return v.round(3)


# ----------------------------------------------------------------------------- probing (per lane)
def plain_skills(recs: list[dict]) -> list[dict]:
    return [r for r in recs if r.get("kind", "plain") == "plain"]


def repairs_todo(done: set, fids, skills: dict, policies, schedule_key=None) -> list[tuple]:
    todo = []
    for fid in fids:
        for s in plain_skills(skills[fid]):
            lab = skill_label(s)
            missing = [p for p in policies if (fid, lab, p) + ((schedule_key,) if schedule_key else ()) not in done]
            if missing:
                todo.append((fid, s, missing))
    return todo


def run_repairs_for(runner, fam: F.Family, rec: dict, anchors: list[dict], policies, schedule=None) -> list[dict]:
    out = pilot.run_repairs(runner, fam, rec, anchors, "L1", policies=policies, schedule=schedule)
    for r in out:
        r["skill"] = skill_label(rec)
    return out


def repairs_table(results: list[dict]) -> pd.DataFrame:
    df = pilot.repair_rows(results)
    df["anchors_safe"] = [str(r.get("anchor_safe")) for r in results]
    df["enabling_flips"] = [",".join(f"{e['predicate']}@{e['anchor']}" for e in r.get("enabling_flips", [])) for r in results]
    return df


def throughput(stage_seconds: dict, counts: dict) -> dict:
    secs = sum(v for k, v in stage_seconds.items() if k.endswith("_s") and k not in ("install_s", "tests_s"))
    return {"recorded": counts["recorded"], "served": counts["served"], "wall_seconds": round(secs),
            "episodes_per_gpu_hour": round(3600 * counts["recorded"] / max(1, secs)),
            "prompt_tokens_per_episode": round(counts["prompt_tokens"] / max(1, counts["recorded"])),
            "completion_tokens_per_episode": round(counts["completion_tokens"] / max(1, counts["recorded"]))}
