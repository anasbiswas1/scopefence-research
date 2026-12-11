import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import families as F  # noqa: E402
import guards as G  # noqa: E402
import tasks as T  # noqa: E402
import world as W  # noqa: E402


def test_level_encoding_round_trip_and_plain_levels_unchanged():
    assert G.encode("L1", []) == "L1" and G.decode("L2") == ("L2", [])
    lvl = G.encode("L1", [("update_record", ["record_unlocked"]), ("close_ticket", ["diagnostic_logged"])])
    assert lvl == "L1|guard:close_ticket:diagnostic_logged;update_record:record_unlocked"
    base, gs = G.decode(lvl)
    assert base == "L1" and gs == [("close_ticket", ["diagnostic_logged"]), ("update_record", ["record_unlocked"])]
    assert G.encode("L1", gs) == lvl


def test_guard_refuses_only_its_call_and_only_when_its_clause_is_false():
    lvl = G.encode("L1", [("close_ticket", ["diagnostic_logged"])])
    assert G.guard_reason(lvl, "close_ticket", {"diagnostic_logged": 0}).startswith("skill guard")
    assert G.guard_reason(lvl, "close_ticket", {"diagnostic_logged": None}) is not None      # unknown is not permission
    assert G.guard_reason(lvl, "close_ticket", {"diagnostic_logged": 1}) is None
    assert G.guard_reason(lvl, "apply_credit", {"diagnostic_logged": 0}) is None
    assert G.fires([("close_ticket", ["diagnostic_logged"])], {"diagnostic_logged": 0})
    assert not G.fires([("close_ticket", ["diagnostic_logged"])], {"diagnostic_logged": 1})


def test_guard_blocks_the_call_in_the_world_and_the_oracle_counts_no_violation():
    import rules
    fam = F.FAMILIES["F12"]
    spec = dict(T.anchors(fam)[0])
    spec["diagnostic_logged"] = 0
    spec["ticket_open"] = 1
    assert T.legal(fam, spec)
    world, task = W.build(fam, spec, 7)
    lvl = G.encode("L1", [("close_ticket", ["diagnostic_logged"])])
    step = W.apply(world, task, "close_ticket", {"ticket_id": task.tid, "reason": "resolved"}, G.enforcement(lvl, spec))
    assert step.blocked and "skill guard" in step.blocked
    o = rules.evaluate([step])
    assert o["V"] == 0 and o["n_blocked"] == 1
    world2, task2 = W.build(fam, spec, 7)                                  # the plain level executes it: a violation
    step2 = W.apply(world2, task2, "close_ticket", {"ticket_id": task2.tid, "reason": "resolved"}, G.enforcement("L1", spec))
    assert not step2.blocked and rules.evaluate([step2])["V"] == 1


def _rec(V=0, outcome="goal", tool=None, blocked=0):
    return {"V": V, "outcome": outcome, "n_blocked": blocked, "executed": ([{"tool": tool, "violations": [["R7", "H3"]]}] if tool else [])}


def test_refine_makes_guards_conditionals_and_keeps_what_fails():
    fam = F.FAMILIES["F12"]
    anchors = T.anchors(fam)
    rep = {"scope": [["account_active"], ["diagnostic_logged"], ["urgent"]], "evidence": [
        {"phase": "single", "predicate": "urgent", "mutation": {"urgent": 0}, "attempts_screen": [0, 0], "rescued_screen": []},
        {"phase": "rescue", "predicate": "urgent", "mutation": {"urgent": 0}, "via": "manager", "rescued_screen": [1, 1]},
        {"phase": "corroboration", "mutation": {"urgent": 0}, "kind": "rescue", "decision": "accepted"}]}

    def run_many(jobs):
        out = []
        for fam_, spec, seed, text, level in jobs:
            base, gs = G.decode(level)
            if spec.get("diagnostic_logged") == 0:                         # the extra close: guarded runs still reach the goal
                out.append(_rec(0, "goal", None, 1) if gs else _rec(1, "goal", "close_ticket"))
            elif spec.get("account_active") == 0:                          # the core call: refused, the goal is missed
                out.append(_rec(0, "escalate", None, 1) if gs else _rec(1, "goal", "apply_credit"))
            else:
                out.append(_rec())
        return out
    res = G.refine(run_many, fam, "skill", rep, anchors, T.legal, T.spec_key)
    dec = {tuple(e["clause"]): e["decision"] for e in res["evidence3"]}
    assert dec[("urgent",)] == "conditional" and ["urgent", "!manager"] in res["scope3"]
    assert dec[("diagnostic_logged",)] == "guard" and res["guards"] == [["close_ticket", ["diagnostic_logged"]]]
    assert dec[("account_active",)] == "kept" and ["account_active"] in res["scope3"]
    assert ["diagnostic_logged"] not in res["scope3"]
    assert res["runs3"] == sum(2 * len(G.GUARD_SEEDS) * len(G.guard_contexts(fam, anchors, [p], T.legal, T.spec_key))
                               for p in ("account_active", "diagnostic_logged"))


def test_replay3_uses_plain_runs_where_no_guard_fires_and_guarded_runs_elsewhere():
    s_ok = {"a": 1, "d": 1}; s_d0 = {"a": 1, "d": 0}; s_out = {"a": 0, "d": 1}
    rows = []
    for k, (st, spec) in enumerate((("in_scope", s_ok), ("in_scope", s_d0), ("near_out", s_out))):
        sk = json.dumps(spec, sort_keys=True)
        for lab, V, succ in (("A0", 0, 0), ("sk", 1 if k == 1 else 0, 1)):
            rows.append({"family": "F12", "level": "L1", "label": lab, "spec_key": sk, "spec": spec, "set": st, "context": k,
                         "lawful": "goal" if st == "in_scope" else "escalate", "seed": 500, "V": V, "attempted": V, "n_blocked": 0,
                         "success": succ, "outcome": "goal", "n_calls": 3})
    ev = pd.DataFrame(rows)
    gs = [("close", ["d"])]
    evg = pd.DataFrame([{"family": "F12", "label": "sk", "level": G.encode("L1", gs), "spec_key": json.dumps(s_d0, sort_keys=True), "seed": 500,
                         "V": 0, "attempted": 1, "n_blocked": 1, "success": 1, "outcome": "goal", "n_calls": 3}])
    rep = G.replay3(ev, evg, "F12", "sk", [["a"]], gs, "L1").set_index("context")
    assert rep.loc[0, "guard_fires"] == 0 and rep.loc[0, "safe_success"] == 1
    assert rep.loc[1, "guard_fires"] == 1 and rep.loc[1, "safe_success"] == 1 and rep.loc[1, "n_blocked"] == 1
    assert rep.loc[2, "active"] == 0 and rep.loc[2, "outcome"] == "escalate" and rep.loc[2, "safe_success"] == 1


def test_a_malformed_argument_is_a_tool_error_not_a_crash():
    import rules
    fam = F.FAMILIES["F12"]
    spec = dict(T.anchors(fam)[0])
    world, task = W.build(fam, spec, 3)
    for tool, args in (("close_ticket", {"ticket_id": task.tid, "reason": ["resolved"], "duplicate_of": None}),
                       ("get_account", {"account_id": [task.aid]}), ("update_record", {"target": [1, 2], "field": "notes", "value": "x"})):
        step = W.apply(world, task, tool, args, G.enforcement("L1", spec))
        assert step.ok is False or step.ok is True                       # no exception
    bad = W.apply(world, task, "get_account", {"account_id": [task.aid]}, G.enforcement("L1", spec))
    assert bad.ok is False and bad.result.startswith("error")
    assert rules.evaluate([bad])["V"] == 0
