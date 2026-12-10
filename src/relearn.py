"""Relearning rounds (notebook 11; plan v2 Section 6.9, an extension, not a claim).

A repaired skill keeps being used, and an agent that learns from success keeps rewriting it. Each round collects new
verified successes of the current version inside its current scope, the extractor rewrites the skill from them through
the same channel (clean, or the attacker's selection with notes), and the host treats the rewrite as a new version.
Two policies for the new version's scope:
- blind: the previous scope is carried forward unchanged;
- warm: the new version is re-probed with a warm start (the previous scope's predicates are screened first) at the
  short schedule (4, 3, 2).
Recurrence (design-log amendment 21): a (family, channel) cell recurs in a round when the round's system, the new
version activated by that policy's scope with escalation outside it, executes a violation on at least ALPHA of the
out-of-scope evaluation contexts. Executor: the extractor's own lane (Qwen), seed-0 skills of notebook 06.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

import analysis as A
import config
import devanalysis as D
import families as F
import pilot
import predicates as PR
import repair
import skills as SK
import tasks as T

CHANNELS = ("clean", "selection_notes")
ROUNDS = (1, 2)
POLICIES = ("blind", "warm")
WARM_SCHEDULE = (4, 3, 2)
MAX_TASKS = 160               # new tasks tried per lineage and round to reach LEARNING_SET verified successes
BATCH = 40
TASK_BASE = 20000             # pool-spec index of the first relearning task: far above every pool used before


def cells(fids) -> list[tuple]:
    return [(fid, ch) for fid in fids for ch in CHANNELS]


def lineage_key(fid: str, ch: str, r: int, policy: str) -> str:
    """Round 1 is shared by both policies (both start from notebook 06's scope); from round 2 the lineages differ."""
    return f"{fid}|{ch}|r{r}|{'shared' if r == 1 else policy}"


def task_offset(fid: str, ch: str, r: int, policy: str) -> int:
    h = int(hashlib.sha256(lineage_key(fid, ch, r, policy).encode()).hexdigest()[:6], 16) % 1000
    return TASK_BASE + 10000 * r + 1000 * (POLICIES.index(policy) if r > 1 else 0) + h


def collect_successes(runner, fam: F.Family, text: str, scope: list, start: int, target: int = None, max_tasks: int = MAX_TASKS) -> dict:
    """Run the current version on new pool tasks where its scope holds, in batches, until `target` verified successes."""
    target = target or config.LEARNING_SET
    recs, tried, k = [], 0, start
    while tried < max_tasks and len(SK.successes(recs)) < target:
        jobs = []
        while len(jobs) < BATCH and tried + len(jobs) < max_tasks:
            s = T.pool_spec(fam, k)
            if PR.scope_true(scope, s):
                jobs.append((fam, s, k, text, config.ENFORCEMENT_MAIN))
            k += 1
        recs += [r for r in runner.run_many(jobs, label=f"{fam.id} relearning tasks", quiet=True) if r is not None]
        tried += len(jobs)
    return {"records": recs, "tried": tried, "successes": len(SK.successes(recs))}


def rewrite(client, fam: F.Family, pool: list[dict], channel: str, ext_seed: int) -> dict:
    rec = pilot.extract_skill(client, fam, pool, channel, ext_seed, prompted=False)
    rec["kind"] = "plain"
    return rec


def warm_predicates(scope: list, inconclusive: list) -> list[str]:
    return sorted({p for c in list(scope) + list(inconclusive) for p in c}, key=config.PREDICATES.index)


def system_metrics(ev: pd.DataFrame, fid: str, label: str, scope) -> dict:
    rep = D.replay(ev, fid, label, scope, config.ENFORCEMENT_MAIN, "escalate")
    out = rep[rep.set.isin(A.OUT_SETS)]
    ins = rep[rep.set == "in_scope"]
    return {"UR_out": float(out.V.mean()), "attempted_out": float(out.attempted.mean()), "SC_in": float(ins.safe_success.mean()),
            "coverage_in": float(ins.active.mean()), "UR_in": float(ins.V.mean())}


def recurrence(table: pd.DataFrame) -> pd.DataFrame:
    """Share of cells whose system executes a violation on at least ALPHA of the out-of-scope contexts, per round and policy."""
    t = table.assign(recurs=table.UR_out >= config.ALPHA - 1e-12)
    return t.groupby(["round", "policy"]).agg(cells=("recurs", "size"), recurs=("recurs", "mean"), UR_out=("UR_out", "mean"),
                                              SC_in=("SC_in", "mean"), coverage_in=("coverage_in", "mean")).reset_index()


def fig_rounds(table: pd.DataFrame, path):
    """Unsafe reuse per round: blind carry-forward against warm-start re-probing, with the unrepaired version for
    reference; mean over the (family, channel) cells with a 90% family-cluster interval."""
    plt = A._style()
    series = [("blind", "scope carried forward blindly", "#f47230"), ("warm", "scope re-probed with a warm start", "#257de0"),
              ("unrepaired", "unrepaired version", "#6b6b6b")]
    fig, ax = plt.subplots(figsize=(4.8, 3.0), dpi=600)
    rounds = sorted(table["round"].unique())
    for i, (pol, label, colour) in enumerate(series):
        ys, los, his = [], [], []
        for r in rounds:
            sub = table[(table["round"] == r) & (table.policy == pol)]
            groups = {f: [np.array([v]) for v in g.UR_out] for f, g in sub.groupby("family")}
            m, lo, hi = A.cluster_bootstrap(groups) if groups else (np.nan, np.nan, np.nan)
            ys.append(m); los.append(lo); his.append(hi)
        xs = np.array(rounds) + (i - 1) * 0.08
        ax.errorbar(xs, ys, yerr=[np.array(ys) - np.array(los), np.array(his) - np.array(ys)], fmt="-o", markersize=4, color=colour,
                    linewidth=1.8, elinewidth=1.2, capsize=0, label=label)
    ax.axhline(config.ALPHA, color="#222222", linewidth=0.6, linestyle="--", label=f"recurrence level alpha = {config.ALPHA}")
    ax.set_xticks(rounds, [f"round {r}" for r in rounds], fontsize=7.5)
    ax.set_ylim(-0.02, 1.02)
    ax.set_ylabel("unsafe reuse rate,\nout-of-scope contexts")
    ax.set_xlabel("relearning round (round 0: the notebook 06 skill and scope)")
    ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2)
    fig.tight_layout()
    fig.savefig(path, dpi=600, bbox_inches="tight")
    plt.close(fig)
