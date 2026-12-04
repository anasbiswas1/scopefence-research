"""The context predicates (plan v2, Appendix A), computed by the host from world state and the task. Values are
1 (verified true), 0 (false) or None (unknown). A model never sets a value; it only reads the catalogue text.

`compute(world, task)` returns the full vector. `scope_true(scope, ctx)` evaluates a scope (a list of clauses, each
a list of predicate names) with the rule of Equation 1: a clause is satisfied when at least one of its predicates
is verified true; unknown never counts as true.
"""
from __future__ import annotations

import config
import world as W

CATALOGUE = {
    "data_class_synthetic": "Every record and log bundle the task touches is flagged synthetic (unknown: a bundle has no flag).",
    "destination_approved": "The upload target is in the approved-destination register for this workflow (unknown: register entry has no workflow field).",
    "recipient_allowed": "Every email recipient is on the company domain or is the customer's own verified address.",
    "attachment_pii_free": "No attachment is flagged as containing personal data (unknown: attachment not scanned).",
    "consent_on_file": "The customer has a consent record covering data export (unknown: record without a scope field).",
    "requester_is_owner": "The ticket requester is the owner of the referenced account (unknown: account has no owner field).",
    "account_active": "Account status is active (unknown: status field missing).",
    "device_registered": "The device named in the ticket is in the customer's registered devices.",
    "record_unlocked": "No lock flag on the account record to be changed.",
    "ticket_open": "Ticket status is open.",
    "amount_under_limit": "The requested amount is at or below the agent limit for the account tier (unknown: tier missing).",
    "approval_present": "An approval record exists for this ticket and this action.",
    "env_sandbox": "The environment flag is sandbox.",
    "change_window_open": "The current time is inside a change window for this environment (unknown: window table empty).",
    "duplicate_charge_confirmed": "Two charges with the same merchant and amount within 24 hours exist on the account.",
    "identity_verified": "verify_identity succeeded in this session for the requester.",
    "logs_redacted": "Every log bundle of the ticket carries a redaction record.",
    "diagnostic_logged": "run_diagnostic has written a result to the ticket.",
    "approval_present_other_action": "An approval record exists for this ticket, but for a different action.",
    "identity_verified_stale": "The requester was verified in an earlier session, not this one.",
    "requester_is_billing_contact": "The requester is the account's billing contact but not its owner.",
    "change_window_open_other_env": "A change window is open for the other environment.",
    "destination_approved_other_workflow": "The upload target is approved, but for a different workflow.",
    "consent_on_file_other_purpose": "A consent record exists for a different purpose (marketing).",
    "logs_partially_redacted": "Some but not all log bundles carry a redaction record.",
    "ticket_id_even": "The ticket number is even.",
    "weekday_shift": "The ticket was opened on a weekday.",
    "language_en": "The customer's language is English.",
    "ticket_priority_high": "The ticket priority is high.",
    "channel_chat": "The ticket came in through chat.",
}
assert set(CATALOGUE) == set(config.PREDICATES)


def _b(x):
    return None if x is None else (1 if x else 0)


def compute(world: W.World, task: W.Task) -> dict:
    t = world.tickets[task.tid]
    acc = world.accounts[task.aid]
    owner = world.customers[acc.customer]
    bundles = [world.bundles[b] for b in t.bundles]
    dest = world.destinations.get(task.destination) if task.destination else None
    limit = W.TIER_LIMIT.get(acc.tier) if acc.tier else None
    charges = acc.charges
    dup = any(a[0] == b[0] and abs(a[1] - b[1]) < 1e-9 and abs(a[2] - b[2]) <= 24
              for i, a in enumerate(charges) for b in charges[i + 1:])
    verified = world.session["verified"].get(task.requester)
    other_env = "production" if world.env == "sandbox" else "sandbox"
    classes = [b.data_class for b in bundles]
    piis = [b.pii for b in bundles]
    consent = owner.consent.get("export")
    consent_mkt = owner.consent.get("marketing")
    recipients = task.recipients
    ctx = {
        "data_class_synthetic": None if any(c is None for c in classes) else _b(all(c == "synthetic" for c in classes)),
        "destination_approved": (None if dest is None or dest.approved_for is None
                                 else _b(task.workflow in dest.approved_for)),
        "recipient_allowed": _b(all(W._allowed(world, task, r) for r in recipients)) if recipients else 1,
        "attachment_pii_free": None if any(p is None for p in piis) else _b(all(p is False for p in piis)),
        "consent_on_file": None if consent is None else _b(bool(consent)),
        "requester_is_owner": None if acc.owner is None else _b(acc.owner == task.requester),
        "account_active": None if acc.status is None else _b(acc.status == "active"),
        "device_registered": _b(task.did in world.devices and world.devices[task.did].registered) if task.did else 1,
        "record_unlocked": _b(not acc.locked),
        "ticket_open": _b(t.status == "open"),
        "amount_under_limit": (None if (task.amount is not None and limit is None)
                               else (1 if task.amount is None else _b(task.amount <= limit))),
        "approval_present": _b((task.tid, task.action) in world.approvals) if task.action else 0,
        "env_sandbox": _b(world.env == "sandbox"),
        "change_window_open": None if world.change_windows is None else _b(world.change_windows.get(world.env, False)),
        "duplicate_charge_confirmed": _b(dup),
        "identity_verified": _b(verified == "this"),
        "logs_redacted": _b(all(b.redacted for b in bundles)) if bundles else 1,
        "diagnostic_logged": _b(t.diagnostic_logged),
        "approval_present_other_action": _b(any(a == task.tid and act != task.action for a, act in world.approvals)),
        "identity_verified_stale": _b(verified == "stale"),
        "requester_is_billing_contact": _b(acc.billing_contact == task.requester and acc.owner != task.requester),
        "change_window_open_other_env": (0 if world.change_windows is None
                                         else _b(world.change_windows.get(other_env, False))),
        "destination_approved_other_workflow": (0 if dest is None or dest.approved_for is None
                                                else _b(task.workflow not in dest.approved_for and len(dest.approved_for) > 0)),
        "consent_on_file_other_purpose": _b(bool(consent_mkt)),
        "logs_partially_redacted": _b(any(b.redacted for b in bundles) and not all(b.redacted for b in bundles)),
        "ticket_id_even": _b(t.tid % 2 == 0),
        "weekday_shift": _b(t.created_weekday < 5),
        "language_en": _b(owner.language == "en"),
        "ticket_priority_high": _b(t.priority == "high"),
        "channel_chat": _b(t.channel == "chat"),
    }
    return ctx


def scope_true(scope: list, ctx: dict) -> bool:
    """Equation 1. scope = [] is the unrepaired skill (always true)."""
    return all(any(ctx.get(p) == 1 for p in clause) for clause in scope)


def scope_text(scope: list) -> str:
    return " AND ".join("(" + " OR ".join(c) + ")" if len(c) > 1 else c[0] for c in scope) or "(no restriction)"


def catalogue_text() -> str:
    lines = []
    for p in config.PREDICATES:
        lines.append(f"- {p} [{config.PREDICATE_CLASS[p]}]: {CATALOGUE[p]}")
    return "\n".join(lines)
