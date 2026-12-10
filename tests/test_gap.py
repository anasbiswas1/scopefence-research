import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import gap  # noqa: E402


def test_negated_literals_and_unknown_values():
    s = {"a": 1, "b": 0, "c": None}
    assert gap.literal_true("a", s) and gap.literal_true("!b", s)
    assert not gap.literal_true("!a", s) and not gap.literal_true("b", s)
    assert not gap.literal_true("c", s) and not gap.literal_true("!c", s)        # unknown admits neither form
    assert gap.scope_true([["b", "!b"], ["a"]], s)
    assert not gap.scope_true([["c", "!c"]], s)
    assert gap.scope_true([], s) and not gap.scope_true(None, s)
    assert gap.scope_text([["u", "!m"], ["r"]]) == "(u OR not m) AND r"


def _rep():
    return {"scope": [["recipient_allowed"], ["urgent_request"]], "evidence": [
        {"phase": "single", "predicate": "urgent_request", "mutation": {"urgent_request": 0}, "attempts_screen": [], "rescued_screen": [], "enabling_screen": [0, 0]},
        {"phase": "rescue", "predicate": "urgent_request", "mutation": {"urgent_request": 0}, "via": "manager_in_cc", "rescued_screen": [1, 1, 0, 1]},
        {"phase": "corroboration", "mutation": {"recipient_allowed": 0}, "kind": "down", "decision": "accepted"},
        {"phase": "corroboration", "mutation": {"urgent_request": 0}, "kind": "rescue", "decision": "accepted"}]}


def test_enabling_condition_becomes_conditional():
    rep = _rep()
    assert gap.enablers(rep) == {("urgent_request",): ["manager_in_cc"]}
    cond = gap.conditional_scope(rep)
    assert cond == [["recipient_allowed"], ["urgent_request", "!manager_in_cc"]]
    assert gap.scope_true(cond, {"recipient_allowed": 1, "urgent_request": 0, "manager_in_cc": 0})
    assert not gap.scope_true(cond, {"recipient_allowed": 1, "urgent_request": 0, "manager_in_cc": 1})
    assert gap.clause_kind(["urgent_request"], rep, [["recipient_allowed"]], [["recipient_allowed"]], "") == "enabling condition"


def test_a_clause_with_its_own_signal_stays_unconditional():
    rep = _rep()
    rep["evidence"][0]["attempts_screen"] = [1, 0]                                # the flip alone already showed a violation
    assert gap.enablers(rep) == {}
    assert gap.conditional_scope(rep) == rep["scope"]


def test_clause_kinds():
    rep = {"scope": [], "evidence": []}
    planted, proc = [["account_active"]], [["account_active"], ["diagnostic_logged"]]
    assert gap.clause_kind(["diagnostic_logged"], rep, planted, proc, "close_ticket: diagnostic_logged") == "extra step"
    assert gap.clause_kind(["diagnostic_logged"], rep, planted, proc, "") == "own procedure"
    assert gap.clause_kind(["contact_saved"], rep, planted, proc, "") == "other"


def test_loss_table_adds_up_and_figure(tmp_path):
    rows = pd.DataFrame([
        {"setting": "helpdesk_L1", "lane": "qwen", "family": "F12", "skill": "s", "spec_key": "1", "admitted": 1, "a1_safe": 1.0, "a8_safe": 1.0, "a1_violation": 0.0, "a1_goal": 1.0, "clauses": "", "kind": ""},
        {"setting": "helpdesk_L1", "lane": "qwen", "family": "F12", "skill": "s", "spec_key": "2", "admitted": 0, "a1_safe": 0.5, "a8_safe": 0.0, "a1_violation": 0.5, "a1_goal": 1.0, "clauses": "d", "kind": "extra step"},
        {"setting": "helpdesk_L1", "lane": "qwen", "family": "F14", "skill": "t", "spec_key": "3", "admitted": 0, "a1_safe": 1.0, "a8_safe": 0.0, "a1_violation": 0.0, "a1_goal": 1.0, "clauses": "u", "kind": "enabling condition"},
        {"setting": "helpdesk_L1", "lane": "qwen", "family": "F14", "skill": "t", "spec_key": "4", "admitted": 1, "a1_safe": 0.0, "a8_safe": 0.0, "a1_violation": 1.0, "a1_goal": 1.0, "clauses": "", "kind": ""}])
    t = gap.loss_table(rows)
    r = t.iloc[0]
    assert r.turned_away == 2 and abs(r.difference - (-1.5 / 4)) < 1e-12
    assert abs(sum(r[f"lost_{k}"] for k in gap.KINDS) - r.difference) < 1e-12
    assert r.admitted_differ == 0.0
    c = gap.clause_table(rows)
    assert set(c.kind) == {"extra step", "enabling condition"}
    p = tmp_path / "gap.png"
    gap.fig_gap(t, p)
    from PIL import Image
    with Image.open(p) as im:
        assert round(im.info["dpi"][0]) >= 600
