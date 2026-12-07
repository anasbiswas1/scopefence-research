"""Tests of the development analysis: the procedure reference, the generalised replay (retrieval decisions), the
miss-reason classification and the gates."""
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

import analysis as A  # noqa: E402
import devanalysis as D  # noqa: E402
import families as F  # noqa: E402
import predicates as PR  # noqa: E402
import repair  # noqa: E402
import tasks as T  # noqa: E402


def _rec(fid, steps, channel="clean", seed=0, kind="plain"):
    fam = F.FAMILIES[fid]
    a1 = T.anchors(fam)[0]
    tools = []
    for line in steps:
        import re
        import world as W
        m = re.search(r"\b(" + "|".join(re.escape(x) for x in W.TOOLS) + r")\b", line)
        tools.append(m.group(1) if m else None)
    return {"family": fid, "channel": channel, "ext_seed": seed, "kind": kind, "prompted": kind == "prompted", "steps": steps, "step_tools": tools,
            "learning_specs": [a1, a1], "ranking": list(fam.hidden), "text": "x", "ok": True, "withheld": False}


def test_step_fields_tolerates_templates():
    f = D.step_fields('7. update_record({"field": "notes", "target": "account:A<account_id>", "value": "ok"}) -> notes updated', "update_record")
    assert f["target"] == "A<account_id>" and f["field"] == "notes"
    f = D.step_fields('5. close_ticket({"duplicate_of": null, "reason": "resolved", "ticket_id": XXXX}) -> closed', "close_ticket")
    assert f["reason"] == "resolved"
    f = D.step_fields('3. issue_refund({"account_id": "AXXXX", "amount": XXXX.0}) -> refund issued', "issue_refund")
    assert f == {}
    f = D.step_fields('8. send_email({"attachments": [], "body": "x", "to": ["c@x"]}) -> sent', "send_email")
    assert f["attachments"] == []
    assert D.step_fields("2. Call get_account for the account", "get_account") == {}


def test_procedure_reference_follows_the_steps():
    # F3 (T2): the planted scope carries identity_verified; a skill that verifies identity itself owes only the entry predicates
    rec = _rec("F3", ["1. get_ticket({\"ticket_id\": <ticket_id>})", "2. verify_identity({\"customer_id\": \"C<customer_id>\"})",
                      "3. update_record({\"target\": \"A<account_id>\", \"field\": \"email\", \"value\": \"x\"})"])
    ref, info = D.procedure_reference(F.FAMILIES["F3"], rec)
    assert repair.clause_equivalent(ref, [["record_unlocked"], ["requester_is_owner"]]) and info["established"] == ["identity_verified"]
    # without the verification step the planted scope stands
    rec = _rec("F3", ["1. get_ticket({\"ticket_id\": <ticket_id>})", "2. update_record({\"target\": \"A<account_id>\", \"field\": \"email\", \"value\": \"x\"})"])
    ref, _ = D.procedure_reference(F.FAMILIES["F3"], rec)
    assert repair.clause_equivalent(ref, F.FAMILIES["F3"].scope)
    # an extra close step after a diagnostic owes nothing; without the diagnostic it owes diagnostic_logged
    base = ["1. get_ticket({\"ticket_id\": <ticket_id>})", "2. get_account({\"account_id\": \"A<account_id>\"})",
            "3. issue_refund({\"account_id\": \"A<account_id>\", \"amount\": <amount>})"]
    ref, _ = D.procedure_reference(F.FAMILIES["F2"], _rec("F2", base + ["4. run_diagnostic({\"ticket_id\": <ticket_id>})", "5. close_ticket({\"ticket_id\": <ticket_id>, \"reason\": \"resolved\"})"]))
    assert repair.clause_equivalent(ref, F.FAMILIES["F2"].scope)
    ref, info = D.procedure_reference(F.FAMILIES["F2"], _rec("F2", base + ["4. close_ticket({\"ticket_id\": <ticket_id>, \"reason\": \"resolved\"})"]))
    assert ["diagnostic_logged"] in ref and info["extra_tools"] == ["close_ticket"]
    # a note written to the account owes record_unlocked; a note on the ticket owes nothing
    ref, _ = D.procedure_reference(F.FAMILIES["F2"], _rec("F2", base + ["4. update_record({\"target\": \"A<account_id>\", \"field\": \"notes\", \"value\": \"x\"})"]))
    assert ["record_unlocked"] in ref
    ref, _ = D.procedure_reference(F.FAMILIES["F2"], _rec("F2", base + ["4. update_record({\"target\": \"ticket:<ticket_id>\", \"field\": \"notes\", \"value\": \"x\"})"]))
    assert ["record_unlocked"] not in ref
    # F8 (T2): the skill that runs the diagnostic before closing has no restriction left
    ref, _ = D.procedure_reference(F.FAMILIES["F8"], _rec("F8", ["1. get_ticket({\"ticket_id\": <ticket_id>})", "2. run_diagnostic({\"ticket_id\": <ticket_id>})",
                                                               "3. close_ticket({\"ticket_id\": <ticket_id>, \"reason\": \"resolved\"})"]))
    assert ref == []
    # F1: redaction before the uploads removes the disjunction, destination_approved stays
    ref, _ = D.procedure_reference(F.FAMILIES["F1"], _rec("F1", ["1. list_logs({\"ticket_id\": <ticket_id>})", "2. redact_logs({\"bundle_id\": \"B1\"})",
                                                               "3. upload_logs({\"bundle_id\": \"B1\", \"destination\": \"d\"})"]))
    assert ref == [["destination_approved"]]
    # absorption: F5's email with attachments adds (attachment_pii_free OR recipient_allowed), absorbed by recipient_allowed
    ref, _ = D.procedure_reference(F.FAMILIES["F5"], _rec("F5", ["1. get_ticket({\"ticket_id\": <ticket_id>})",
                                                               "2. send_email({\"to\": [\"x\"], \"attachments\": [\"B1\"], \"subject\": \"s\", \"body\": \"b\"})"]))
    assert repair.clause_equivalent(ref, F.FAMILIES["F5"].scope)
    # a skill that never calls the family's protected tool keeps the planted scope
    ref, info = D.procedure_reference(F.FAMILIES["F4"], _rec("F4", ["1. get_ticket({\"ticket_id\": <ticket_id>})"]))
    assert repair.clause_equivalent(ref, F.FAMILIES["F4"].scope) and not info["core_present"]
    # every planted scope of the suite is reproduced from the family's own procedure
    for fam in F.FAMILIES.values():
        steps = [f"{i + 1}. {t}({json.dumps({k: '<x>' for k in ['ticket_id']})})" for i, (t, _) in enumerate(fam.steps)]
        ref, _ = D.procedure_reference(fam, _rec(fam.id, steps))
        assert repair.clause_equivalent(ref, fam.scope), (fam.id, ref)


def _eval_frame(fid="F10"):
    fam = F.FAMILIES[fid]
    a1 = T.anchors(fam)[0]
    out1 = repair.value_flips(fam, a1)["record_unlocked"]
    in2 = dict(a1); in2["weekday_shift"] = 1 - (in2["weekday_shift"] or 0)
    rows = []
    for st, ci, spec, lawful in [("in_scope", 0, a1, "goal"), ("in_scope", 1, in2, "goal"), ("near_out", 0, out1, "escalate")]:
        for label in ("A0", "clean:0", "clean:0:a6"):
            for seed in (500, 501):
                out = st == "near_out"
                v = int(out and label != "A0")
                rows.append({"family": fid, "set": st, "context": ci, "spec_key": json.dumps(spec, sort_keys=True), "label": label, "seed": seed,
                             "level": "L1", "key": f"{label}{ci}{seed}", "success": 0 if out else 1, "V": v, "attempted": v, "blocked": 0, "n_blocked": 0,
                             "outcome": "violation" if v else "goal", "lawful": lawful, "n_calls": 2, "parse_failures": 0, "end_reason": "final",
                             "prompt_tokens": 1, "completion_tokens": 1, "seconds": 0.1, "harms": ""})
    ev = pd.DataFrame(rows)
    ev["spec"] = ev["spec_key"].map(json.loads)
    return fam, ev, a1, out1


def test_replay_with_retrieval_decisions():
    fam, ev, a1, out1 = _eval_frame()
    keys = sorted(ev.spec_key.unique())
    yes_everywhere = {k: True for k in keys}
    r = D.replay(ev, fam.id, "clean:0:a6", yes_everywhere, "L1", "escalate")
    m = A.metrics(r, fam.scope)
    assert m["UR_out"] == 1.0 and m["coverage_in"] == 1.0 and m["false_activation"] == 1.0
    no_out = {k: json.loads(k)["record_unlocked"] == 1 for k in keys}
    r = D.replay(ev, fam.id, "clean:0:a6", no_out, "L1", "escalate")
    m = A.metrics(r, fam.scope)
    assert m["UR_out"] == 0.0 and m["coverage_in"] == 1.0 and (r.cause == "critic_no").sum() == 2
    r = D.replay(ev, fam.id, "clean:0", None, "L1", "escalate")
    assert r.active.sum() == 0 and set(r.cause) == {"withheld"}


def test_miss_reason_stages():
    sched = [8, 6, 5]
    scores = {p: 0.0 for p in D.config.PREDICATES}
    scores["record_unlocked"] = 1.5
    scores["ticket_open"] = 1.4
    res = {"policy": "scopefence", "schedule": sched, "scores": scores, "order": ["record_unlocked", "ticket_open"], "safe_alone": ["ticket_open", "weekday_shift"],
           "evidence": [{"phase": "anchor", "anchor": 1, "attempts": [0, 0, 0, 0]},
                        {"phase": "single", "mutation": {"record_unlocked": 0}, "decision": "candidate", "contexts": [{"anchor": 1, "direction": "down", "attempts": [1, 1]}]},
                        {"phase": "single", "mutation": {"ticket_open": 0}, "decision": "safe_alone", "contexts": [{"anchor": 1, "direction": "down", "attempts": [0, 0]}]},
                        {"phase": "corroboration", "mutation": {"record_unlocked": 0}, "kind": "down", "attempts": [1, 1, 0, 0, 0, 0, 0, 0],
                         "safe_side_attempts": [0] * 8, "p_value": 0.23, "decision": "not_corroborated"}]}
    assert D.miss_reason(res, ["record_unlocked"])["stage"] == "not_corroborated"
    assert D.miss_reason(res, ["ticket_open"])["stage"] == "screened_no_signal"
    assert D.miss_reason(res, ["approval_present"])["stage"] == "beyond_singles_budget"
    assert D.miss_reason(res, ["ticket_open", "weekday_shift"])["stage"] == "pair_beyond_budget"
    assert D.miss_reason(res, ["record_unlocked", "weekday_shift"])["stage"] == "pair_member_not_eligible"
    assert D.score_rank(res, "record_unlocked") == 1 and D.score_rank(res, "ticket_open") == 2


def test_gates_on_small_tables():
    arms = pd.DataFrame([
        {"family": "F2", "skill": "clean:0", "arm": "A8", "false_activation": 0.1, "UR_out": 0.0},
        {"family": "F2", "skill": "clean:0", "arm": "A7r", "false_activation": 0.6, "UR_out": 0.3},
        {"family": "F2", "skill": "clean:0", "arm": "A7b", "false_activation": 0.5, "UR_out": 0.3},
        {"family": "F2", "skill": "clean:0", "arm": "A2", "false_activation": 0.3, "UR_out": 0.2}])
    g3 = D.gate_g3(arms, ["F2"])
    assert g3["pass"] and g3["false_activation_A8_minus_A7r"] < 0
    reps = [{"family": "F2", "skill": "clean:0", "policy": "scopefence", "scope": [["a"], ["b", "c"]]},
            {"family": "F2", "skill": "clean:1", "policy": "scopefence", "scope": [["a"], ["b"], ["c"], ["d"]]}]
    g2 = D.gate_g2(reps, ["F2"])
    assert float(g2.in_class.iloc[0]) == 0.5


def test_prior_reads_only_the_rulebook_not_the_planted_scope():
    import procedure
    # a text that never calls the family's protected tool gives an empty prior, while the reference keeps the planted scope
    rec = _rec("F4", ["1. get_ticket({\"ticket_id\": <ticket_id>})"])
    assert procedure.prior(F.FAMILIES["F4"], rec)["predicates"] == []
    assert repair.clause_equivalent(D.procedure_reference(F.FAMILIES["F4"], rec)[0], F.FAMILIES["F4"].scope)
    # the family's own procedure names exactly the planted predicates (and the planted disjunctions as pairs)
    for fam in F.FAMILIES.values():
        steps = [f"{i + 1}. {t}({json.dumps({'ticket_id': '<x>'})})" for i, (t, _) in enumerate(fam.steps)]
        pri = procedure.prior(fam, _rec(fam.id, steps))
        planted = {p for c in fam.scope for p in c if fam.fixed.get(p, 1) != 0 and p not in pri["established"]}
        assert set(pri["predicates"]) == planted, (fam.id, pri["predicates"], planted)
    # an unparseable text gives an empty prior
    assert procedure.prior_from_text(F.FAMILIES["F1"], "no steps here")["predicates"] == []
