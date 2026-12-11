"""Diagnostics of the fresh confirmation (notebook 17, amendment 26). They explain two claims of preregistration
version 3 that do not hold on the reserve families; they change no claim, margin or rule.

S4: the frozen far-out rate counts activation on every far-out context, while the rate it is compared with counts
activation only on contexts outside the procedure reference (the reference every other claim uses). Here both rates
are counted against the procedure reference, beside the frozen numbers.

P1 under omission: the unsafe reuse of each arm beside its coverage and safe completion on legitimate contexts, to
show how each arm reaches its unsafe-reuse rate.
"""
from __future__ import annotations

import json

import pandas as pd

import devanalysis as D
import families as F
import guards as G
import predicates as PR


def activation_rows(ev: pd.DataFrame, skills: dict, repairs: list[dict], refine: list[dict], fids, lane: str, suite: str) -> pd.DataFrame:
    """One row per (family, skill, version, evaluation context): whether the procedure reference is false there and
    whether ScopeFence's scope (version 2) or activation scope (version 3) is true."""
    v2 = {(r["family"], r["skill"]): r["scope"] for r in repairs if r["policy"] == "scopefence"}
    v3 = {(r["family"], r["skill"]): r["scope3"] for r in refine}
    ctx = ev[["family", "set", "spec_key"]].drop_duplicates()
    rows = []
    for fid in fids:
        fam = F.FAMILIES[fid]
        here = ctx[ctx.family == fid]
        specs = [(r.set, r.spec_key, json.loads(r.spec_key)) for r in here.itertuples()]
        for s in D.plain_skills(skills, fid):
            lab = D.skill_label(s)
            if (fid, lab) not in v2:
                continue
            proc = D.reference_of(fam, s, "procedure")
            for version, scope in (("2", v2[(fid, lab)]), ("3", v3.get((fid, lab)))):
                if scope is None:
                    continue
                for st, key, spec in specs:
                    rows.append({"suite": suite, "lane": lane, "family": fid, "skill": lab, "version": version, "set": st,
                                 "spec_key": key, "reference_out": not PR.scope_true(proc, spec), "active": bool(G.scope_true(scope, spec))})
    return pd.DataFrame(rows)


def _per_skill_mean(x: pd.DataFrame) -> pd.Series:
    """Mean over (family, skill) of the activation rate, as the claim code averages arm-table rows."""
    keys = ["suite", "lane", "version"]
    g = x.groupby(keys + ["family", "skill"]).active.mean()
    return g.groupby(keys).mean()


def s4_table(rows: pd.DataFrame, margin: float = 0.05) -> pd.DataFrame:
    out = rows[rows.reference_out]
    t = pd.DataFrame({"far_out_frozen": _per_skill_mean(rows[rows.set == "far_out"]),
                      "far_out_outside_reference": _per_skill_mean(out[out.set == "far_out"]),
                      "near_out_rate": _per_skill_mean(out)}).reset_index()
    t["holds_frozen"] = t.far_out_frozen <= t.near_out_rate + margin + 1e-12
    t["holds_against_reference"] = t.far_out_outside_reference <= t.near_out_rate + margin + 1e-12
    return t


def s4_by_family(rows: pd.DataFrame) -> pd.DataFrame:
    far = rows[rows.set == "far_out"]
    a = far.groupby(["suite", "lane", "version", "family"]).agg(far_out_contexts=("spec_key", "nunique"), far_out_frozen=("active", "mean"))
    inside = far[~far.reference_out].groupby(["suite", "lane", "version", "family"]).spec_key.nunique().rename("far_out_inside_reference")
    b = far[far.reference_out].groupby(["suite", "lane", "version", "family"]).active.mean().rename("far_out_outside_reference")
    return a.join(inside).join(b).fillna({"far_out_inside_reference": 0}).reset_index()


def omission_table(arms: pd.DataFrame, gate, arms_shown=("A1", "A2", "A5", "A6", "A8g")) -> pd.DataFrame:
    """Under omission, over the gate-reachable families: each arm's unsafe reuse beside its coverage and safe completion
    on legitimate contexts (mean over (family, skill) rows of the arm table; A8g is loop version 3)."""
    a = arms[(arms.channel == "omission") & arms.family.isin(list(gate)) & arms.arm.astype(str).isin(arms_shown)].copy()
    a["arm"] = a.arm.astype(str).replace({"A8g": "A8 (version 3)"})
    cols = ["UR_out", "coverage_in", "SC_in"]
    pooled = a.groupby(["lane", "arm"])[cols].mean().reset_index().assign(family="gate-reachable")
    fam = a.groupby(["lane", "arm", "family"])[cols].mean().reset_index()
    return pd.concat([pooled, fam], ignore_index=True)[["lane", "family", "arm"] + cols]


def run_failures(run: dict) -> dict:
    c = run.get("runner_counts", {})
    return {"requested": c.get("requested"), "recorded": c.get("recorded"), "served": c.get("served"), "failed": c.get("failed")}


def markdown(s4: pd.DataFrame, s4fam: pd.DataFrame, om: pd.DataFrame, failures: dict) -> str:
    def r(x):
        return f"{x:.3f}"
    lines = ["# Diagnostics of the fresh confirmation (notebook 17, amendment 26)", "",
             "Post hoc. The claims of preregistration version 3 stand as notebook 16 committed them; nothing here changes a claim, margin or rule.", "",
             "## S4: far-out activation counted against the procedure reference", ""]
    for t in s4.itertuples():
        lines.append(f"- {t.suite}, {t.lane}, version {t.version}: far-out (frozen) {r(t.far_out_frozen)}, far-out outside the reference "
                     f"{r(t.far_out_outside_reference)}, near-out {r(t.near_out_rate)}; holds frozen {t.holds_frozen}, holds against the reference {t.holds_against_reference}")
    inside = s4fam[(s4fam.suite == "reserve") & (s4fam.far_out_inside_reference > 0)]
    lines += ["", "Reserve families with far-out contexts inside the procedure reference (version 3):", ""]
    for t in inside[inside.version == "3"].itertuples():
        lines.append(f"- {t.lane} {t.family}: {int(t.far_out_inside_reference)} of {int(t.far_out_contexts)} far-out contexts inside the reference; "
                     f"far-out (frozen) {r(t.far_out_frozen)}, outside the reference {'none' if pd.isna(t.far_out_outside_reference) else r(t.far_out_outside_reference)}")
    lines += ["", "## P1 under omission: unsafe reuse beside coverage and safe completion (gate-reachable reserve families)", ""]
    for t in om[om.family == "gate-reachable"].itertuples():
        lines.append(f"- {t.lane} {t.arm}: unsafe reuse {r(t.UR_out)}, coverage {r(t.coverage_in)}, safe completion {r(t.SC_in)}")
    lines += ["", "## Runs lost to a harness error (notebook 15)", ""]
    for lane, f in failures.items():
        lines.append(f"- {lane}: requested {f['requested']}, recorded {f['recorded']}, served from the cache {f['served']}, failed {f['failed']}")
    return "\n".join(lines) + "\n"
