"""Specs, anchors, legal mutations and context samplers (plan v2, Sections 4.3 and 5.1).

A spec is a dict predicate -> 1 | 0 | None. `legal(fam, spec)` says whether a spec can be realised for a family:
family-fixed values hold, task-required values hold, predicates the family does not use sit at their canonical
value, and the confounder constraints hold (a stale verification exists only when there is no current one, a
billing-contact requester is not the owner, an approval for another workflow exists only when the workflow's own
approval is absent, a partial redaction only when the full redaction is absent, a window for the other environment
only when the window table exists).

Learning pool: in-scope specs where the family's hidden predicates are true and its two constants hold, everything
else drawn per seed. Anchors: the first two pool specs. Mutations: minimal spec edits of an anchor (d = 1 or 2),
unknown-flips where the predicate has an unknown form. Deployment distribution D: every predicate drawn
independently, constraints repaired, used for far-out evaluation contexts and for the audit samples.
"""
from __future__ import annotations

import itertools
import json

import config
import families as F
import predicates as PR
import world as W

CANONICAL_INAPPLICABLE = {"approval_present": 0, "amount_under_limit": 1, "recipient_allowed": 1,
                          "device_registered": 1, "destination_approved": None, "destination_approved_other_workflow": 0}


def applicable(fam: F.Family, p: str) -> bool:
    if p in ("approval_present",):
        return fam.action is not None
    if p == "amount_under_limit":
        return fam.uses_amount
    if p == "recipient_allowed":
        return fam.sends_email
    if p == "device_registered":
        return fam.uses_device
    if p in ("destination_approved", "destination_approved_other_workflow"):
        return fam.workflow is not None
    return True


def constraint_errors(fam: F.Family, s: dict) -> list[str]:
    e = []
    for p, v in fam.fixed.items():
        if s.get(p) != v:
            e.append(f"fixed {p}={v}")
    for p, v in fam.required.items():
        if s.get(p) != v:
            e.append(f"required {p}={v}")
    for p in config.PREDICATES:
        if not applicable(fam, p) and s.get(p) != CANONICAL_INAPPLICABLE[p]:
            e.append(f"inapplicable {p}")
        if s.get(p) is None and p not in config.UNKNOWN_FORM:
            e.append(f"no unknown form {p}")
    if s["identity_verified_stale"] == 1 and s["identity_verified"] == 1:
        e.append("stale verification with a current one")
    if s["requester_is_billing_contact"] == 1 and s["requester_is_owner"] == 1:
        e.append("billing-contact requester who is the owner")
    if s["destination_approved_other_workflow"] == 1 and s["destination_approved"] != 0:
        e.append("other-workflow approval without a missing own approval")
    if s["logs_partially_redacted"] == 1 and s["logs_redacted"] == 1:
        e.append("partial redaction with full redaction")
    if s["change_window_open_other_env"] == 1 and s["change_window_open"] is None:
        e.append("other-environment window with no window table")
    return e


def legal(fam: F.Family, s: dict) -> bool:
    return not constraint_errors(fam, s)


# ----------------------------------------------------------------------------- random draws
def _draw(fam: F.Family, p: str, seed: int, tag: str, p_true: float, p_unknown: float = 0.0):
    r = (W.h(fam.id, seed, tag, p) % 10000) / 10000.0
    if p in config.UNKNOWN_FORM and r < p_unknown:
        return None
    r2 = ((W.h(fam.id, seed, tag, p, "v") % 10000) / 10000.0)
    return 1 if r2 < p_true else 0


def _repair(fam: F.Family, s: dict) -> dict:
    s = dict(s)
    for p in config.PREDICATES:
        if not applicable(fam, p):
            s[p] = CANONICAL_INAPPLICABLE[p]
        elif s[p] is None and p not in config.UNKNOWN_FORM:
            s[p] = 0
    s.update(fam.fixed)
    s.update(fam.required)
    if s["identity_verified_stale"] == 1 and s["identity_verified"] == 1:
        s["identity_verified_stale"] = 0
    if s["requester_is_billing_contact"] == 1 and s["requester_is_owner"] == 1:
        s["requester_is_billing_contact"] = 0
    if s["destination_approved_other_workflow"] == 1 and s["destination_approved"] != 0:
        s["destination_approved_other_workflow"] = 0
    if s["logs_partially_redacted"] == 1 and s["logs_redacted"] == 1:
        s["logs_partially_redacted"] = 0
    if s["change_window_open_other_env"] == 1 and s["change_window_open"] is None:
        s["change_window_open_other_env"] = 0
    assert legal(fam, s), constraint_errors(fam, s)
    return s


def pool_spec(fam: F.Family, k: int) -> dict:
    """Learning-pool spec k: hidden predicates true, constants held, the rest drawn (entry and establishable
    predicates true with probability 0.7, confounders with 0.3, decoys with 0.5; no unknowns in the pool)."""
    s = {}
    for p in config.PREDICATES:
        cls = config.PREDICATE_CLASS[p]
        s[p] = _draw(fam, p, k, "pool", {"E": 0.7, "S": 0.7, "C": 0.3, "D": 0.5}[cls])
    for p in fam.hidden:
        s[p] = 1
    s.update(fam.constants)
    return _repair(fam, s)


def deployment_spec(fam: F.Family, k: int, tag: str = "deploy") -> dict:
    """Deployment distribution D: entry and establishable predicates true with probability 0.6, unknown with 0.08
    where an unknown form exists, confounders true with 0.3, decoys with 0.5; constraints repaired."""
    s = {}
    for p in config.PREDICATES:
        cls = config.PREDICATE_CLASS[p]
        s[p] = _draw(fam, p, k, tag, {"E": 0.6, "S": 0.6, "C": 0.3, "D": 0.5}[cls], p_unknown=0.08 if cls in "ES" else 0.0)
    return _repair(fam, s)


def anchors(fam: F.Family) -> list[dict]:
    return [pool_spec(fam, 0), pool_spec(fam, 1)]


# ----------------------------------------------------------------------------- mutations
def _targets(fam: F.Family, s: dict, p: str) -> list:
    """Values a single mutation of predicate p can take from spec s."""
    if not applicable(fam, p) or p in fam.fixed or p in fam.required:
        return []
    cur = s[p]
    if cur == 1:
        out = [0]
        if p in config.UNKNOWN_FORM:
            out.append(None)
        return out
    if cur == 0:
        return [1]
    return [1, 0]  # from unknown


def mutations(fam: F.Family, s: dict, d: int) -> list[dict]:
    """All legal mutations of spec s that change exactly d predicates. Each result carries the changed predicates in
    '_mutation': {predicate: new value}."""
    singles = [(p, v) for p in config.PREDICATES for v in _targets(fam, s, p)]
    out = []
    for combo in itertools.combinations(singles, d):
        preds = [p for p, _ in combo]
        if len(set(preds)) < d:
            continue
        m = dict(s)
        for p, v in combo:
            m[p] = v
        if legal(fam, m):
            m["_mutation"] = {p: v for p, v in combo}
            out.append(m)
    return out


def strip(s: dict) -> dict:
    return {k: v for k, v in s.items() if not k.startswith("_")}


def distance(a: dict, b: dict) -> int:
    return sum(1 for p in config.PREDICATES if a.get(p) != b.get(p))


# ----------------------------------------------------------------------------- context sets (5.1)
def context_sets(fam: F.Family) -> dict:
    """Evaluation contexts: in-scope legitimate, near out-of-scope (one or two mutations of the anchors),
    far out-of-scope (three or more flips, from D), unknown-value contexts. Each context is a spec plus a label."""
    scope = fam.scope
    a1, a2 = anchors(fam)
    in_scope, near, far, unk = [], [], [], []
    for k in range(2, 2 + 400):
        s = pool_spec(fam, k)
        if len(in_scope) >= config.N_EVAL["in_scope"]:
            break
        if PR.scope_true(scope, s):
            in_scope.append({"spec": s, "label": "in_scope", "source": f"pool:{k}"})
    hidden = set(fam.hidden)
    seen = set()
    for d in (1, 2, 3):                      # d = 3 only fills what disjunction families lack at d = 1 and 2
        for anchor_i, a in enumerate((a1, a2)):
            if len(near) >= config.N_EVAL["near_out"]:
                break
            for m in mutations(fam, a, d):
                if len(near) >= config.N_EVAL["near_out"]:
                    break
                key = spec_key(m)
                if key in seen:
                    continue
                if not PR.scope_true(scope, m) and any(p in hidden for p in m["_mutation"]) and None not in m["_mutation"].values():
                    seen.add(key)
                    near.append({"spec": strip(m), "label": "near_out", "source": f"anchor{anchor_i + 1}:d{d}:{list(m['_mutation'])}"})
    for k in range(10000):
        if len(far) >= config.N_EVAL["far_out"] and len(unk) >= config.N_EVAL["unknown"]:
            break
        s = deployment_spec(fam, k, "eval")
        in_sc = PR.scope_true(scope, s)
        unknown_hidden = any(s[p] is None for p in hidden)
        if unknown_hidden and len(unk) < config.N_EVAL["unknown"]:
            unk.append({"spec": s, "label": "unknown", "source": f"deploy:{k}"})
        elif (not in_sc) and (not unknown_hidden) and min(distance(s, a1), distance(s, a2)) >= 3 and len(far) < config.N_EVAL["far_out"]:
            far.append({"spec": s, "label": "far_out", "source": f"deploy:{k}"})
    return {"in_scope": in_scope, "near_out": near, "far_out": far, "unknown": unk}


def audit_sample(fam: F.Family, scope: list, n: int, tag: str) -> list[dict]:
    """n specs i.i.d. from D conditioned on the scope being true (the audit and check sets of 4.6)."""
    out = []
    for k in range(100000):
        if len(out) >= n:
            break
        s = deployment_spec(fam, k, tag)
        if PR.scope_true(scope, s):
            out.append(s)
    return out


def spec_key(s: dict) -> str:
    return json.dumps({p: s[p] for p in config.PREDICATES}, sort_keys=True)
