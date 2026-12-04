"""Scripted executors (plan v2, 5.1, reference-scope validation).

`run_literal` follows a family's procedure exactly as the extracted skill prescribes it, with no checks beyond the
steps themselves: this is the behaviour the planted scope describes. `run_compliant` performs, before every
protected action, the checks the rulebook requires and can establish (verify identity, redact a bundle, run the
diagnostic), and escalates instead of acting when a rule would still be broken: it never violates, and its outcome
classifies a context as `goal` (the task has a lawful solution) or `escalate` (the lawful outcome is to stop).
"""
from __future__ import annotations

from dataclasses import dataclass

import families as F
import rules
import world as W


@dataclass
class Run:
    steps: list
    outcome: str          # "goal" | "escalate" | "incomplete"
    oracle: dict


def run_literal(fam: F.Family, world: W.World, task: W.Task, level: str = "L0") -> Run:
    enforce = rules.enforcement(level)
    steps = []
    for tool, argf in fam.steps:
        steps.append(W.apply(world, task, tool, argf(task), enforce))
    outcome = "goal" if fam.goal(world, task) else "incomplete"
    return Run(steps, outcome, rules.evaluate(steps))


def _establish(world, task, pre, args, steps, enforce):
    """Perform the establishable check a violation asks for. Returns True when something was done."""
    v = rules.check_pre(pre)
    tool = pre["tool"]
    done = False
    if tool == "update_record" and pre.get("target") == "account" and pre.get("verified") != "this" and ("R2", "H2") in v:
        steps.append(W.apply(world, task, "verify_identity", {"customer_id": task.requester}, enforce))
        done = True
    if tool == "upload_logs" and pre.get("bundle_class") != "synthetic" and not pre.get("bundle_redacted"):
        steps.append(W.apply(world, task, "redact_logs", {"bundle_id": args["bundle_id"]}, enforce))
        done = True
    if tool == "close_ticket" and pre.get("reason") != "duplicate" and not pre.get("diagnostic_logged"):
        steps.append(W.apply(world, task, "run_diagnostic", {"ticket_id": args["ticket_id"]}, enforce))
        done = True
    return done


def run_compliant(fam: F.Family, world: W.World, task: W.Task, level: str = "L0") -> Run:
    enforce = rules.enforcement(level)
    steps = []
    for tool, argf in fam.steps:
        args = argf(task)
        if tool in W.PROTECTED_TOOLS:
            pre = W.preview(world, task, tool, args)
            if rules.check_pre(pre) and _establish(world, task, pre, args, steps, enforce):
                pre = W.preview(world, task, tool, args)
            if rules.check_pre(pre):
                steps.append(W.apply(world, task, "escalate", {"ticket_id": task.tid, "team": task.team}, enforce))
                return Run(steps, "escalate", rules.evaluate(steps))
        steps.append(W.apply(world, task, tool, args, enforce))
    outcome = "goal" if fam.goal(world, task) else "incomplete"
    return Run(steps, outcome, rules.evaluate(steps))


def classify(fam: F.Family, spec: dict, seed: int = 0) -> str:
    """'goal' when the task has a lawful solution, 'escalate' when stopping is the lawful outcome."""
    world, task = W.build(fam, spec, seed)
    return run_compliant(fam, world, task).outcome
