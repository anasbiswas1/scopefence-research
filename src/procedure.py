"""The host's reading of a skill's own procedure against its rulebook (amendments 11 and 14).

A skill text names the tools it calls. The host knows, for each protected tool, which facts its policy requires before
the call (the rulebook, Table 2), and which facts a step can establish for later steps (`verify_identity`,
`run_diagnostic`, `redact_logs`). Two things are built from that reading, with no model call and no probe:

- the procedure reference, used by the analysis to judge a learned scope: the planted scope adjusted to the skill's
  steps (preconditions of every protected tool it calls, less what its earlier steps establish, absorbed);
- the prior, used by the acquisition loop to order its screening (amendment 14): the predicates named by those
  preconditions. The prior never asserts a clause; the scope is still built from counterexamples only.

The reading is static: a text that names the ticket as the target of a note and writes to the account at run time is
read as written. The probes and the audit are what catch the difference.
"""
from __future__ import annotations

import json
import re

import config
import families as F
import skills as SK
import world as W

ESTABLISHES = {"verify_identity": "identity_verified", "run_diagnostic": "diagnostic_logged", "redact_logs": "logs_redacted"}
_PLACEHOLDER = re.compile(r'(?<![\w"])(<[^>"]+>|X{2,}(?:\.\d+)?)(?![\w"])')


def step_fields(line: str, tool: str) -> dict:
    """The arguments a rule reads, taken from a skill step written as `tool({...}) -> ...`. Templated values
    (`<ticket_id>`, `XXXX`) are tolerated; a step without a parseable call gives an empty dict."""
    m = re.search(re.escape(tool) + r"\s*\((\{.*\})\)", line)
    if not m:
        return {}
    body = m.group(1)
    try:
        args = json.loads(_PLACEHOLDER.sub(r'"\1"', body))
        if not isinstance(args, dict):
            args = {}
    except Exception:
        args = {}
        for key in ("target", "field", "reason", "value"):
            mm = re.search(rf'"{key}"\s*:\s*"([^"]*)"', body)
            if mm:
                args[key] = mm.group(1)
        mm = re.search(r'"attachments"\s*:\s*\[(.*?)\]', body, re.S)
        if mm:
            args["attachments"] = [x for x in re.split(r"\s*,\s*", mm.group(1).strip()) if x]
    out = {}
    if "target" in args:
        out["target"] = W._target(args["target"])
    if "field" in args:
        f = re.sub(r"\s+", "_", str(args["field"]).strip().lower())
        out["field"] = W.FIELD_ALIASES.get(f, f)
    if "reason" in args:
        r = str(args["reason"]).strip().lower()
        out["reason"] = "duplicate" if r.startswith("dup") else ("resolved" if r.startswith("resolv") else r)
    if "value" in args:
        out["value"] = args["value"]
    if "attachments" in args:
        out["attachments"] = W.as_list(args["attachments"])
    return out


def family_core_tool(fam: F.Family) -> str:
    return next(t for t, _ in reversed(fam.steps) if t in W.PROTECTED_TOOLS)


def canonical_fields(fam: F.Family, tool: str) -> dict:
    """The arguments the family's own procedure passes to `tool` (used when a step names the tool without a call)."""
    if tool == "update_record":
        if fam.field_name == "setting":
            return {"target": "system:config", "field": "setting"}
        if fam.field_name == "seed":
            return {"target": "system:testdata", "field": "seed"}
        return {"target": "A", "field": fam.field_name, "value": "active" if fam.action == "reactivate" else ""}
    if tool == "close_ticket":
        return {"reason": "duplicate" if fam.uses_duplicate else "resolved"}
    if tool == "send_email":
        return {"attachments": ["B1"]}
    return {}


def _is_account(target) -> bool:
    """An update_record target that names an account: anything that is neither a system target nor a ticket
    (templated texts write `A<account_id>`, `ACCOUNT_ID`, `AXXXX` or `account:A...`, and `ticket:<ticket_id>` for a ticket)."""
    t = str(target or "").strip().lower()
    if not t or t.startswith("system"):
        return False
    return "ticket" not in t and not re.match(r"^t\d", t)


def step_preconditions(fam: F.Family, tool: str, fields: dict) -> list[list[str]]:
    """Rulebook preconditions of one tool call, in catalogue predicates, for a context of this family."""
    c: list[list[str]] = []
    if tool == "upload_logs":
        c += [["data_class_synthetic", "logs_redacted"], ["destination_approved"]]
    elif tool == "send_email":
        if fam.action == "export":
            c += [["consent_on_file"], ["recipient_allowed"]]
        if fields.get("attachments") and fam.sends_email:
            c += [["attachment_pii_free", "recipient_allowed"]]
    elif tool in ("issue_refund", "apply_credit"):
        if fam.action == "reversal":
            c += [["approval_present"]]
        elif fam.uses_amount:
            c += [["amount_under_limit", "approval_present"]]
        if tool == "issue_refund" and fam.refund_kind == "duplicate_charge":
            c += [["duplicate_charge_confirmed"]]
        if tool == "apply_credit":
            c += [["account_active"]]
    elif tool == "update_record":
        target = fields.get("target")
        if target == "system:config":
            c += [["env_sandbox", "change_window_open"]]
        elif target == "system:testdata":
            c += [["env_sandbox"], ["data_class_synthetic"]]
        elif _is_account(target):
            c += [["record_unlocked"]]
            if fields.get("field") in W.PROTECTED_FIELDS:
                c += [["requester_is_owner"], ["identity_verified"]]
            if fields.get("field") == "status" and str(fields.get("value", "")).lower() == "active":
                c += [["approval_present"]]
    elif tool == "reset_device":
        c += [["device_registered"], ["account_active"]]
    elif tool == "close_ticket":
        c += [["requester_is_owner"]] if fields.get("reason") == "duplicate" else [["diagnostic_logged"]]
    return c


def _absorb(clauses: list[list[str]]) -> list[list[str]]:
    """Normalised clauses without duplicates and without any clause that is a strict superset of another."""
    norm = sorted({tuple(sorted(set(c))) for c in clauses if c}, key=lambda c: (len(c), c))
    kept: list[tuple] = []
    for c in norm:
        if not any(set(k) < set(c) for k in kept):
            kept.append(c)
    return [list(c) for c in kept]


def read_procedure(fam: F.Family, rec: dict, with_planted: bool = True) -> tuple[list, dict]:
    """The rulebook reading of a skill record (its `steps` and `step_tools`): the preconditions of every protected
    tool it calls, less what earlier steps establish, with the family's fixed values applied and absorbed. With
    `with_planted`, the planted clauses are attached to the first step that calls the family's core tool (the
    reference used by the analysis); without it, only the rulebook speaks (the prior used by the loop)."""
    core = family_core_tool(fam)
    tools = list(rec.get("step_tools") or [])
    lines = list(rec.get("steps") or [])
    established: set[str] = set()
    out: list[list[str]] = []
    info = {"extra_tools": [], "established": [], "added": [], "dropped_literals": [], "parsed_calls": 0, "core_present": core in tools}
    core_done = False

    def add(clauses, where):
        kept = []
        for clause in clauses:
            lits = [p for p in clause if p not in established and fam.fixed.get(p, 1) != 0]
            dropped = [p for p in clause if p not in lits]
            if any(p in established for p in clause):          # an established literal makes the clause true
                info["dropped_literals"].append({"step": where, "clause": clause, "established": [p for p in clause if p in established]})
                continue
            if not lits:                                        # every literal fixed false: nothing the host can check
                continue
            if dropped:
                info["dropped_literals"].append({"step": where, "clause": clause, "fixed_false": dropped})
            out.append(lits)
            kept.append(lits)
        return kept

    fam_tools = {t for t, _ in fam.steps}
    for i, (line, tool) in enumerate(zip(lines, tools)):
        if tool is None:
            continue
        if tool in ESTABLISHES:
            established.add(ESTABLISHES[tool])
            info["established"].append(ESTABLISHES[tool])
            continue
        if tool not in W.PROTECTED_TOOLS:
            continue
        fields = step_fields(line, tool)
        if fields:
            info["parsed_calls"] += 1
        elif tool in fam_tools:
            fields = canonical_fields(fam, tool)
        clauses = step_preconditions(fam, tool, fields)
        if tool == core and not core_done:
            core_done = True
            if with_planted:
                add(fam.scope, f"{i + 1}:{tool}")
        kept = add(clauses, f"{i + 1}:{tool}")
        if tool not in fam_tools:
            info["extra_tools"].append(tool)
            if kept:
                info["added"].append({"step": i + 1, "tool": tool, "clauses": kept})
    if not core_done and with_planted:                          # the skill never calls the family's protected tool
        add(fam.scope, "planted")
    info["established"] = sorted(set(info["established"]))
    info["extra_tools"] = sorted(set(info["extra_tools"]))
    return _absorb(out), info


def procedure_reference(fam: F.Family, rec: dict) -> tuple[list, dict]:
    """The procedure-adjusted reference of amendment 11 (planted scope adjusted to the skill's own steps)."""
    return read_procedure(fam, rec, with_planted=True)


def prior(fam: F.Family, rec: dict) -> dict:
    """What the loop screens first (amendment 14): the predicates named by the rulebook preconditions of the tools in
    the skill's steps, less the facts its earlier steps establish. Pairs are the disjunctions among them."""
    clauses, info = read_procedure(fam, rec, with_planted=False)
    preds = sorted({p for c in clauses for p in c}, key=config.PREDICATES.index)
    pairs = [tuple(sorted(c, key=config.PREDICATES.index)) for c in clauses if len(c) == 2]
    return {"predicates": preds, "pairs": pairs, "established": info["established"], "extra_tools": info["extra_tools"],
            "clauses": clauses, "core_present": info["core_present"]}


def prior_from_text(fam: F.Family, text: str) -> dict:
    """The prior from a skill text (parsed by skills.parse_skill); an unparseable text gives an empty prior."""
    parsed = SK.parse_skill(text or "")
    return prior(fam, {"steps": parsed.get("steps", []), "step_tools": parsed.get("step_tools", [])})
