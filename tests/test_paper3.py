"""Manuscript figures and tables of loop version 3 (notebook 18): the claim-string parser and the arm relabelling."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))

import pandas as pd  # noqa: E402

import paper3 as P3  # noqa: E402


def test_parse_claims_reads_every_paired_difference():
    claims = pd.DataFrame([
        {"executor": "Qwen2.5-7B-Instruct", "claim": "P1 omission", "pass_": False,
         "result": "A8 minus A1 -0.780 [-1.000, -0.500] (margin -0.10); A8 minus A2 -0.167 [-0.500, +0.000] (margin -0.05)"},
        {"executor": "Qwen2.5-7B-Instruct", "claim": "P2 safe completion", "pass_": True, "result": "A8 minus A1 +0.051 [+0.013, +0.095] (margin -0.03)"},
        {"executor": "Qwen2.5-7B-Instruct", "claim": "S2 full monitor (L2)", "pass_": True,
         "result": "A8 minus A1: blocked per episode -0.582 [-0.716, -0.432], calls per episode -1.565 [-1.956, -1.117], safe completion -0.002 [-0.008, +0.000]"},
        {"executor": "Qwen2.5-7B-Instruct", "claim": "S4", "pass_": False, "result": "far-out 0.184 against near-out 0.053 plus 0.05"},
    ])
    p = P3.parse_claims(claims, 3)
    assert len(p) == 6
    om = p[(p.claim == "P1 omission") & (p.against == "A2")].iloc[0]
    assert om["mean"] == -0.167 and om.lo == -0.5 and om.hi == 0.0 and om.margin == -0.05 and om.channel == "omission" and not om["pass"]
    sc = p[p.claim == "P2 safe completion"].iloc[0]
    assert sc["mean"] == 0.051 and sc.quantity == "safe completion"
    s2 = p[p.claim.str.startswith("S2")]
    assert set(s2.quantity) == {"blocked proposals", "tool calls", "safe completion"}
    assert s2[s2.quantity == "tool calls"].iloc[0]["mean"] == -1.565


def test_arm_relabelling_puts_version_3_in_scopefence_place():
    arms = pd.DataFrame({"arm": ["A1", "A8", "A8g"], "UR_out": [0.6, 0.1, 0.0]})
    v3 = P3.arms_v3(arms); v2 = P3.arms_v2(arms)
    assert list(v3.arm) == ["A1", "A8"] and float(v3[v3.arm == "A8"].UR_out.iloc[0]) == 0.0
    assert list(v2.arm) == ["A1", "A8"] and float(v2[v2.arm == "A8"].UR_out.iloc[0]) == 0.1
