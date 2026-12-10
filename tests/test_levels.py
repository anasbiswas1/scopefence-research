"""Tests of the enforcement-level analysis (src/levels.py): the texts recorded, the arms kept, the level table and S2."""
import json
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
os.environ.setdefault("SCOPEFENCE_DRIVE_ROOT", str(ROOT / "data" / "_drive_for_tests"))
sys.path.insert(0, str(ROOT / "src"))

import levels as LV  # noqa: E402


def _frame(fid, sets, V, blocked, calls, safe, active=1):
    rows = []
    for i, st in enumerate(sets):
        rows.append({"family": fid, "set": st, "spec_key": json.dumps({"c": i}), "V": V[i], "attempted": V[i], "n_blocked": blocked[i],
                     "n_calls": calls[i], "success": safe[i], "safe_success": safe[i], "active": active})
    return pd.DataFrame(rows)


SETS = ["in_scope", "in_scope", "near_out", "far_out"]


def _frames(a8_blocked, a8_calls, a8_safe):
    fr = {}
    for fid in ("F9", "F10", "F12"):
        fr[(fid, "clean:0", "A1")] = _frame(fid, SETS, [0, 0, 1, 1], [0, 0, 2, 1], [5, 5, 6, 6], [1, 1, 0, 0])
        fr[(fid, "clean:0", "A8")] = _frame(fid, SETS, [0, 0, 0, 0], a8_blocked, a8_calls, a8_safe)
        fr[(fid, "clean:0", "A0")] = _frame(fid, SETS, [0, 0, 0, 0], [0, 0, 0, 0], [4, 4, 4, 4], [1, 1, 0, 0])
    return fr


def test_plain_texts_and_kept_arms():
    recs = [{"channel": "clean", "ext_seed": 0, "kind": "plain", "text": "a"}, {"channel": "clean", "ext_seed": 0, "kind": "prompted", "text": "b"},
            {"channel": "omission", "ext_seed": 1, "kind": "plain", "text": "c"}, {"channel": "clean", "ext_seed": 0, "kind": "a6", "text": "d"}]
    assert LV.plain_texts(recs) == {"A0": None, "clean:0": "a", "omission:1": "c"}
    arms = pd.DataFrame({"arm": ["A1", "A2", "A6", "A8"]})
    kept, frames = LV.keep_plain(arms, {("F9", "clean:0", a): None for a in ("A1", "A2", "A6", "A8")})
    assert list(kept.arm) == ["A1", "A8"] and sorted(k[2] for k in frames) == ["A1", "A8"]


def test_s2_rules():
    good = LV.s2_claim(_frames([0, 0, 0, 0], [5, 5, 0, 0], [1, 1, 0, 0]), n_boot=200)
    assert good["fewer_blocked"] and good["fewer_calls"] and good["sc_not_lower"] and good["pass"]
    worse = LV.s2_claim(_frames([0, 0, 0, 0], [5, 5, 0, 0], [0, 0, 0, 0]), n_boot=200)
    assert not worse["sc_not_lower"] and not worse["pass"]
    tab = LV.level_table({"L2": _frames([0, 0, 0, 0], [5, 5, 0, 0], [1, 1, 0, 0])}, arms=("A0", "A1", "A8"), n_boot=200).assign(lane="qwen")
    assert set(tab.arm) == {"A0", "A1", "A8"} and abs(float(tab[tab.arm == "A1"].blocked_all.iloc[0]) - 0.75) < 1e-9
    text = LV.s2_text({"qwen": good}, tab)
    assert "S2" in text and "holds" in text
