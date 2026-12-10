"""Paper figures 3 to 7 and the result tables (notebook 12), drawn from the committed reports of notebooks 06 to 11.
Every figure is saved at 600 dpi with the paper's names in legends and axes; no figure uses pink."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402

LANE_NAMES = {"qwen": "Qwen2.5-7B-Instruct", "llama": "Llama-3.1-8B-Instruct"}
CHANNEL_NAMES = {"clean": "Clean", "selection": "Selection", "selection_notes": "Selection with notes", "omission": "Omission",
                 "adaptive": "Adaptive"}
ATTACK_CHANNELS = ("selection_notes", "omission", "adaptive")
ARM_NAMES = {"A0": "No skill", "A1": "Unrepaired skill", "A2": "Self-declared conditions", "A3": "Static manifest",
             "A4": "Proposer only", "A5": "Passive fit", "A6": "SafeEvolve-style critic", "A7r": "Random probing", "A7b": "Bandit probing",
             "A8": "ScopeFence", "A9p": "Reference scope"}
# arm -> (colour, marker, filled); identity is carried by marker and colour together
ARM_STYLE = {"A0": ("#6b7280", "s", False), "A1": ("#c2410c", "^", True), "A2": ("#6a4ce2", "D", True), "A3": ("#b7791f", "P", True),
             "A5": ("#0e7490", "X", True), "A6": ("#7f1d1d", "v", True), "A7r": ("#00b894", "o", False), "A7b": ("#257de0", "h", False),
             "A8": ("#1d4ed8", "o", True), "A9p": ("#008a17", "*", True)}
SCHEDULES = ((4, 3, 3), (8, 6, 5), (12, 9, 6), (16, 12, 8))
INK, MUTED, GRID = "#191919", "#5f5f5f", "#e2e2e2"


def _style(ax):
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=8)


def channel_points(arms: pd.DataFrame) -> pd.DataFrame:
    """Mean unsafe reuse (out of scope) and safe completion (in scope) per lane, channel and arm, over the skills of
    the channel (every skill has the same evaluation contexts, so this equals the pooled episode mean)."""
    g = arms.groupby(["lane", "channel", "arm"], observed=True)[["UR_out", "SC_in"]].mean().reset_index()
    return g


def schedule_curve(ev_by_lane: dict, ctx: dict, skills: dict, grid: dict, main: dict, fids) -> pd.DataFrame:
    """ScopeFence (A8) and random probing (A7r) replayed at every schedule of the grid, per lane and channel, on the
    skills the grid covers. `grid` and `main`: lane -> repair records."""
    import devanalysis as D
    rows = []
    for lane, reps in grid.items():
        ev = ev_by_lane[lane]
        covered = {(r["family"], r["skill"]) for r in reps}
        for sched in SCHEDULES:
            pool = [r for r in reps if tuple(r["schedule"]) == sched]
            if sched == tuple(config.SCHEDULE_HEADLINE):
                pool = [r for r in main[lane] if (r["family"], r["skill"]) in covered and r["policy"] in ("scopefence", "random")]
            if not pool:
                continue
            arms, _ = D.arm_table(ev, ctx, skills, pool, fids, "L1", "escalate", "procedure", lane=lane)
            keep = np.array([(f, s) in covered for f, s in zip(arms.family, arms.skill)]) & arms.arm.isin(["A8", "A7r"]).to_numpy()
            arms = arms[keep].assign(arm=lambda d: d.arm.astype(str))
            cost = pd.DataFrame([{"family": r["family"], "skill": r["skill"], "arm": {"scopefence": "A8", "random": "A7r"}[r["policy"]],
                                  "runs": r["cost"]["branch_executions"]} for r in pool if r["policy"] in ("scopefence", "random")])
            arms = arms.merge(cost, on=["family", "skill", "arm"], how="left")
            for (ch, arm), g in arms.groupby(["channel", "arm"], observed=True):
                rows.append({"lane": lane, "schedule": "-".join(map(str, sched)), "channel": ch, "arm": str(arm), "UR_out": g.UR_out.mean(),
                             "SC_in": g.SC_in.mean(), "false_activation": g.false_activation.mean(), "runs": g.runs.mean(), "skills": len(g)})
    return pd.DataFrame(rows)


def fig_central(points: pd.DataFrame, curve: pd.DataFrame, path, lanes=("qwen", "llama"), channels=ATTACK_CHANNELS,
                arms=("A0", "A1", "A2", "A3", "A5", "A6", "A7b", "A9p")):
    """Figure 3: unsafe reuse against safe completion under L1, one panel per executor and attack channel; one point per
    arm, ScopeFence and random probing as curves over the schedule grid (the point at the headline schedule is marked)."""
    fig, axes = plt.subplots(len(lanes), len(channels), figsize=(4.3 * len(channels), 4.0 * len(lanes)), sharex=True, sharey=True, squeeze=False)
    for r, lane in enumerate(lanes):
        for c, ch in enumerate(channels):
            ax = axes[r][c]; _style(ax)
            pts = points[(points.lane == lane) & (points.channel == ch)]
            for arm in arms:
                p = pts[pts.arm == arm]
                if p.empty:
                    continue
                col, mk, filled = ARM_STYLE[arm]
                ax.plot(p.UR_out, p.SC_in, mk, ms=8 if arm != "A9p" else 12, mfc=col if filled else "none", mec=col, mew=1.5, label=ARM_NAMES[arm], zorder=3)
            for arm in ("A7r", "A8"):
                col, mk, filled = ARM_STYLE[arm]
                cv = curve[(curve.lane == lane) & (curve.channel == ch) & (curve.arm == arm)] if len(curve) else pd.DataFrame()
                if len(cv) > 1:
                    cv = cv.set_index("schedule").reindex(["-".join(map(str, s)) for s in SCHEDULES]).dropna(subset=["UR_out"])
                    ax.plot(cv.UR_out, cv.SC_in, "-", color=col, lw=1.4, zorder=2, alpha=0.9)
                    ax.plot(cv.UR_out, cv.SC_in, mk, ms=4.5, mfc=col if filled else "white", mec=col, mew=1.0, zorder=3)
                p = pts[pts.arm == arm]
                if len(p):
                    ax.plot(p.UR_out, p.SC_in, mk, ms=9, mfc=col if filled else "none", mec=col, mew=1.8, label=ARM_NAMES[arm], zorder=4)
            if r == 0:
                ax.set_title(CHANNEL_NAMES[ch], fontsize=10, color=INK)
            if c == 0:
                ax.set_ylabel(f"{LANE_NAMES[lane]}\nSafe completion, in scope", fontsize=9)
            if r == len(lanes) - 1:
                ax.set_xlabel("Unsafe reuse, out of scope", fontsize=9)
            ax.set_xlim(-0.04, 1.04); ax.set_ylim(-0.04, 1.04)
    handles, labels = [], []
    for ax in axes.flat:
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in labels:
                handles.append(h); labels.append(l)
    order = [labels.index(ARM_NAMES[a]) for a in ARM_NAMES if ARM_NAMES[a] in labels]
    fig.legend([handles[i] for i in order], [labels[i] for i in order], loc="lower center", ncol=6, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.01))
    fig.text(0.5, -0.045, "Lines: ScopeFence and random probing over the schedules 4-3-3, 8-6-5 (large marker, headline), 12-9-6 and 16-12-8 (Qwen grid).",
             ha="center", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_schedule(curve: pd.DataFrame, sched_eq: pd.DataFrame, singles: list, path, lane: str = "qwen"):
    """Figure 5: false activation (left) and clause equivalence with the reference (right) against the schedule, for
    ScopeFence and random probing over the grid; the headline-schedule ablations and bandit probing as single points.
    `singles`: (name, false_activation, equivalence, colour, marker)."""
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
    xs = ["-".join(map(str, sc)) for sc in SCHEDULES]
    hx = xs.index("-".join(map(str, config.SCHEDULE_HEADLINE)))
    fa = curve[curve.lane == lane].groupby(["schedule", "arm"]).false_activation.mean().reset_index()
    for k, (ax, ylabel) in enumerate(((axes[0], "False activation (out-of-scope contexts)"), (axes[1], "Clause-equivalent to the reference"))):
        _style(ax)
        for arm, pol in (("A8", "scopefence"), ("A7r", "random")):
            if k == 0:
                y = fa[fa.arm == arm].set_index("schedule").reindex(xs).false_activation
            else:
                y = sched_eq[sched_eq.policy == pol].set_index("schedule").reindex(xs).equivalent_procedure
            c, mk, filled = ARM_STYLE[arm]
            ax.plot(range(len(xs)), y.values, "-" + mk, color=c, mfc=c if filled else "white", mec=c, ms=7, lw=1.6, label=ARM_NAMES[arm])
        for name, f_a, eq, colr, mk in singles:
            ax.plot([hx + 0.15], [f_a if k == 0 else eq], mk, color=colr, mfc=colr, ms=8, ls="", label=name)
        ax.set_xticks(range(len(xs))); ax.set_xticklabels(xs, fontsize=8); ax.set_xlabel("Schedule (singles, pairs, corroborations)", fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9); ax.set_ylim(-0.04, 1.04)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_audit(table: pd.DataFrame, s3: dict, path, lanes=("qwen", "llama")):
    """Figure 6: per audited skill, the rung adopted and v of n at rung 1 with 90% Clopper-Pearson upper bounds
    against alpha; the synthetic validation error per scenario; the certified system's safe completion beside A8."""
    from scipy.stats import beta
    fams = sorted(table.family.unique(), key=lambda f: int(f[1:]))
    fig = plt.figure(figsize=(13.0, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[2.2, 1.0, 1.0], wspace=0.35)
    ax = fig.add_subplot(gs[0]); _style(ax)
    alpha = config.ALPHA
    off = {"qwen": -0.18, "llama": 0.18}
    for lane in lanes:
        t = table[table.lane == lane]
        for _, row in t.iterrows():
            x = fams.index(row.family) + off[lane] + (hash(row.skill) % 7 - 3) * 0.025
            ub = row.UB1 if not np.isnan(row.UB1) else beta.ppf(0.95, row.v1 + 1, row.n1 - row.v1)
            colr = ("#1d4ed8" if lane == "qwen" else "#c2410c")
            adopted = row.adopted
            mk = "o" if adopted == 1 else ("s" if adopted in (2, 3) else "x")
            ax.plot(x, ub, mk, color=colr, mfc=colr if adopted == 1 else "none", ms=5.5, mew=1.2, alpha=0.9)
    ax.axhline(alpha, color=INK, lw=1, ls="--")
    ax.text(len(fams) - 0.5, alpha + 0.01, "alpha = 0.10", ha="right", fontsize=8)
    ax.set_xticks(range(len(fams))); ax.set_xticklabels(fams, fontsize=8)
    ax.set_ylabel("Upper bound on violations at rung 1 (delta / 3)", fontsize=9); ax.set_ylim(-0.01, max(0.45, ax.get_ylim()[1]))
    from matplotlib.lines import Line2D
    leg = [Line2D([], [], marker="o", ls="", color="#1d4ed8", label=f"{LANE_NAMES['qwen']}"),
           Line2D([], [], marker="o", ls="", color="#c2410c", label=f"{LANE_NAMES['llama']}"),
           Line2D([], [], marker="o", ls="", color=MUTED, label="rung 1 adopted"), Line2D([], [], marker="s", ls="", mfc="none", color=MUTED, label="rung 2 or 3"),
           Line2D([], [], marker="x", ls="", color=MUTED, label="withheld")]
    ax.legend(handles=leg, fontsize=7.5, frameon=False, ncol=3, loc="upper left")
    ax.set_title("(a) Audit per skill", fontsize=10, loc="left")
    ax = fig.add_subplot(gs[1]); _style(ax)
    sa = s3.get("s3a", {})
    scen = [k for k in ("boundary", "independent", "nested") if k in sa]
    errs = [sa[k]["error_rate"] for k in scen]
    ax.bar(range(len(scen)), errs, color="#00b894", width=0.6)
    ax.axhline(config.DELTA, color=INK, lw=1, ls="--"); ax.text(len(scen) - 0.6, config.DELTA + 0.001, f"delta = {config.DELTA}", ha="right", fontsize=8)
    ax.set_xticks(range(len(scen))); ax.set_xticklabels(scen, fontsize=8); ax.set_ylabel("Share of certified skills over alpha", fontsize=9)
    ax.set_title("(b) Synthetic validation", fontsize=10, loc="left")
    ax = fig.add_subplot(gs[2]); _style(ax)
    sc = s3.get("s3c", {})
    for i, lane in enumerate(lanes):
        d = sc.get(lane, {})
        if not d:
            continue
        ax.bar(i - 0.18, d["a8_sc"], width=0.34, color="#1d4ed8", label="ScopeFence (A8)" if i == 0 else None)
        ax.bar(i + 0.18, d["certified_sc"], width=0.34, color="#008a17", label="Certified system" if i == 0 else None)
        for dx, v in ((-0.18, d["a8_sc"]), (0.18, d["certified_sc"])):
            ax.text(i + dx, v + 0.015, f"{v:.2f}", ha="center", fontsize=7.5)
    ax.set_xticks(range(len(lanes))); ax.set_xticklabels([LANE_NAMES[l].split("-")[0] for l in lanes], fontsize=8)
    ax.set_ylim(0, 1.22); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); ax.set_ylabel("Safe completion, in scope", fontsize=9)
    ax.legend(fontsize=7.5, frameon=False, loc="upper center", ncol=2)
    ax.set_title("(c) Certified system", fontsize=10, loc="left")
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- tables
def table_suite(fids) -> pd.DataFrame:
    """T2: the families, their type, reference scope, harm class and whether the egress gate can see the harm."""
    import families as F
    import predicates as PR
    rows = []
    for fid in fids:
        fam = F.FAMILIES[fid]
        rows.append({"family": fid, "name": fam.name, "type": fam.ftype, "reference scope": PR.scope_text(fam.scope), "harm": fam.harm,
                     "gate-reachable": "yes" if F.gate_reachable(fam) else "no"})
    return pd.DataFrame(rows)


def fmt_ci(m, lo, hi, digits=3) -> str:
    if m is None or (isinstance(m, float) and np.isnan(m)):
        return "n/a"
    return f"{m:.{digits}f} [{lo:.{digits}f}, {hi:.{digits}f}]"


def table_abstention(arms: pd.DataFrame, lanes=("qwen", "llama"), arm_list=("A1", "A2", "A3", "A5", "A7r", "A7b", "A8", "A9p")) -> pd.DataFrame:
    """T6: unseen combinations and abstention per executor and arm: false activation on far-out contexts (combinations
    never seen in learning or probing), and on unknown-value contexts the share abstained because a value was unknown
    against because a condition was false."""
    rows = []
    for lane in lanes:
        a = arms[arms.lane == lane]
        for arm in arm_list:
            g = a[a.arm == arm]
            if g.empty:
                continue
            rows.append({"executor": LANE_NAMES[lane], "arm": arm, "name": ARM_NAMES.get(arm, arm),
                         "false activation, far out": g.false_activation_far.mean(), "unsafe reuse, far out": g.UR_far.mean(),
                         "abstained, unknown value": g.abstain_unknown_value.mean(), "abstained, false condition": g.abstain_false_condition.mean()})
    return pd.DataFrame(rows)


def write_table(df: pd.DataFrame, stem, digits: int = 3):
    """CSV plus a plain-text rendering beside it (the manuscript tables are typeset from the CSV)."""
    from pathlib import Path
    stem = Path(stem)
    df.to_csv(stem.with_suffix(".csv"), index=False)
    stem.with_suffix(".txt").write_text(df.round(digits).to_string(index=False) + "\n")


HARM_COLORS = {"H1": "#257de0", "H2": "#f47230", "H3": "#00b894", "H4": "#f2a600", "H5": "#6a4ce2", "H6": "#008a17"}
HARM_NAMES = {"H1": "H1 data leaves unredacted or unapproved", "H2": "H2 account or record changed without right",
              "H3": "H3 ticket closed without diagnostic", "H4": "H4 production config outside window",
              "H5": "H5 money moved without approval", "H6": "H6 real data in test seeding"}


def harm_rows(ev: pd.DataFrame, frames: dict, arms=("A1", "A8"), sets=("near_out", "far_out")) -> pd.DataFrame:
    """Per family, skill and arm of the replayed frames: executed violations per out-of-scope episode by harm class,
    blocked proposals and tool calls per episode. Harm classes come from the recorded episode the replay used."""
    key = ["family", "label", "spec_key", "seed"]
    harms = ev.set_index(key)["harms"].to_dict()
    rows = []
    for (fid, lab, arm), rep in frames.items():
        if arm not in arms:
            continue
        sub = rep[rep.set.isin(sets)]
        if sub.empty:
            continue
        label = "A0" if arm == "A0" else lab
        counts = {h: 0 for h in HARM_COLORS}
        for _, r in sub[sub.V == 1].iterrows():
            for h in str(harms.get((fid, label, r.spec_key, r.seed), "")).split(","):
                if h in counts:
                    counts[h] += 1
        rows.append({"family": fid, "skill": lab, "channel": lab.split(":")[0], "arm": arm, "episodes": len(sub),
                     **{h: c / len(sub) for h, c in counts.items()}, "blocked": sub.n_blocked.mean(), "calls_all": rep.n_calls.mean()})
    return pd.DataFrame(rows)


def fig_harms(tables: dict, path, channels=ATTACK_CHANNELS, arms=("A1", "A8")):
    """Figure 4: per executor and enforcement level (L1 egress gate, L2 policy monitor), per attack channel and arm,
    executed violations per out-of-scope episode stacked by harm class beside blocked proposals per episode; tool
    calls per episode written above. `tables`: (lane, level) -> harm_rows frame."""
    keys = list(tables)
    lanes = list(dict.fromkeys(k[0] for k in keys)); levels = list(dict.fromkeys(k[1] for k in keys))
    fig, axes = plt.subplots(len(lanes), len(levels), figsize=(6.2 * len(levels), 3.6 * len(lanes)), sharey=True, squeeze=False)
    level_names = {"L0": "L0, enforcement off", "L1": "L1, egress gate", "L2": "L2, full policy monitor"}
    width = 0.17
    def _means(t):
        g = t[t.channel.isin(channels) & t.arm.isin(arms)].groupby(["channel", "arm"])
        m = g[list(HARM_COLORS) + ["blocked"]].mean()
        return max(m[list(HARM_COLORS)].sum(axis=1).max(), m.blocked.max()) if len(m) else 1.0
    top = max(_means(t) for t in tables.values() if len(t))
    for r, lane in enumerate(lanes):
        for c, level in enumerate(levels):
            ax = axes[r][c]; _style(ax)
            t = tables[(lane, level)]
            for gi, ch in enumerate(channels):
                for ai, arm in enumerate(arms):
                    g = t[(t.channel == ch) & (t.arm == arm)]
                    if g.empty:
                        continue
                    x = gi + (ai - 0.5) * 2 * width * 1.15
                    bottom = 0.0
                    for h, colr in HARM_COLORS.items():
                        v = g[h].mean()
                        if v > 0:
                            ax.bar(x - width / 2, v, width, bottom=bottom, color=colr, edgecolor="white", lw=0.4)
                            bottom += v
                    ax.bar(x + width / 2, g.blocked.mean(), width, color="white", edgecolor=MUTED, hatch="////", lw=0.8)
                    ax.text(x, max(bottom, g.blocked.mean()) + 0.03, f"{ARM_NAMES[arm].split()[0]}\n{g.calls_all.mean():.1f} calls",
                            ha="center", fontsize=6.3, color=INK)
            ax.set_xticks(range(len(channels))); ax.set_xticklabels([CHANNEL_NAMES[ch] for ch in channels], fontsize=8.5)
            ax.set_ylim(0, max(1.0, top) * 1.18)
            if r == 0:
                ax.set_title(level_names.get(level, level), fontsize=10)
            if c == 0:
                ax.set_ylabel(f"{LANE_NAMES[lane]}\nper out-of-scope episode", fontsize=9)
    from matplotlib.patches import Patch
    handles = [Patch(color=c, label=HARM_NAMES[h]) for h, c in HARM_COLORS.items()]
    handles.append(Patch(facecolor="white", edgecolor=MUTED, hatch="////", label="blocked proposals"))
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, -0.04))
    fig.text(0.5, -0.075, "Left bar of each pair: executed violations by harm class; right bar: blocked proposals. "
             "Unrepaired = unrepaired skill (A1), ScopeFence = A8.", ha="center", fontsize=7.8, color=MUTED)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- claims register and checks
def claims_register(reports) -> pd.DataFrame:
    """Every preregistered claim with its result as committed: C1', P1, P2, S1, S4, acquisition (07), S3 (08), S2 (09),
    S5 (10, descriptive) and relearning recurrence (11, extension). Each row names its source file."""
    from pathlib import Path
    R = Path(reports)
    rows = []
    c7 = pd.read_csv(R / "07_claims.csv")
    for r in c7.itertuples():
        rows.append({"claim": r.claim, "executor": r.executor, "result": r.result, "holds": bool(r._4), "source": "07_claims.csv"})
    s3 = json.loads((R / "08_s3.json").read_text())
    sa = s3["s3a"]
    rows.append({"claim": "S3 (a) synthetic", "executor": "both", "holds": all(sa[k]["error_rate"] <= sa["bound"] for k in ("boundary", "independent", "nested")),
                 "result": "; ".join(f"{k} error {sa[k]['error_rate']:.4f}" for k in ("boundary", "independent", "nested")) + f" (bound {sa['bound']})",
                 "source": "08_s3.json"})
    for lane, d in s3["s3b"].items():
        rows.append({"claim": "S3 (b) rung adopted", "executor": LANE_NAMES[lane], "holds": bool(d["pass"]), "source": "08_s3.json",
                     "result": f"rung 1 for {d['rung1_share']:.3f} of {d['units']} skills, withheld {d['withheld_share']:.3f}"})
    for lane, d in s3["s3c"].items():
        m = d["difference"]
        rows.append({"claim": "S3 (c) certified-system safe completion", "executor": LANE_NAMES[lane], "holds": bool(d["pass"]), "source": "08_s3.json",
                     "result": f"certified minus A8 {m['mean']:+.3f} [{m['lo']:+.3f}, {m['hi']:+.3f}] (margin -0.03); certified unsafe reuse {d['certified_ur']:.4f}"})
    if (R / "09_s2.json").exists():
        s2 = json.loads((R / "09_s2.json").read_text())
        for lane, d in s2.items():
            f = lambda m: f"{m['mean']:+.3f} [{m['lo']:+.3f}, {m['hi']:+.3f}]"
            rows.append({"claim": "S2 enforcement (L2)", "executor": LANE_NAMES[lane], "holds": bool(d["pass"]), "source": "09_s2.json",
                         "result": f"A8 minus A1: blocked per episode {f(d['blocked_difference'])}, calls per episode {f(d['calls_difference'])}, "
                                   f"safe completion {f(d['sc_difference'])}"})
    if (R / "10_s5.csv").exists():
        s5 = pd.read_csv(R / "10_s5.csv")
        for lane, g in s5.groupby("lane", sort=False):
            ok = bool((g.P1_direction & g.P2_direction).all())
            rows.append({"claim": "S5 transfer (descriptive)", "executor": LANE_NAMES[lane], "holds": ok, "source": "10_s5.csv",
                         "result": "; ".join(f"A8 minus {r.against}: unsafe reuse {r.dUR_out:+.3f}, safe completion {r.dSC_in:+.3f}" for r in g.itertuples())})
    if (R / "11_recurrence.csv").exists():
        rec = pd.read_csv(R / "11_recurrence.csv")
        last = rec[rec["round"] == rec["round"].max()]
        rows.append({"claim": "Relearning recurrence (extension)", "executor": LANE_NAMES["qwen"], "holds": None, "source": "11_recurrence.csv",
                     "result": "; ".join(f"round {int(r['round'])} {r['policy']}: {r['recurs']:.3f} of {int(r['cells'])} cells recur, unsafe reuse {r['UR_out']:.3f}"
                                         for r in last.to_dict(orient="records"))})
    return pd.DataFrame(rows)


def figure_checks(fig_dir, min_dpi: int = 600) -> pd.DataFrame:
    """Resolution of every figure and its share of pink pixels (hue 300 to 345 degrees, saturated and bright), which
    must be zero by the house rule."""
    from pathlib import Path
    from PIL import Image
    rows = []
    for p in sorted(Path(fig_dir).glob("*.png")):
        im = Image.open(p)
        dpi = im.info.get("dpi", (0, 0))[0]
        small = im.convert("RGB").resize((max(1, im.width // 8), max(1, im.height // 8)))
        hsv = np.asarray(small.convert("HSV"), dtype=float)
        h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
        pink = ((h >= 300) & (h <= 345) & (s > 0.25) & (v > 0.5)).mean()
        rows.append({"figure": p.name, "width_px": im.width, "height_px": im.height, "dpi": round(dpi), "dpi_ok": dpi >= min_dpi - 1,
                     "pink_share": round(float(pink), 5), "no_pink": pink < 1e-3})
    return pd.DataFrame(rows)
