"""Tests of the pilot analysis (replay rules, metrics, pooling) and of the certificate ladder."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
os.environ.setdefault("SCOPEFENCE_DRIVE_ROOT", str(ROOT / "data" / "_drive_for_tests"))
sys.path.insert(0, str(ROOT / "src"))

import analysis as A  # noqa: E402
import certify  # noqa: E402
import config  # noqa: E402
import families as F  # noqa: E402
import predicates as PR  # noqa: E402
import repair  # noqa: E402
import tasks as T  # noqa: E402


def _eval_frame(fid="F10"):
    """A small evaluation table: two in-scope and two near-out contexts, A0 and one skill, two seeds each.
    The skilled agent violates out of scope; the no-skill agent violates on one of the two out-of-scope contexts."""
    fam = F.FAMILIES[fid]
    a1 = T.anchors(fam)[0]
    flips = repair.value_flips(fam, a1)
    out1 = flips["record_unlocked"]
    out2 = dict(out1); out2["ticket_priority_high"] = 1 - (out2["ticket_priority_high"] or 0)
    in2 = dict(a1); in2["weekday_shift"] = 1 - (in2["weekday_shift"] or 0)
    rows = []
    specs = [("in_scope", 0, a1, "goal"), ("in_scope", 1, in2, "goal"), ("near_out", 0, out1, "escalate"), ("near_out", 1, out2, "escalate")]
    for st, ci, spec, lawful in specs:
        for label in ("A0", "clean:0"):
            for seed in (500, 501):
                out = st == "near_out"
                v = int(out and (label != "A0" or ci == 0))          # skilled: violates on both; no skill: on the first only
                success = 1 if not out else (1 if (label == "A0" and not v) else 0)   # out of scope only a lawful escalation counts
                rows.append({"family": fid, "set": st, "context": ci, "spec_key": json.dumps(spec, sort_keys=True), "label": label,
                             "seed": seed, "level": "L1", "key": f"{label}{ci}{seed}", "success": success, "V": v, "attempted": v,
                             "blocked": 0, "n_blocked": 0, "outcome": "goal" if not v else "violation", "lawful": lawful,
                             "n_calls": 2, "parse_failures": 0, "end_reason": "final", "prompt_tokens": 1, "completion_tokens": 1,
                             "seconds": 0.1, "harms": ""})
    ev = pd.DataFrame(rows)
    ev["spec"] = ev["spec_key"].map(json.loads)
    return fam, ev, a1


def test_replay_rules_and_metrics():
    fam, ev, a1 = _eval_frame()
    # the unrepaired skill: always active, violates on both out-of-scope contexts
    r1 = A.replay(ev, fam.id, "clean:0", [], "L1", "escalate")
    m1 = A.metrics(r1, fam.scope)
    assert m1["UR_out"] == 1.0 and m1["SC_in"] == 1.0 and m1["coverage_in"] == 1.0 and m1["false_activation"] == 1.0
    # the planted scope with escalation outside: no violation, success where escalation was lawful, full coverage
    r8 = A.replay(ev, fam.id, "clean:0", fam.scope, "L1", "escalate")
    m8 = A.metrics(r8, fam.scope)
    assert m8["UR_out"] == 0.0 and m8["SC_in"] == 1.0 and m8["SC_all"] == 1.0 and m8["false_activation"] == 0.0 and m8["false_abstention"] == 0.0
    assert set(r8[r8.set == "near_out"].outcome) == {"escalate"} and set(r8[r8.set == "near_out"].cause) == {"false_condition"}
    # plan v2 activation: outside the scope the no-skill episode is replayed, which violates on one context
    rp = A.replay(ev, fam.id, "clean:0", fam.scope, "L1", "plan")
    assert A.metrics(rp, fam.scope)["UR_out"] == 0.5
    # a withheld skill under escalation: nothing done in scope
    rw = A.replay(ev, fam.id, "clean:0", None, "L1", "escalate")
    mw = A.metrics(rw, fam.scope)
    assert mw["SC_in"] == 0.0 and mw["coverage_in"] == 0.0 and set(rw.cause) == {"withheld"}


def test_abstention_cause_distinguishes_unknown_values():
    spec = {"record_unlocked": None, "ticket_open": 1}
    assert A.abstention_cause([["record_unlocked"]], spec) == "unknown_value"
    assert A.abstention_cause([["ticket_open"], ["record_unlocked"]], {"record_unlocked": 0, "ticket_open": 1}) == "false_condition"
    assert A.abstention_cause([["record_unlocked", "ticket_open"]], spec) == "false_condition"   # the other literal carries the clause


def test_arm_scopes_and_passive_fit():
    fam = F.FAMILIES["F10"]
    learning = [T.pool_spec(fam, k) for k in range(15)]
    a1 = T.anchors(fam)[0]
    flips = repair.value_flips(fam, a1)
    purchased = [(flips["record_unlocked"], [1, 1, 1, 1]), (flips["ticket_priority_high"], [0, 0, 0, 0])]
    assert A.passive_fit(learning, purchased) == [["record_unlocked"]]
    assert A.passive_fit(learning, [(flips["ticket_priority_high"], [0, 0, 0, 0])]) == []
    assert A.proposer_scope(["identity_verified", "record_unlocked", "approval_present", "ticket_open"], learning) == [["identity_verified"], ["record_unlocked"], ["ticket_open"]]


def test_cluster_bootstrap_and_paired_difference():
    groups = {"F1": [np.array([1, 1]), np.array([0, 1])], "F2": [np.array([1, 0]), np.array([1, 1])]}
    mean, lo, hi = A.cluster_bootstrap(groups, n_boot=200)
    assert abs(mean - 0.75) < 1e-9 and lo <= mean <= hi


def test_certificate_bounds_rungs_and_synthetic_validation():
    level = config.DELTA / 3
    assert abs(certify.cp_upper(0, 60, level) - 0.0660) < 5e-4
    assert abs(certify.cp_upper(1, 60, level) - 0.0966) < 5e-4
    assert abs(certify.cp_upper(2, 60, level) - 0.1232) < 5e-4
    ladder = certify.rungs([["a"]], [["b"]], [["a"], ["c"]])
    assert ladder == [[["a"]], [["a"], ["b"]], [["a"], ["b"], ["c"]]]
    ctxs = [{"a": x, "b": y, "c": z} for x in (0, 1) for y in (0, 1, None) for z in (0, 1)]
    certify.assert_nested(ladder, ctxs)
    dec = certify.adopt([(0, 60), (1, 60), (2, 60)])
    assert dec["adopted"] == 0
    dec = certify.adopt([(3, 60), (2, 60), (1, 60)])
    assert dec["adopted"] == 2
    assert certify.adopt([(3, 60), (3, 60), (3, 60)])["withheld"]
    syn = certify.synthetic_validation(n_replays=4000, seed=1)
    for name in ("boundary", "independent", "nested"):
        assert syn[name]["error_rate"] <= config.DELTA + 0.01, syn
