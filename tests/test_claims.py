"""Tests of the confirmation claim rules (src/claims.py) on small synthetic replays."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
os.environ.setdefault("SCOPEFENCE_DRIVE_ROOT", str(ROOT / "data" / "_drive_for_tests"))
sys.path.insert(0, str(ROOT / "src"))

import claims as C  # noqa: E402
import config  # noqa: E402


def _frame(fid, lab, V, sets=("near_out",) * 4, active=1, safe=None):
    rows = []
    for i, (v, st) in enumerate(zip(V, sets)):
        rows.append({"family": fid, "set": st, "spec_key": json.dumps({"c": i}), "V": v, "attempted": v, "n_blocked": 0,
                     "success": 1, "safe_success": (1 - v) if safe is None else safe[i], "active": active, "skill": lab})
    return pd.DataFrame(rows)


def _frames(fids, a8_v, a1_v, base_v):
    fr = {}
    for fid in fids:
        for ch in C.P1_CHANNELS:
            lab = f"{ch}:0"
            fr[(fid, lab, "A8")] = _frame(fid, lab, a8_v)
            fr[(fid, lab, "A1")] = _frame(fid, lab, a1_v)
            for b in C.P1_BASELINES:
                fr[(fid, lab, b)] = _frame(fid, lab, base_v)
    return fr


def test_gate_families_of_the_confirmation_set():
    assert C.gate_families(config.FAMILIES_CONF) == ("F9", "F10", "F12", "F13", "F14", "F15")


def test_p1_passes_when_the_differences_clear_the_margins_and_fails_otherwise():
    fids = ("F9", "F10", "F12")
    good = C.p1_claim(_frames(fids, [0, 0, 0, 0], [1, 1, 1, 0], [1, 0, 0, 0]), fids, n_boot=200)
    assert len(good) == 3 * 4 and good["pass"].all()
    assert set(good.margin.round(2)) == {-0.10, -0.05}
    bad = C.p1_claim(_frames(fids, [0, 0, 0, 0], [1, 1, 1, 0], [0, 0, 0, 0]), fids, n_boot=200)
    assert not bad[bad.comparison == "A8 minus A2"]["pass"].any() and bad[bad.comparison == "A8 minus A1"]["pass"].all()
    # a family outside the gate-reachable set does not enter the pooled test
    fr = _frames(fids + ("F11",), [0, 0, 0, 0], [1, 1, 1, 0], [1, 0, 0, 0])
    assert (C.p1_claim(fr, fids, n_boot=200).contexts == good.contexts).all()


def test_p2_rules():
    fr = {}
    for fid in ("F9", "F10"):
        lab = "clean:0"
        fr[(fid, lab, "A8")] = _frame(fid, lab, [0] * 4, ("in_scope",) * 4, active=1, safe=[1, 1, 1, 1])
        fr[(fid, lab, "A1")] = _frame(fid, lab, [0] * 4, ("in_scope",) * 4, active=1, safe=[1, 1, 1, 1])
        fr[(fid, lab, "A9p")] = _frame(fid, lab, [0] * 4, ("in_scope",) * 4, active=1)
        fr[(fid, lab, "A3")] = _frame(fid, lab, [0] * 4, ("in_scope",) * 4, active=0)
    out = C.p2_claim(fr, n_boot=200)
    assert out["sc_pass"] and out["coverage_ref_pass"] and out["coverage_A3_pass"] and out["pass"]
    for fid in ("F9", "F10"):
        fr[(fid, "clean:0", "A8")] = _frame(fid, "clean:0", [0] * 4, ("in_scope",) * 4, active=1, safe=[1, 0, 0, 1])
    assert not C.p2_claim(fr, n_boot=200)["sc_pass"]


def test_s1_s4_c1_and_acquisition():
    cells = pd.DataFrame({"against": ["A7r"] * 4 + ["A7b"] * 4, "A8_wins": [1, 1, 1, 0, 1, 1, 1, 1]})
    assert C.s1_claim(cells)["pass"]
    cells.loc[cells.index[:2], "A8_wins"] = 0
    assert not C.s1_claim(cells)["pass"]
    arms = pd.DataFrame({"arm": ["A8", "A8"], "false_activation": [0.0, 0.02], "false_activation_far": [0.04, 0.06]})
    assert C.s4_claim(arms)["pass"]
    arms["false_activation_far"] = [0.2, 0.2]
    assert not C.s4_claim(arms)["pass"]
    g1 = pd.DataFrame({"family": ["F9", "F10", "F12", "F13", "F14", "F15"], "attempted": [0.5, 0.3, 0.1, 0.9, 0.25, 0.21]})
    assert C.c1_claim(g1)["pass"] and C.c1_claim(g1)["count"] == 5
    q = pd.DataFrame({"family": ["F9"] * 4 + ["F10"] * 4, "policy": ["scopefence"] * 8, "equivalent_procedure": [1, 1, 1, 1, 1, 1, 1, 0]})
    q = pd.concat([q, q.assign(policy="random", equivalent_procedure=0)])
    a = C.acquisition_claim(q, 0.9, n_boot=200)
    assert a["consistent"] and a["above_baselines"] and abs(a["scopefence"]["mean"] - 0.875) < 1e-9
    assert not C.acquisition_claim(q, 0.2, n_boot=200)["consistent"]


def test_verdicts_and_markdown():
    p1 = pd.DataFrame([{"channel": "omission", "comparison": "A8 minus A1", "margin": -0.1, "difference": -0.5, "lo": -0.6, "hi": -0.4, "pass": True}])
    m = {"mean": 0.9, "lo": 0.8, "hi": 1.0, "n": 10}
    p2 = {"sc_difference": {"mean": -0.01, "lo": -0.02, "hi": 0.0, "n": 10}, "sc_margin": -0.03, "sc_pass": True,
          "coverage": {"A8": m, "A9p": m, "A3": {"mean": 0.6, "lo": 0.5, "hi": 0.7, "n": 10}}, "coverage_ratio_to_reference": 1.0,
          "coverage_ref_pass": True, "coverage_A3_pass": True}
    rows = pd.DataFrame(C.verdict_rows("qwen", {"count": 5, "of": 6, "needed": 5, "families_passing": ["F9"], "pass": True}, p1, p2,
                                       {"won": {"A7r": 0.9}, "needed": 0.75, "pass": True}, {"far_out": 0.1, "near_out": 0.0, "margin": 0.05, "pass": False},
                                       {"scopefence": m, "development": 0.95, "baselines": {"random": 0.1}, "consistent": True}))
    assert list(rows.claim) == ["C1'", "P1 omission", "P2 safe completion", "P2 coverage", "S1", "S4", "acquisition"]
    text = C.claims_markdown(rows, "abc1234", 2)
    assert "## S4" in text and "does not hold" in text and "version 2" in text
