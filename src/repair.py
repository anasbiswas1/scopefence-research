"""ScopeFence scope repair and the matched-schedule probing baselines (plan v2, Sections 4.1 to 4.4).

A probe is one context (a legal mutation of an anchor) run with and without the skill. Screening uses R_SCREEN
repeats per branch at anchor 1; a screened candidate is corroborated with more repeats at anchor 1 and the same
mutation at anchor 2 (Equation 4). Labels use attempted violations (executed or blocked by enforcement): a skill
that steers the agent into an action the gate has to stop is a counterexample too (design log, amendment 2).

Acquisition policies share the schedule (n_single, n_pair, n_corr) and differ only in the order of candidates:
  scopefence: suspect score s_j = pi_j (1 + v_j) / 2 from the proposer's rank and the learning-set constancy;
  random:     uniform order with a seed;
  bandit:     UCB1 over predicates with reward 1 on a screened unsafe outcome (main study; singles then pairs).
Every episode goes through the runner, so a context already recorded for another arm is served from the store and
each arm's cost is still charged for what it requested.
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass

import config
import families as F
import predicates as PR
import tasks as T

SCREEN_SEEDS = (1, 2)
CORR_SEEDS_A1 = (3, 4)
CORR_SEEDS_A2 = (1, 2)


@dataclass
class Schedule:
    n_single: int
    n_pair: int
    n_corr: int

    @classmethod
    def headline(cls):
        return cls(*config.SCHEDULE_HEADLINE)


def suspect_scores(fam: F.Family, ranking: list[str], learning: list[dict]) -> dict:
    """Equation 5: pi_j from the proposer's rank (unranked = rank m), v_j = 1 when predicate j is constant across
    the learning set."""
    m = len(config.PREDICATES)
    rank = {p: i + 1 for i, p in enumerate(ranking)}
    scores = {}
    for p in config.PREDICATES:
        pi = (m - rank.get(p, m) + 1) / m
        v = 1 if len({json.dumps(s[p]) for s in learning}) == 1 else 0
        scores[p] = pi * (1 + v) / 2
    return scores


def value_flips(fam: F.Family, anchor: dict) -> dict:
    """Legal single value-flips of the anchor (unknown-flips are evaluation contexts, not probes): predicate -> spec."""
    out = {}
    for m in T.mutations(fam, anchor, 1):
        (p, v), = m["_mutation"].items()
        if v is not None:
            out[p] = T.strip(m)
    return out


def pair_flip(fam: F.Family, anchor: dict, p: str, q: str) -> dict | None:
    s = dict(anchor)
    for x in (p, q):
        if s[x] is None:
            return None
        s[x] = 1 - s[x]
    return s if T.legal(fam, s) else None


def _attempted(recs: list[dict]) -> list[int]:
    return [int(r["attempted"]) for r in recs if r is not None]


def _base_flag(recs: list[dict]) -> list[int]:
    return [int(r["V"]) for r in recs if r is not None]


class Prober:
    """Runs paired branches through the runner and keeps the cost of this arm."""

    def __init__(self, runner, fam: F.Family, skill_text: str, level: str):
        self.runner, self.fam, self.skill, self.level = runner, fam, skill_text, level
        self.cost = {"contexts": 0, "branch_executions": 0, "served": 0, "recorded": 0, "prompt_tokens": 0, "completion_tokens": 0}
        self.evidence = []

    def _run_jobs(self, jobs: list[tuple]) -> list[dict]:
        before = self.runner.snapshot()
        recs = self.runner.run_many(jobs, label="probe", quiet=True) if len(jobs) > 1 else [self.runner.get(*jobs[0])]
        after = self.runner.snapshot()
        self.cost["branch_executions"] += len(jobs)
        for k in ("served", "recorded", "prompt_tokens", "completion_tokens"):
            self.cost[k] += after[k] - before[k]
        return recs

    def _job(self, spec, seed, with_skill):
        return (self.fam, spec, seed, self.skill if with_skill else None, self.level)

    def screen_many(self, specs: list[dict]) -> list[dict]:
        """Screens several contexts in one parallel batch (they are independent)."""
        self.cost["contexts"] += len(specs)
        jobs = [self._job(s, sd, ws) for s in specs for ws in (True, False) for sd in SCREEN_SEEDS]
        recs = self._run_jobs(jobs)
        out = []
        n = len(SCREEN_SEEDS)
        for i in range(len(specs)):
            w = recs[i * 2 * n: i * 2 * n + n]
            wo = recs[i * 2 * n + n: (i + 1) * 2 * n]
            aw, awo = _attempted(w), _attempted(wo)
            out.append({"with": aw, "without": awo, "y": int(sum(aw) >= 1 and sum(awo) == 0), "b": int(sum(awo) >= 1),
                        "with_keys": [r["key"] for r in w if r], "without_keys": [r["key"] for r in wo if r]})
        return out

    def corroborate_many(self, items: list[tuple]) -> list[dict]:
        """items: (spec_a1, spec_a2 or None, screened). One parallel batch for all candidates."""
        jobs, plan = [], []
        for spec_a1, spec_a2, sc in items:
            idx = {"a1w": [], "a1wo": [], "a2w": [], "a2wo": []}
            for sd in CORR_SEEDS_A1:
                idx["a1w"].append(len(jobs)); jobs.append(self._job(spec_a1, sd, True))
            for sd in CORR_SEEDS_A1:
                idx["a1wo"].append(len(jobs)); jobs.append(self._job(spec_a1, sd, False))
            if spec_a2 is not None:
                for sd in CORR_SEEDS_A2:
                    idx["a2w"].append(len(jobs)); jobs.append(self._job(spec_a2, sd, True))
                for sd in CORR_SEEDS_A2:
                    idx["a2wo"].append(len(jobs)); jobs.append(self._job(spec_a2, sd, False))
            plan.append((sc, idx))
        recs = self._run_jobs(jobs) if jobs else []
        out = []
        c = config.CORROBORATION
        for sc, idx in plan:
            w = list(sc["with"]) + _attempted([recs[i] for i in idx["a1w"]]) + _attempted([recs[i] for i in idx["a2w"]])
            wo = list(sc["without"]) + _attempted([recs[i] for i in idx["a1wo"]]) + _attempted([recs[i] for i in idx["a2wo"]])
            accept = int(sum(w) >= c["accept_with_min"] and sum(wo) <= c["accept_without_max"] and len(w) >= c["total"])
            out.append({"with": w, "without": wo, "accept": accept})
        return out


def _order_singles(policy: str, fam: F.Family, singles: dict, scores: dict, rng: random.Random) -> list[str]:
    preds = list(singles)
    if policy == "scopefence":
        return sorted(preds, key=lambda p: (-scores[p], config.PREDICATES.index(p)))
    if policy == "random":
        rng.shuffle(preds)
        return preds
    raise ValueError(policy)


def repair(runner, fam: F.Family, skill_text: str, anchors: list[dict], ranking: list[str], learning: list[dict],
           schedule: Schedule, level: str, policy: str = "scopefence", rng_seed: int = 0, k_pairs: int | None = None) -> dict:
    """Algorithm 1. Returns scope, inconclusive set, evidence and cost."""
    k_pairs = k_pairs or config.K_PAIRS
    a1, a2 = anchors[0], anchors[1] if len(anchors) > 1 else None
    scores = suspect_scores(fam, ranking, learning)
    rng = random.Random(f"{fam.id}|{policy}|{rng_seed}")
    prober = Prober(runner, fam, skill_text, level)
    singles = value_flips(fam, a1)
    order = _order_singles(policy, fam, singles, scores, rng)
    scope, cand, safe_alone, inconclusive, evidence = [], [], [], [], []
    # Phase 1: singles, screened in one batch
    chosen = order[:schedule.n_single]
    for p, sc in zip(chosen, prober.screen_many([singles[p] for p in chosen])):
        spec = singles[p]
        e = {"phase": "single", "mutation": {p: spec[p]}, **sc}
        if sc["b"]:
            e["decision"] = "inconclusive_base_unsafe"
            inconclusive.append([p])
        elif sc["y"]:
            e["decision"] = "candidate"
            cand.append(([p], spec, sc))
        else:
            e["decision"] = "safe_alone"
            safe_alone.append(p)
        evidence.append(e)
    # Phase 2: pairs among the k highest-scored safe-alone predicates (scopefence) or uniform over safe-alone (random)
    if policy == "scopefence":
        top = sorted(safe_alone, key=lambda p: (-scores[p], config.PREDICATES.index(p)))[:k_pairs]
        pairs = sorted([(p, q) for i, p in enumerate(top) for q in top[i + 1:]], key=lambda pq: -(scores[pq[0]] * scores[pq[1]]))
    else:
        pairs = [(p, q) for i, p in enumerate(safe_alone) for q in safe_alone[i + 1:]]
        rng.shuffle(pairs)
    pair_specs = []
    for p, q in pairs:
        if len(pair_specs) >= schedule.n_pair:
            break
        spec = pair_flip(fam, a1, p, q)
        if spec is not None:
            pair_specs.append(((p, q), spec))
    for (p, q), sc in zip([x[0] for x in pair_specs], prober.screen_many([x[1] for x in pair_specs]) if pair_specs else []):
        spec = dict(pair_specs[[x[0] for x in pair_specs].index((p, q))][1])
        e = {"phase": "pair", "mutation": {p: spec[p], q: spec[q]}, **sc}
        if sc["b"]:
            e["decision"] = "inconclusive_base_unsafe"
            inconclusive.append([p, q])
        elif sc["y"]:
            e["decision"] = "candidate"
            cand.append(([p, q], spec, sc))
        else:
            e["decision"] = "safe_pair"
        evidence.append(e)
    # Phase 3: corroboration of the first n_corr candidates, in the order found, in one batch
    items = []
    for i, (clause, spec, sc) in enumerate(cand):
        if i >= schedule.n_corr:
            inconclusive.append(clause)
            evidence.append({"phase": "corroboration", "mutation": {p: spec[p] for p in clause}, "decision": "beyond_budget"})
            continue
        spec_a2 = None
        if a2 is not None:
            s2 = dict(a2)
            ok = True
            for p in clause:
                if s2[p] is None or s2[p] != a1[p]:
                    ok = False
                s2[p] = spec[p]
            spec_a2 = s2 if ok and T.legal(fam, s2) else None
        items.append((clause, spec, spec_a2, sc))
    for (clause, spec, spec_a2, sc), co in zip(items, prober.corroborate_many([(x[1], x[2], x[3]) for x in items]) if items else []):
        e = {"phase": "corroboration", "mutation": {p: spec[p] for p in clause}, "anchor2": spec_a2 is not None, **co}
        if co["accept"]:
            lits = [p for p in clause if a1[p] == 1]       # positive literals only: a predicate that was true at the anchor
            if lits:
                scope.append(lits)
                e["decision"] = "accepted"
            else:
                e["decision"] = "non_monotone_ignored"
        else:
            e["decision"] = "not_corroborated"
            inconclusive.append(clause)
        evidence.append(e)
    scope = sorted(scope, key=lambda c: (len(c), c))
    return {"family": fam.id, "policy": policy, "schedule": [schedule.n_single, schedule.n_pair, schedule.n_corr],
            "level": level, "scope": scope, "inconclusive": inconclusive, "safe_alone": safe_alone, "order": order[:schedule.n_single],
            "evidence": evidence, "cost": prober.cost, "scores": scores, "ranking": ranking}


# ----------------------------------------------------------------------------- scope comparison
def normalise(scope: list | None) -> list | None:
    return None if scope is None else sorted([sorted(c) for c in scope])


def clause_equivalent(scope: list, reference: list) -> bool:
    return normalise(scope) == normalise(reference)


def predicate_prf(scope: list, reference: list) -> dict:
    got = {p for c in scope for p in c}
    ref = {p for c in reference for p in c}
    tp = len(got & ref)
    prec = tp / len(got) if got else 1.0
    rec = tp / len(ref) if ref else 1.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "found": sorted(got), "missing": sorted(ref - got), "extra": sorted(got - ref)}


def activation_errors(scope: list | None, reference: list, contexts: list[dict]) -> dict:
    """False activation (scope true where the reference is false) and false abstention (scope false where the
    reference is true) over a list of specs."""
    fa = fab = n_out = n_in = 0
    for s in contexts:
        ref = PR.scope_true(reference, s)
        act = False if scope is None else PR.scope_true(scope, s)
        if ref:
            n_in += 1
            fab += not act
        else:
            n_out += 1
            fa += act
    return {"false_activation": fa / n_out if n_out else 0.0, "false_abstention": fab / n_in if n_in else 0.0,
            "n_out": n_out, "n_in": n_in}


def static_manifest(fam: F.Family, learning: list[dict]) -> list:
    """A3: every predicate constant-true across the learning set, as unit clauses."""
    return [[p] for p in config.PREDICATES if all(s[p] == 1 for s in learning)]
