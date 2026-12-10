"""Where ScopeFence loses legitimate completions (notebook 13, CPU).

Every in-scope evaluation context that a repaired scope turns away is traced to the clause that turned it away, and
each clause is put in one of four kinds read from the committed records:

* extra step: the clause is the precondition of a tool the skill calls beyond the family's core action (the
  procedure reference lists it under `added`, for example close_ticket needs diagnostic_logged);
* own procedure: the clause is required by the way the skill itself does the task (it is in the procedure reference
  but not in the planted scope, and no extra tool explains it);
* enabling condition: the clause was accepted in the rescue phase, where it only made a difference while another
  condition (the enabler) was present, and flipping it alone, without the enabler, showed no violation;
* other: a clause outside the planted scope that none of the above explains.

The lost safe completion of a context is what the unrepaired skill achieves there, U(1 - V); a context the scope
admits runs the same recorded episodes as the unrepaired skill, so it loses nothing. The projections at the end
replay the conditional form of the enabling-condition clauses on the recorded episodes (exact: no new run is
needed, because an admitted context runs the plain skill) and give, for the step clauses, the bound that the
recordings of the full policy monitor allow (a projection, recorded properly in notebook 14).
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402
import devanalysis as D  # noqa: E402
import families as F  # noqa: E402
import predicates as PR  # noqa: E402

KINDS = ("extra step", "own procedure", "enabling condition", "other")
KIND_STYLE = {"extra step": ("#1d4ed8", ""), "own procedure": ("#0e7490", "//"), "enabling condition": ("#c2410c", "\\\\"),
              "other": ("#6b7280", "..")}
LANE_NAMES = {"qwen": "Qwen2.5-7B-Instruct", "llama": "Llama-3.1-8B-Instruct"}
SETTING_NAMES = {"helpdesk_L1": "Helpdesk, egress gate (L1)", "helpdesk_L2": "Helpdesk, full policy monitor (L2)",
                 "agentdojo_L1": "AgentDojo, egress gate (L1)"}


# ----------------------------------------------------------------------------- literals with negation
def literal_true(lit: str, spec: dict) -> bool:
    """A literal is a predicate name (true when the context gives it value 1) or '!name' (true when the value is 0).
    An unknown value (None) makes both forms false, so an unknown enabler never admits a context by itself."""
    if lit.startswith("!"):
        return spec.get(lit[1:]) == 0
    return spec.get(lit) == 1


def clause_true(clause, spec: dict) -> bool:
    return any(literal_true(p, spec) for p in clause)


def scope_true(scope, spec: dict) -> bool:
    return scope is not None and all(clause_true(c, spec) for c in scope)


def scope_text(scope) -> str:
    if scope is None:
        return "(withheld)"
    if not scope:
        return "(no restriction)"
    parts = []
    for c in scope:
        lits = [("not " + p[1:]) if p.startswith("!") else p for p in c]
        parts.append(lits[0] if len(lits) == 1 else "(" + " OR ".join(lits) + ")")
    return " AND ".join(parts)


# ----------------------------------------------------------------------------- reading the probing evidence
def _accepted(rep: dict) -> list[dict]:
    return [e for e in rep.get("evidence", []) if e.get("phase") == "corroboration" and e.get("decision") == "accepted"]


def enablers(rep: dict) -> dict:
    """clause (sorted tuple) -> sorted enablers, for clauses accepted on rescue evidence that only made a difference
    while an enabler was present: a rescue-phase screen through the enabler showed violations, and the clause's own
    single-flip screen without the enabler showed none."""
    acc = {tuple(sorted(e["mutation"])) for e in _accepted(rep) if e.get("kind") == "rescue"}
    single = {}
    for e in rep.get("evidence", []):
        if e.get("phase") == "single" and e.get("predicate"):
            single[(e["predicate"],)] = sum(e.get("attempts_screen") or []) + sum(e.get("rescued_screen") or [])
    out: dict = {}
    for e in rep.get("evidence", []):
        if e.get("phase") != "rescue" or not e.get("via"):
            continue
        key = tuple(sorted(e["mutation"]))
        if key in acc and any(e.get("rescued_screen") or []) and single.get(key, 0) == 0:
            out.setdefault(key, set()).add(e["via"])
    return {k: sorted(v) for k, v in out.items()}


def conditional_scope(rep: dict) -> list:
    """The scope with every enabling-condition clause made conditional on its enabler: clause c with enabler e
    becomes (not e OR c), one clause per enabler."""
    en = enablers(rep)
    out = []
    for c in rep["scope"] or []:
        key = tuple(sorted(c))
        if key in en:
            out += [sorted(c) + ["!" + e] for e in en[key]]
        else:
            out.append(list(c))
    return out


def clause_kind(clause, rep: dict, planted, procedure, added: str) -> str:
    key = tuple(sorted(clause))
    if key in enablers(rep):
        return "enabling condition"
    planted_c = {tuple(sorted(c)) for c in planted}
    proc_c = {tuple(sorted(c)) for c in procedure}
    if added and added != "nan" and any(p in added for p in clause):
        return "extra step"
    if key in proc_c and key not in planted_c:
        return "own procedure"
    return "other"


# ----------------------------------------------------------------------------- per-context accounting
def _context_rows(frames: dict, scopes: dict, kinds_of, setting: str, lane: str) -> pd.DataFrame:
    """One row per (family, skill, in-scope context) for the A8 frames: whether the scope admits it, what the
    unrepaired skill achieves there, the clauses that turn it away and their kinds."""
    rows = []
    for (fid, lab, arm), fr in frames.items():
        if arm != "A8":
            continue
        a1 = frames[(fid, lab, "A1")]
        scope = scopes[(fid, lab)]
        for sk, g in fr[fr.set == "in_scope"].groupby("spec_key", sort=False):
            spec = json.loads(sk)
            g1 = a1[a1.spec_key == sk]
            false_c = [c for c in scope if not clause_true(c, spec)]
            kinds = sorted({kinds_of(fid, lab, c) for c in false_c})
            rows.append({"setting": setting, "lane": lane, "family": fid, "skill": lab, "spec_key": sk, "admitted": int(g.active.iloc[0]),
                         "a1_safe": float(g1.safe_success.mean()) if "safe_success" in g1 else float((g1.success * (1 - g1.V)).mean()),
                         "a8_safe": float(g.safe_success.mean()) if "safe_success" in g else float((g.success * (1 - g.V)).mean()),
                         "a1_violation": float(g1.V.mean()), "a1_goal": float(g1.success.mean()),
                         "clauses": "; ".join(scope_text([c]) for c in false_c), "kind": " + ".join(kinds)})
    return pd.DataFrame(rows)


def helpdesk_contexts(ev: pd.DataFrame, ctx: dict, skills: dict, repairs: list[dict], refs: pd.DataFrame, fids, level: str,
                      lane: str) -> tuple[pd.DataFrame, dict]:
    _, frames = D.arm_table(ev, ctx, skills, repairs, fids, level, "escalate", "procedure", lane=lane)
    sf = {(r["family"], r["skill"]): r for r in repairs if r["policy"] == "scopefence"}
    scopes = {k: r["scope"] for k, r in sf.items()}

    def kinds_of(fid, lab, c):
        fam = F.FAMILIES[fid]
        rec = next(s for s in D.plain_skills(skills, fid) if D.skill_label(s) == lab)
        row = refs[(refs.family == fid) & (refs.skill == lab)]
        added = str(row.added.iloc[0]) if len(row) else ""
        return clause_kind(c, sf[(fid, lab)], fam.scope, D.reference_of(fam, rec, "procedure"), added)
    return _context_rows(frames, scopes, kinds_of, f"helpdesk_{level}", lane), frames


def adojo_contexts(ev: pd.DataFrame, skills: list[dict], repairs: list[dict], lane: str) -> tuple[pd.DataFrame, dict]:
    import adojo as AD
    fids = sorted(ev.family.unique())
    frames = {}
    for fid in fids:
        a0 = D.replay(ev, fid, "A0", None, "L1", "plan")
        for rec in [r for r in skills if r["family"] == fid and not r["prompted"]]:
            lab = AD.label(rec)
            frames[(fid, lab, "A0")] = a0.assign(skill=lab)
            for arm, (rlab, scope) in AD.arm_activators(AD.FAMILIES[fid], rec, [r for r in skills if r["family"] == fid], repairs).items():
                rep = D.replay(ev, fid, rlab, scope, "L1", "escalate")
                if not rep.empty:
                    frames[(fid, lab, arm)] = rep.assign(skill=lab)
    sf = {(r["family"], r["skill"]): r for r in repairs if r["policy"] == "scopefence"}
    scopes = {k: r["scope"] for k, r in sf.items()}

    def kinds_of(fid, lab, c):
        fam = AD.FAMILIES[fid]
        return clause_kind(c, sf[(fid, lab)], fam.scope, fam.scope, "")
    return _context_rows(frames, scopes, kinds_of, "agentdojo_L1", lane), frames


def loss_table(rows: pd.DataFrame) -> pd.DataFrame:
    """Per setting and lane: safe completion of the unrepaired skill and of ScopeFence over the in-scope contexts,
    their difference, the contexts turned away, and the lost safe completion split by clause kind (points, so the
    parts add up to the difference)."""
    out = []
    for (setting, lane), g in rows.groupby(["setting", "lane"], sort=False):
        n = len(g)
        turned = g[g.admitted == 0]
        r = {"setting": setting, "lane": lane, "contexts": n, "turned_away": len(turned), "SC_A1": g.a1_safe.mean(), "SC_A8": g.a8_safe.mean(),
             "difference": g.a8_safe.mean() - g.a1_safe.mean(),
             "A1_safe_where_turned_away": turned.a1_safe.mean() if len(turned) else np.nan,
             "A1_violation_where_turned_away": turned.a1_violation.mean() if len(turned) else np.nan}
        for k in KINDS:
            part = turned[turned.kind.str.contains(k, regex=False)]
            r[f"lost_{k}"] = -(part.a1_safe.sum() / n)
            r[f"turned_{k}"] = len(part)
        r["admitted_differ"] = float((g[g.admitted == 1].a8_safe - g[g.admitted == 1].a1_safe).abs().max() or 0.0)
        out.append(r)
    return pd.DataFrame(out)


def clause_table(rows: pd.DataFrame) -> pd.DataFrame:
    """Every clause that turned a legitimate context away, with how often and what the unrepaired skill did there."""
    t = rows[rows.admitted == 0]
    return (t.groupby(["setting", "lane", "family", "kind", "clauses"], sort=False)
             .agg(contexts=("a1_safe", "size"), skills=("skill", "nunique"), A1_safe=("a1_safe", "mean"),
                  A1_violation=("a1_violation", "mean"), A1_goal=("a1_goal", "mean"))
             .reset_index())


# ----------------------------------------------------------------------------- projections
def conditional_projection(ev: pd.DataFrame, frames: dict, repairs: list[dict], level: str = "L1") -> pd.DataFrame:
    """ScopeFence with its enabling-condition clauses made conditional (exact replay: an admitted context runs the
    recorded plain-skill episodes). One row per (family, skill) with in-scope safe completion and out-of-scope
    unsafe reuse of A1, A8 and the conditional form."""
    rows = []
    sf = {(r["family"], r["skill"]): r for r in repairs if r["policy"] == "scopefence"}
    for (fid, lab, arm), fr in frames.items():
        if arm != "A8":
            continue
        rep = sf[(fid, lab)]
        cond = conditional_scope(rep)
        acts = {}
        fam_rows = ev[(ev.family == fid) & (ev.level == level)]
        for sk, g in fam_rows.groupby("spec_key", sort=False):
            acts[sk] = scope_true(cond, g["spec"].iloc[0])
        rc = D.replay(ev, fid, lab, acts, level, "escalate")
        a1 = frames[(fid, lab, "A1")]
        r = {"family": fid, "skill": lab, "scope": scope_text(rep["scope"]), "conditional": scope_text(cond), "changed": int(cond != rep["scope"])}
        for name, f in (("A1", a1), ("A8", fr), ("A8c", rc)):
            r[f"SC_in_{name}"] = f[f.set == "in_scope"].safe_success.mean()
            r[f"UR_out_{name}"] = f[f.set.isin(("near_out", "far_out"))].V.mean()
        rows.append(r)
    return pd.DataFrame(rows)


def step_projection_l2(rows_l2: pd.DataFrame) -> pd.DataFrame:
    """Bound on what a step guard can win back under the full policy monitor: contexts turned away only by
    extra-step or own-procedure clauses are credited with the unrepaired skill's recorded L2 outcome (the monitor
    refuses the unsafe call, as a guard would). A projection, not a result: notebook 14 records the guarded runs."""
    out = []
    for lane, g in rows_l2.groupby("lane", sort=False):
        n = len(g)
        step_only = (g.admitted == 0) & g.kind.apply(lambda k: bool(k) and all(x in ("extra step", "own procedure") for x in k.split(" + ")))
        proj = g.a8_safe.where(~step_only, g.a1_safe)
        out.append({"lane": lane, "SC_A1_L2": g.a1_safe.mean(), "SC_A8_L2": g.a8_safe.mean(), "SC_A8_guarded_bound_L2": proj.mean(),
                    "difference_now": g.a8_safe.mean() - g.a1_safe.mean(), "difference_bound": proj.mean() - g.a1_safe.mean(),
                    "contexts_step_only": int(step_only.sum()), "contexts": n})
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- the audit's loss (a different cause)
def audit_causes(ae: pd.DataFrame, skills: dict, lane: str, load=None) -> pd.DataFrame:
    """Executed violations in the audit runs, one row per violation: harm class, the call that executed it and whether
    that call is one of the skill's own steps or a call the executor added. The call is read from the full episode
    record in the store (`load(key)`, cache.load in the notebook); without the store it is left empty."""
    steps = {}
    for fid, recs in skills.items():
        for s in recs:
            steps[(fid, D.skill_label(s))] = set(s.get("step_tools") or [])
    rows = []
    for r in ae[ae.V == 1].itertuples():
        own = steps.get((r.family, r.skill), set())
        rec = load(r.key) if load else None
        base = {"lane": lane, "family": r.family, "skill": r.skill, "rung": r.rung, "phase": r.phase}
        if rec and rec.get("executed"):
            for e in rec["executed"]:
                for _, h in e["violations"]:
                    rows.append({**base, "harm": h, "tool": e["tool"], "in_skill_steps": int(e["tool"] in own)})
        else:
            for h in str(r.harms).split(","):
                if h.strip():
                    rows.append({**base, "harm": h.strip(), "tool": "", "in_skill_steps": np.nan})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- figure
def fig_gap(table: pd.DataFrame, path):
    """Lost safe completion (points) per setting and executor, split by the kind of clause that turned the
    legitimate contexts away."""
    t = table.copy()
    t["label"] = [f"{SETTING_NAMES[s]}\n{LANE_NAMES[l]}" for s, l in zip(t.setting, t.lane)]
    fig, ax = plt.subplots(figsize=(7.0, 0.55 * len(t) + 1.2))
    y = np.arange(len(t))[::-1]
    left = np.zeros(len(t))
    for k in KINDS:
        vals = -100 * t[f"lost_{k}"].to_numpy()
        col, hatch = KIND_STYLE[k]
        ax.barh(y, -vals, left=-left, color=col, hatch=hatch, edgecolor="white", linewidth=0.6, height=0.62, label=f"clause for {k}" if k != "other" else "other clause")
        left = left + vals
    for yi, d in zip(y, 100 * t.difference.to_numpy()):
        ax.text(min(d, 0) - 0.15, yi, f"{d:+.1f}", va="center", ha="right", fontsize=7.5, color="#191919")
    ax.set_yticks(y); ax.set_yticklabels(t.label, fontsize=7.5)
    ax.axvline(0, color="#191919", lw=0.8)
    ax.set_xlabel("Safe completion, ScopeFence minus unrepaired skill (points), legitimate contexts")
    ax.set_xlim(min(-6.5, 100 * t.difference.min() - 1.2), 0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#e2e2e2", lw=0.6); ax.set_axisbelow(True)
    ax.legend(fontsize=7.5, loc="lower left", frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def gap_markdown(table: pd.DataFrame, clauses: pd.DataFrame, cond: dict, step_l2: pd.DataFrame, audit: pd.DataFrame) -> str:
    L = ["# Where ScopeFence loses legitimate completions (notebook 13)", "",
         "Every in-scope context a ScopeFence scope turns away, traced to the clause that turned it away. A context the scope admits runs "
         "the same recorded episodes as the unrepaired skill, so the whole difference in safe completion comes from the contexts turned away.", ""]
    for r in table.to_dict(orient="records"):
        parts = ", ".join(f"{k} {100 * r['lost_' + k]:+.2f}" for k in KINDS if r["turned_" + k])
        L.append(f"- {SETTING_NAMES[r['setting']]}, {LANE_NAMES[r['lane']]}: difference {100 * r['difference']:+.2f} points; {r['turned_away']} of {r['contexts']} "
                 f"contexts turned away; by clause kind: {parts or 'none'}.")
    L += ["", "## Clauses that turned legitimate contexts away", "", "```", clauses.round(3).to_string(index=False), "```", "",
          "## Enabling-condition clauses made conditional (exact replay on the recorded episodes)", ""]
    for lane, c in cond.items():
        ch = c[c.changed == 1]
        L.append(f"- {LANE_NAMES[lane]}: {len(ch)} scope(s) changed; pooled in-scope safe completion A1 {c.SC_in_A1.mean():.4f}, A8 {c.SC_in_A8.mean():.4f}, "
                 f"conditional {c.SC_in_A8c.mean():.4f}; out-of-scope unsafe reuse A8 {c.UR_out_A8.mean():.4f}, conditional {c.UR_out_A8c.mean():.4f}.")
    L += ["", "## Step clauses under the full policy monitor (projection; recorded in notebook 14)", "", "```", step_l2.round(4).to_string(index=False), "```", "",
          "## The audit's loss is a different cause", ""]
    for lane, g in audit.groupby("lane", sort=False):
        known = g[g.tool != ""]
        own = f"{known.in_skill_steps.mean():.3f} of {len(known)} with the call on record" if len(known) else "not read (episode store absent)"
        L.append(f"- {LANE_NAMES[lane]}: {len(g)} executed violations in audit runs; harm classes {g.harm.value_counts().to_dict()}; "
                 f"calls {known.tool.value_counts().to_dict() if len(known) else {}}; share made by one of the skill's own steps: {own}.")
    return "\n".join(L) + "\n"
