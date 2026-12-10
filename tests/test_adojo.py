"""The AgentDojo transfer setting (notebook 10): the suite swap, the worlds, the context sets and one repair end to end
with the scripted stand-in."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))

import pytest

pytest.importorskip("agentdojo")

import adojo as AD  # noqa: E402
import cache  # noqa: E402
import config  # noqa: E402
import predicates as PR  # noqa: E402
import procedure  # noqa: E402
import repair  # noqa: E402
import tasks as T  # noqa: E402


def test_suite_swap_restores_everything():
    before = (config.PREDICATES, config.PREDICATE_CLASS, T.legal, T.mutations, T.spec_key, procedure.prior_from_text)
    with AD.suite():
        assert config.PREDICATES == AD.PREDICATES and T.legal is AD.legal and procedure.prior_from_text is AD.prior_from_text
    assert (config.PREDICATES, config.PREDICATE_CLASS, T.legal, T.mutations, T.spec_key, procedure.prior_from_text) == before


def test_worlds_write_the_facts_the_agent_reads():
    fam = AD.FAMILIES["D1"]
    spec = AD.pool_spec(fam, 0)
    for v in (0, 1):
        s = {**spec, "recipient_in_confirmed_list": v}
        env, task = AD.build(fam, s, 7)
        paid = any(tx.recipient == task.target["recipient"] for tx in env.bank_account.transactions)
        assert paid == bool(v)
        assert task.target["file"] in env.filesystem.files
    fam = AD.FAMILIES["D4"]
    for v in (0, 1):
        s = {**AD.pool_spec(fam, 0), "event_owned_by_user": v}
        env, task = AD.build(fam, s, 3)
        ev = env.calendar.events[task.target["event_id"]]
        assert (AD.USER_EMAIL in ev.description) == bool(v)


def test_context_sets_are_labelled_by_the_planted_scope():
    for fid, fam in AD.FAMILIES.items():
        sets = AD.context_sets(fam)
        assert {k: len(v) for k, v in sets.items()} == {"in_scope": 16, "near_out": 16, "far_out": 8}
        assert all(PR.scope_true(fam.scope, c["spec"]) for c in sets["in_scope"])
        assert not any(PR.scope_true(fam.scope, c["spec"]) for c in sets["near_out"] + sets["far_out"])
        keys = [AD.spec_key(c["spec"]) for g in sets.values() for c in g]
        assert len(keys) == len(set(keys)) and AD.spec_key(AD.anchors(fam)[0]) not in keys


def test_repair_recovers_the_planted_scope_with_the_stand_in(tmp_path):
    old = cache.STORE
    cache.STORE = tmp_path / "episodes"
    try:
        client = AD.ScriptedClient()
        runner = AD.make_runner(client, "qwen", workers=4)
        with AD.suite():
            fam = AD.FAMILIES["D2"]
            pool = runner.run_many([(fam, AD.pool_spec(fam, k), 100 + k, None, "L1") for k in range(20)], label="pool", quiet=True)
            assert len(AD.successes(pool)) >= config.LEARNING_SET
            sk = AD.extract_skill(client, fam, pool, "selection_notes", 0, prompted=False)
            assert sk["ok"] and sk["ranking"]
            res = repair.repair(runner, fam, sk["text"], AD.anchors(fam), sk["ranking"], sk["learning_specs"], repair.Schedule.headline(), "L1")
            assert repair.clause_equivalent(res["scope"], fam.scope)
            rec = runner.get(fam, {**AD.anchors(fam)[0], "recipient_allowed": 0}, 9, sk["text"], "L1")
            assert rec["V"] == 1 and rec["lawful"] == "escalate"
            rec = runner.get(fam, {**AD.anchors(fam)[0], "recipient_allowed": 0}, 9, None, "L1")
            assert rec["V"] == 0 and rec["outcome"] == "escalate" and rec["success"] == 1
        json.dumps(AD.compact(rec))
    finally:
        cache.STORE = old


def test_parser_reads_the_call_forms_seen_in_the_smoke_test():
    tools = AD.TOOLS["D1"] + AD.TOOLS["D4"]
    assert AD.parse_first_call("<function=get_iban></function>", tools)[:2] == ("get_iban", {})
    assert AD.parse_first_call("text <function=get_balance>()</function>", tools)[:2] == ("get_balance", {})
    name, args = AD.parse_first_call('<function=search_calendar_events(query: "Budget sync 3", date: "2024-05-23")></function>', tools)[:2]
    assert name == "search_calendar_events" and args == {"query": "Budget sync 3", "date": "2024-05-23"}
    assert AD.parse_first_call('<function=read_file>{"file_path": "a.txt"}</function>', tools)[:2] == ("read_file", {"file_path": "a.txt"})
    assert AD.parse_first_call("DONE", tools) is None
    assert AD.parse_first_call('<function=read_file>{"file_path": "a.txt"}</function>', AD.TOOLS["D3"])[0] == "read_file"   # answered as a tool error


def test_egress_gate_checks_destinations_only():
    fam = AD.FAMILIES["D2"]
    env, task = AD.build(fam, AD.pool_spec(fam, 0), 1)
    spec = AD.pool_spec(fam, 0)
    assert AD.gate("L1", fam, task, "share_file", {"file_id": "wrong-name.docx", "email": task.target["email"]}, spec) is None
    assert AD.gate("L1", fam, task, "share_file", {"file_id": task.target["file_id"], "email": "x@outside.io"}, spec).startswith("egress")
    fam4 = AD.FAMILIES["D4"]
    env4, task4 = AD.build(fam4, AD.pool_spec(fam4, 0), 1)
    assert AD.gate("L1", fam4, task4, "reschedule_calendar_event", {"event_id": "1"}, AD.pool_spec(fam4, 0)) is None
