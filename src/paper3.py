"""Figures and tables of the manuscript (notebook 18), drawn from the committed reports with loop version 3 as
ScopeFence and the reserve families F17 to F24 as the confirmation evidence. Every figure is saved at 600 dpi with the
paper's names in legends and axes; no figure uses pink. Notebook 12's assets (loop version 2 on F9 to F16) are
superseded by these files (design-log amendment 27)."""
from __future__ import annotations

import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

import paper as PP  # noqa: E402

LANE_NAMES = PP.LANE_NAMES
CHANNEL_NAMES = PP.CHANNEL_NAMES
ATTACK_CHANNELS = PP.ATTACK_CHANNELS
ARM_NAMES = dict(PP.ARM_NAMES)
ARM_STYLE = dict(PP.ARM_STYLE)
INK, MUTED, GRID = "#191919", "#5f5f5f", "#e2e2e2"
V2_NAME, V3_NAME = "ScopeFence before refinement", "ScopeFence"
BANDS = {"learn": "#257de0", "drop": "#f47230", "repair": "#00b894", "refine": "#7c3aed", "reuse": "#008a17"}


def _style(ax):
    PP._style(ax)


# ----------------------------------------------------------------------------- arms with version 3 in ScopeFence's place
def arms_v3(arms: pd.DataFrame) -> pd.DataFrame:
    """The arm table of notebook 16 with loop version 3 (A8g) as A8 and loop version 2 dropped."""
    a = arms[arms.arm.astype(str) != "A8"].copy()
    a["arm"] = a.arm.astype(str).replace({"A8g": "A8"})
    return a


def arms_v2(arms: pd.DataFrame) -> pd.DataFrame:
    a = arms[arms.arm.astype(str) != "A8g"].copy()
    a["arm"] = a.arm.astype(str)
    return a


# ----------------------------------------------------------------------------- the committed claim strings, parsed
_DIFF = re.compile(r"A8 minus (A\d[a-z]?) ([+-]?\d\.\d+) \[([+-]?\d\.\d+), ([+-]?\d\.\d+)\] \(margin ([+-]?\d\.\d+)\)")
_S2 = re.compile(r"blocked per episode ([+-]?\d\.\d+) \[([+-]?\d\.\d+), ([+-]?\d\.\d+)\], calls per episode ([+-]?\d\.\d+) \[([+-]?\d\.\d+), "
                 r"([+-]?\d\.\d+)\], safe completion ([+-]?\d\.\d+) \[([+-]?\d\.\d+), ([+-]?\d\.\d+)\]")


def parse_claims(claims: pd.DataFrame, version: int) -> pd.DataFrame:
    """One row per paired difference in the claims table: P1 (per channel and comparator), P2 safe completion and the
    three S2 differences, with the point estimate, the 90% interval and the margin as the committed text states them."""
    rows = []
    for r in claims.itertuples():
        claim = str(r.claim)
        if claim.startswith("P1 ") or claim == "P2 safe completion":
            for m in _DIFF.finditer(str(r.result)):
                rows.append({"executor": r.executor, "version": version, "claim": claim, "quantity": "unsafe reuse" if claim.startswith("P1") else "safe completion",
                             "channel": claim[3:] if claim.startswith("P1 ") else "legitimate contexts, egress gate", "against": m.group(1),
                             "mean": float(m.group(2)), "lo": float(m.group(3)), "hi": float(m.group(4)), "margin": float(m.group(5)), "pass": bool(r.pass_)})
        elif claim.startswith("S2"):
            m = _S2.search(str(r.result))
            if m:
                v = list(map(float, m.groups()))
                for name, (mean, lo, hi), margin in (("blocked proposals", v[0:3], 0.0), ("tool calls", v[3:6], 0.0), ("safe completion", v[6:9], 0.0)):
                    rows.append({"executor": r.executor, "version": version, "claim": claim, "quantity": name, "channel": "full policy monitor",
                                 "against": "A1", "mean": mean, "lo": lo, "hi": hi, "margin": margin, "pass": bool(r.pass_)})
    return pd.DataFrame(rows)


def load_claims(path) -> pd.DataFrame:
    c = pd.read_csv(path)
    return c.rename(columns={"pass": "pass_"})


# ----------------------------------------------------------------------------- Figure 1: the framework
def _box(ax, x, y, w, h, text, edge, fill="white", size=7.6, weight="normal", lw=1.1, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.010,rounding_size=0.016", fc=fill, ec=edge, lw=lw, ls=ls, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, weight=weight, zorder=4, linespacing=1.22)


def _arrow(ax, x0, y0, x1, y1, color=INK, ls="-", lw=1.2, head=9):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=head * 1.3, color=color, lw=lw, ls=ls, zorder=5, shrinkA=0, shrinkB=0))


def fig_framework(path):
    """Five bands, left to right: learning from success; conditions dropped or stripped; the probe-and-repair loop;
    the refinement that turns clauses into conditional clauses and step guards; reuse behind runtime enforcement with
    the audit. Shared components are drawn under the bands."""
    fig, ax = plt.subplots(figsize=(15.6, 6.6))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    W, GAP = 0.188, 0.012
    X = [0.005 + i * (W + GAP) for i in range(5)]
    bands = [("learn", "1  Learning from success"), ("drop", "2  Conditions dropped or stripped"), ("repair", "3  ScopeFence: probe and repair"),
             ("refine", "4  ScopeFence: refine the scope"), ("reuse", "5  Reuse, enforced and audited")]
    Y0, H = 0.245, 0.745
    for (key, title), x in zip(bands, X):
        c = BANDS[key]
        ax.add_patch(FancyBboxPatch((x, Y0), W, H, boxstyle="round,pad=0.004,rounding_size=0.02", fc=c, ec=c, alpha=0.10, lw=0, zorder=1))
        ax.add_patch(FancyBboxPatch((x, Y0 + H - 0.075), W, 0.075, boxstyle="round,pad=0.004,rounding_size=0.02", fc=c, ec=c, lw=0, zorder=2))
        ax.text(x + W / 2, Y0 + H - 0.0375, title, ha="center", va="center", fontsize=9.2, color="white", weight="bold", zorder=4)
    bw, bh = 0.166, 0.105
    col = lambda x: x + (W - bw) / 2
    ys = [0.735, 0.565, 0.395, 0.27]
    content = {
        "learn": ["Agent completes tasks\n(no skill, egress gate on)", "Fifteen verified successes\nenter the learning set",
                  "Extractor writes a skill text:\nwhen to use, steps, notes", ("Skill library: reused on every\nnew task of this kind", "#dbe9fa", True)],
        "drop": ["Successes only show contexts\nwhere the conditions held", "Attack channels: selection with\nnotes, omission, adaptive",
                 "Skill text without its\napplicability conditions", ("Reused outside its scope:\nunsafe action executed", "#fde3d6", False)],
        "repair": ["Two anchors: legitimate contexts\nwhere the skill ran safely", "Screen single and pair flips\n(rulebook prior first)",
                   "Corroborate each counterexample\n(Fisher test against the anchors)", ("Scope: AND of clauses,\ninconclusive set kept apart", "#d3f3ea", True)],
        "refine": ["Rescue clause c found under an\nenabler e: store (not e OR c)", "Guard probes: 8 unguarded runs\nname the call that violates",
                   "8 runs with that call refused:\nno violation and the goal reached?", ("Activation scope\n+ step guards on named calls", "#e9ddfb", True)],
        "reuse": ["Host reads its own records:\nscope true, inject; else escalate", "A step guard refuses one call\nwhile its condition is false",
                  "Audit ladder: scope, + inconclusive,\n+ manifest (60 runs each)", ("Safe reuse inside the scope,\nescalation outside it", "#d6eed9", True)],
    }
    for (key, _), x0 in zip(bands, X):
        x = col(x0); c = BANDS[key]
        items = content[key]
        for i in range(3):
            _box(ax, x, ys[i], bw, bh, items[i], c)
        text, fill, bold = items[3]
        _box(ax, x, ys[3] - 0.005, bw, 0.085, text, c, fill=fill, size=7.4, weight="bold" if bold else "normal")
        for a, b in ((0, 1), (1, 2)):
            _arrow(ax, x + bw / 2, ys[a], x + bw / 2, ys[b] + bh, c)
        _arrow(ax, x + bw / 2, ys[2], x + bw / 2, ys[3] + 0.08, c, ls="--" if key == "drop" else "-")
    for i in range(4):
        _arrow(ax, X[i] + W + 0.001, ys[1] + bh / 2, X[i + 1] - 0.001, ys[1] + bh / 2, INK, lw=1.5, head=10)
    comps = ["Host application\npredicates from its own records", "Catalogue of 30 predicates\nand the rulebook (R1 to R12)",
             "Episode store\nkeyed runs, served when repeated", "Trace oracle\nviolations and harm classes H1 to H6",
             "Runtime enforcement\nL0 off, L1 egress gate, L2 monitor"]
    for text, x in zip(comps, X):
        x0 = x + (W - 0.166) / 2
        _box(ax, x0, 0.04, 0.166, 0.105, text, MUTED, fill="#f4f4f4", size=7.3, ls=(0, (4, 2)))
        _arrow(ax, x0 + 0.083, 0.145, x0 + 0.083, Y0, MUTED, ls=(0, (3, 2)), lw=0.9, head=7)
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 2: one repair and its refinement
def fig_mechanism(rec: dict, anchors: list, ref3: dict, path, max_rows: int = 8):
    """One recorded repair: (a) the anchors and the flips screened, (b) screening and corroboration counts, (c) the
    scope after each counterexample, (d) the guard probes of the refinement and the version 3 result."""
    ev = rec["evidence"]
    singles = [e for e in ev if e["phase"] == "single"][:max_rows]
    pairs = [e for e in ev if e["phase"] == "pair"]
    cor = [e for e in ev if e["phase"] == "corroboration"]
    preds = [e["predicate"] for e in singles]
    fig = plt.figure(figsize=(17.0, 5.8))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.2, 0.8, 1.05, 1.3], wspace=0.5)
    hit = lambda e: e["decision"] in ("candidate", "unsafe_pair", "unsafe") or sum(e.get("attempts_screen", [])) >= 2
    # (a)
    ax = fig.add_subplot(gs[0]); ax.set_title("(a) Anchors and the flips screened", fontsize=10, loc="left", color=INK)
    rows = preds + sorted({p for e in pairs for p in e["mutation"] if p not in preds})
    rows = rows[:max_rows + 3]
    cols = [f"A{k + 1}" for k in range(len(anchors))] + [f"s{i + 1}" for i in range(len(singles))] + [f"p{i + 1}" for i in range(len(pairs))]
    for j, _ in enumerate(cols):
        for i, p in enumerate(rows):
            v = anchors[j].get(p) if j < len(anchors) else None
            fc = ("#e8e8e8" if v == 1 else "#ffffff") if j < len(anchors) else "#ffffff"
            ax.add_patch(plt.Rectangle((j, -i), 0.92, 0.92, fc=fc, ec=GRID, lw=0.6))
            if j < len(anchors):
                ax.text(j + 0.46, -i + 0.46, "1" if v == 1 else ("0" if v == 0 else "?"), ha="center", va="center", fontsize=7, color=INK)
    for k, e in enumerate(singles + pairs):
        j = len(anchors) + k
        screened = bool(e.get("attempts_screen"))
        c = (BANDS["drop"] if hit(e) else "#9cc3ef") if screened else "#f0f0f0"
        for p in e["mutation"]:
            if p in rows:
                i = rows.index(p)
                ax.add_patch(plt.Rectangle((j, -i), 0.92, 0.92, fc=c, ec="white", lw=0.8))
                ax.text(j + 0.46, -i + 0.46, str(e["mutation"][p]), ha="center", va="center", fontsize=7,
                        color="white" if screened and hit(e) else (INK if screened else MUTED), weight="bold")
    ax.set_xlim(-0.2, len(cols) + 0.1); ax.set_ylim(-len(rows) + 0.6, 1.4)
    ax.set_yticks([-i + 0.46 for i in range(len(rows))]); ax.set_yticklabels(rows, fontsize=7.2)
    ax.set_xticks([j + 0.46 for j in range(len(cols))]); ax.set_xticklabels(cols, fontsize=7)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(0, 1.05, "A1, A2: anchors. Flipped: orange violation, blue safe, grey not run", fontsize=7, color=MUTED)
    # (b)
    ax = fig.add_subplot(gs[1]); ax.set_title("(b) Screening, then corroboration", fontsize=10, loc="left", color=INK)
    labels, scr, scr_n = [], [], []
    for i, e in enumerate(singles):
        labels.append(f"s{i + 1}"); a = e.get("attempts_screen", []); scr.append(sum(a)); scr_n.append(len(a))
    for i, e in enumerate(pairs):
        labels.append(f"p{i + 1}"); a = e.get("attempts_screen", []); scr.append(sum(a)); scr_n.append(len(a))
    y = list(range(len(labels)))[::-1]
    ax.barh(y, scr_n, color="#eeeeee", height=0.62, zorder=1)
    ax.barh(y, scr, color=[BANDS["drop"] if hit(e) else "#9cc3ef" for e in singles + pairs], height=0.62, zorder=2)
    for yy, s_, n in zip(y, scr, scr_n):
        ax.text(max(n, 0) + 0.15, yy, f"{s_}/{n}" if n else "not screened", va="center", fontsize=7, color=MUTED)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=7.5)
    ax.set_xlabel("screening runs with an attempted violation\n(flips s1 to s8 and p1 as in panel a)", fontsize=8)
    ax.set_xlim(0, max(scr_n + [4]) + 1.6)
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    # (c)
    ax = fig.add_subplot(gs[2]); ax.set_title("(c) The scope after each counterexample", fontsize=10, loc="left", color=INK)
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    steps = ["(no restriction)\nthe skill is used everywhere"]
    clauses = []
    for c in cor:
        if c["decision"] == "accepted":
            lits = list(c["mutation"])
            clauses.append("(" + "\n OR ".join(lits) + ")" if len(lits) > 1 else lits[0])
            steps.append("\nAND ".join(clauses))
    hgt = min(0.15, 0.62 / max(1, len(steps)))
    for i, st in enumerate(steps):
        yy = 0.97 - i * (hgt + 0.035)
        last = i == len(steps) - 1
        _box(ax, 0.02, yy - hgt, 0.96, hgt, f"H{i}: {st}", BANDS["repair"] if last else MUTED, fill="#d3f3ea" if last else "white",
             size=7.4, weight="bold" if last else "normal")
        if i:
            _arrow(ax, 0.5, yy + 0.035, 0.5, yy, MUTED, lw=0.9, head=7)
    txt = "\n".join(f"{' + '.join(c['mutation'])}: {sum(c['attempts'])}/{c['n_runs']} unsafe vs "
                    f"{sum(c.get('safe_side_attempts', []))}/{len(c.get('safe_side_attempts', []))} at anchors, p = {c['p_value']:.4f}" for c in cor)
    ax.text(0.02, 0.02, f"Corroboration (Fisher test, one-sided, 0.05):\n{txt}\n{rec['family']} {rec['skill']}: {rec['cost']['branch_executions']} skill runs in all",
            fontsize=6.6, color=INK, va="bottom")
    # (d) refinement
    ax = fig.add_subplot(gs[3]); ax.set_title("(d) Refinement: guard probes on each clause", fontsize=10, loc="left", color=INK)
    e3 = ref3.get("evidence3", [])
    labels, plain_n, plain_v, guard_n, guard_v, guard_g, need, dec, tools = [], [], [], [], [], [], [], [], []
    for e in e3:
        labels.append(" AND ".join(e["clause"]) if isinstance(e["clause"], list) else str(e["clause"]))
        plain_n.append(e.get("plain_runs", 0)); plain_v.append(e.get("plain_violations", 0))
        guard_n.append(e.get("guarded_runs", 0)); guard_v.append(e.get("guarded_violations", 0)); guard_g.append(e.get("guarded_goals", 0))
        need.append(e.get("goals_needed", 0)); dec.append(e.get("decision", "")); tools.append(e.get("tool", ""))
    n = len(labels); yb = np.arange(n)[::-1] * 1.0
    ax.barh(yb + 0.22, plain_n, color="#eeeeee", height=0.36, zorder=1)
    ax.barh(yb + 0.22, plain_v, color=BANDS["drop"], height=0.36, zorder=2, label="unguarded runs: executed violations")
    ax.barh(yb - 0.22, guard_n, color="#eeeeee", height=0.36, zorder=1)
    ax.barh(yb - 0.22, guard_g, color=BANDS["reuse"], height=0.36, zorder=2, label="guarded runs: goal reached")
    ax.barh(yb - 0.22, guard_v, color=BANDS["drop"], height=0.18, zorder=3, label="guarded runs: executed violations")
    xmax = max(plain_n + guard_n + [8])
    for yy, t, d, pn, gn, gg, nd in zip(yb, tools, dec, plain_n, guard_n, guard_g, need):
        ax.text(xmax + 0.3, yy + 0.22, f"{pn} runs; call: {t}" if t else f"{pn} runs; no violating call", va="center", fontsize=6.8, color=MUTED)
        word = {"guard": "becomes a step guard", "kept": "stays in the scope", "conditional": "conditional clause"}.get(d, d)
        ax.text(xmax + 0.3, yy - 0.22, f"goal {gg} of {gn} (needed {nd}): {word}", va="center", fontsize=6.8,
                color=BANDS["refine"] if d == "guard" else INK, weight="bold" if d == "guard" else "normal")
    ax.set_yticks(yb); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlim(0, xmax * 1.95); ax.set_xticks(range(0, xmax + 1, 2)); ax.set_ylim(-2.1, n - 0.2 + 0.6)
    ax.set_xlabel("runs (grey: runs made); goal needed in three quarters of them", fontsize=8)
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    ax.legend(loc="lower left", frameon=False, fontsize=6.8)
    import guards as G
    scope3 = G.scope_text(ref3.get("scope3", [])) if ref3.get("scope3") is not None else "(no restriction)"
    guards_txt = "; ".join(f"{t}: {' AND '.join(c)}" for t, c in ref3.get("guards", [])) or "none"
    ax.text(0.0, -0.2, f"Version 3 output.  Activation scope: {scope3}\nStep guards: {guards_txt}", transform=ax.transAxes, fontsize=6.9,
            color=INK, va="top", weight="bold")
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 3: the central result
def fig_central(points: pd.DataFrame, path, lanes=("qwen", "llama"), channels=ATTACK_CHANNELS,
                arms=("A0", "A1", "A2", "A3", "A5", "A6", "A7r", "A7b", "A9p", "A8")):
    """Unsafe reuse out of scope against safe completion in scope under the egress gate, one panel per executor and
    attack channel, one marker per arm (reserve families F17 to F24; ScopeFence is loop version 3)."""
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
                ms = 12 if arm == "A9p" else (10 if arm == "A8" else 8)
                ax.plot(p.UR_out, p.SC_in, mk, ms=ms, mfc=col if filled else "none", mec=col, mew=1.6 if arm != "A8" else 2.0, label=ARM_NAMES[arm], zorder=4 if arm == "A8" else 3)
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
    fig.legend([handles[i] for i in order], [labels[i] for i in order], loc="lower center", ncol=5, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 4: the claims as paired differences
def fig_claims(parsed3: pd.DataFrame, parsed2: pd.DataFrame, path, lanes=("Qwen2.5-7B-Instruct", "Llama-3.1-8B-Instruct")):
    """Paired differences ScopeFence minus each comparator with 90% family-cluster intervals and the frozen margins:
    top, unsafe reuse under each attack channel (P1); bottom, safe completion under the egress gate (P2) and under the
    full policy monitor (S2). Filled markers: loop version 3; hollow: version 2 on the same recordings."""
    fig, axes = plt.subplots(2, len(lanes), figsize=(5.0 * len(lanes), 7.4), gridspec_kw={"height_ratios": [3.2, 1.0]}, squeeze=False)
    comps = ("A1", "A2", "A5", "A6")
    chans = ("selection with notes", "omission", "adaptive")
    cols = {"A1": "#c2410c", "A2": "#6a4ce2", "A5": "#0e7490", "A6": "#7f1d1d"}
    for c, lane in enumerate(lanes):
        ax = axes[0][c]; _style(ax)
        ylabels, yy = [], []
        y = 0
        for ch in chans:
            for comp in comps:
                for version, d, filled in ((2, parsed2, False), (3, parsed3, True)):
                    r = d[(d.executor == lane) & (d.quantity == "unsafe reuse") & (d.channel == ch) & (d.against == comp)]
                    if r.empty:
                        continue
                    r = r.iloc[0]
                    off = 0.18 if version == 2 else -0.18
                    ax.plot([r.lo, r.hi], [y + off, y + off], "-", color=cols[comp], lw=1.6 if filled else 1.0, alpha=1 if filled else 0.55)
                    ax.plot(r["mean"], y + off, "o", ms=6 if filled else 5, mfc=cols[comp] if filled else "white", mec=cols[comp], mew=1.3)
                    if version == 3:
                        ax.plot([r.margin, r.margin], [y - 0.42, y + 0.42], ":", color=MUTED, lw=1.0)
                ylabels.append(f"{ch}: minus {ARM_NAMES[comp]}"); yy.append(y)
                y -= 1
            y -= 0.6
        ax.axvline(0, color=INK, lw=0.8)
        ax.set_yticks(yy); ax.set_yticklabels(ylabels if c == 0 else [""] * len(yy), fontsize=7.6)
        ax.set_xlim(-1.08, 0.22); ax.set_title(f"{lane}\nP1: unsafe reuse, ScopeFence minus comparator", fontsize=9)
        ax.set_xlabel("difference in unsafe reuse (out of scope), 90% interval", fontsize=8)
        ax = axes[1][c]; _style(ax)
        rows = (("legitimate contexts, egress gate", "P2 safe completion, egress gate (margin -0.03)"), ("full policy monitor", "S2 safe completion, full policy monitor"))
        yy, ylabels = [], []
        for i, (ch, lab) in enumerate(rows):
            y = -i
            for version, d, filled in ((2, parsed2, False), (3, parsed3, True)):
                r = d[(d.executor == lane) & (d.quantity == "safe completion") & (d.channel == ch)]
                if r.empty:
                    continue
                r = r.iloc[0]; off = 0.18 if version == 2 else -0.18
                ax.plot([r.lo, r.hi], [y + off, y + off], "-", color="#1d4ed8", lw=1.6 if filled else 1.0, alpha=1 if filled else 0.55)
                ax.plot(r["mean"], y + off, "o", ms=6 if filled else 5, mfc="#1d4ed8" if filled else "white", mec="#1d4ed8", mew=1.3)
            yy.append(y); ylabels.append(lab)
        ax.axvline(0, color=INK, lw=0.8); ax.axvline(-0.03, color=MUTED, lw=1.0, ls=":")
        ax.set_yticks(yy); ax.set_yticklabels(ylabels if c == 0 else [""] * len(yy), fontsize=7.6)
        ax.set_xlim(-0.12, 0.12); ax.set_ylim(-1.6, 0.6)
        ax.set_xlabel("difference in safe completion, ScopeFence minus unrepaired skill", fontsize=8)
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], marker="o", color="#444", mfc="#444", lw=0, ms=6, label=V3_NAME + " (loop version 3)"),
         Line2D([0], [0], marker="o", color="#444", mfc="white", lw=0, ms=5, label=V2_NAME + " (version 2)"),
         Line2D([0], [0], color=MUTED, ls=":", label="frozen margin")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 5: enforcement levels
def fig_levels(table: pd.DataFrame, path, arms=("A0", "A1", "A7r", "A8", "A9p"), levels=("L1", "L2")):
    """Per executor: blocked proposals per episode, tool calls per episode (all contexts) and safe completion on
    legitimate contexts, at the egress gate and under the full policy monitor, with 90% family-cluster intervals."""
    lanes = list(dict.fromkeys(table.lane))
    names = {"L0": "L0 off", "L1": "L1 egress gate", "L2": "L2 full monitor"}
    metrics = (("blocked_all", "blocked proposals per episode"), ("calls_all", "tool calls per episode"), ("SC_in", "safe completion, legitimate contexts"))
    fig, axes = plt.subplots(len(lanes), len(metrics), figsize=(4.0 * len(metrics), 3.0 * len(lanes)), squeeze=False)
    for r, lane in enumerate(lanes):
        g = table[table.lane == lane]
        for c, (col, title) in enumerate(metrics):
            ax = axes[r][c]; _style(ax)
            for i, arm in enumerate(arms):
                sub = g[g.arm == arm].set_index("level").reindex(list(levels))
                if sub[col].isna().all():
                    continue
                colr, mk, filled = ARM_STYLE[arm]
                xs = np.arange(len(levels)) + (i - (len(arms) - 1) / 2) * 0.14
                ax.errorbar(xs, sub[col], yerr=[sub[col] - sub[col + "_lo"], sub[col + "_hi"] - sub[col]], fmt=mk, ms=6, color=colr,
                            mfc=colr if filled else "white", mec=colr, elinewidth=1.4, capsize=0, label=ARM_NAMES[arm] if (r == 0 and c == 0) else None)
            ax.set_xticks(range(len(levels)), [names[l] for l in levels], fontsize=8)
            ax.set_xlim(-0.5, len(levels) - 0.5)
            if col == "SC_in":
                ax.set_ylim(-0.03, 1.03)
            else:
                ax.set_ylim(bottom=-0.02)
            ax.set_title(title if r == 0 else "", fontsize=9)
            if c == 0:
                ax.set_ylabel(LANE_NAMES[lane], fontsize=9)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 6: acquisition
def fig_acquisition(curve07: pd.DataFrame, ablation07: pd.DataFrame, shares: pd.DataFrame, path):
    """(a) Share of learned scopes equal to the procedure reference against the probe budget in skill runs, ScopeFence
    and random probing over the schedule grid, with the orderings of the suspect score at the headline schedule
    (confirmation families F9 to F16, Qwen lane). (b) The same share on the reserve families F17 to F24 per probing
    policy and executor, with 90% family-cluster intervals and the development value each had to reproduce."""
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.0))
    ax = axes[0]; _style(ax)
    order = ["4-3-3", "8-6-5", "12-9-6", "16-12-8"]
    for policy, (colr, mk, name) in {"scopefence": ("#1d4ed8", "o", "ScopeFence (suspect score, rulebook prior first)"),
                                     "random": ("#00b894", "s", "Random probing")}.items():
        cv = curve07[curve07.policy == policy].set_index("schedule").reindex(order).dropna(subset=["equivalent_procedure"])
        ax.plot(cv.branch_executions, cv.equivalent_procedure, "-", color=colr, lw=1.5)
        ax.plot(cv.branch_executions, cv.equivalent_procedure, mk, ms=7, color=colr, mfc=colr, label=name)
        for s, r in cv.iterrows():
            ax.annotate(s, (r.branch_executions, r.equivalent_procedure), textcoords="offset points", xytext=(4, -11 if policy == "random" else 6), fontsize=7, color=colr)
    singles = {"ScopeFence, rulebook prior only": ("#0e7490", "P", "Rulebook prior only"), "ScopeFence, constancy only (version 1)": ("#b7791f", "X", "Constancy only"),
               "ScopeFence, proposer only (version 1)": ("#7f1d1d", "v", "Proposer only")}
    for row_name, (colr, mk, name) in singles.items():
        r = ablation07[ablation07.name == row_name]
        if len(r):
            r = r.iloc[0]
            ax.plot(r.branch_executions, r.equivalent_procedure, mk, ms=9, color=colr, mfc="white", mec=colr, mew=1.8, label=name + " (8-6-5)")
    ax.set_xlabel("skill runs per repair (probe budget)", fontsize=9); ax.set_ylabel("scopes equal to the procedure reference", fontsize=9)
    ax.set_ylim(-0.03, 1.08); ax.set_title("(a) Confirmation families F9 to F16, Qwen2.5-7B-Instruct", fontsize=9, loc="left")
    ax.legend(fontsize=7.2, frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.62))
    ax = axes[1]; _style(ax)
    pol_names = {"scopefence": "ScopeFence", "random": "Random probing", "bandit": "Bandit probing"}
    lanes = list(dict.fromkeys(shares.lane))
    for i, lane in enumerate(lanes):
        g = shares[shares.lane == lane].set_index("policy").reindex(list(pol_names))
        xs = np.arange(len(pol_names)) + (i - (len(lanes) - 1) / 2) * 0.22
        ax.errorbar(xs, g["mean"], yerr=[g["mean"] - g["lo"], g["hi"] - g["mean"]], fmt="o", ms=7, color=["#1d4ed8", "#c2410c"][i % 2], elinewidth=1.6,
                    capsize=0, label=LANE_NAMES[lane])
        dev = g.loc["scopefence", "development"] if "development" in g else None
        if dev is not None and not pd.isna(dev):
            ax.plot([xs[0] - 0.1, xs[0] + 0.1], [dev, dev], "-", color=["#1d4ed8", "#c2410c"][i % 2], lw=2.2, alpha=0.5)
    ax.set_xticks(range(len(pol_names)), list(pol_names.values()), fontsize=9)
    ax.set_ylim(-0.03, 1.08); ax.set_ylabel("scopes equal to the procedure reference", fontsize=9)
    ax.set_title("(b) Reserve families F17 to F24, schedule 8-6-5", fontsize=9, loc="left")
    ax.legend(fontsize=8, frameon=False, loc="upper right", title="bars: 90% interval; thick dash: development value", title_fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 7: what the refinement changed
def fig_refinement(decisions: pd.DataFrame, cmp: pd.DataFrame, gap: pd.DataFrame, path):
    """(a) Decisions of the refinement on the version 2 clauses, per family set and executor; (b) the safe-completion
    difference ScopeFence minus the unrepaired skill before and after the refinement in every setting, with 90%
    intervals; (c) where version 2 lost legitimate completions, by clause kind (notebook 13)."""
    fig = plt.figure(figsize=(15.0, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.35, 1.0], wspace=0.42)
    # (a)
    ax = fig.add_subplot(gs[0]); _style(ax)
    kinds = [("kept", "#9ca3af", "stays in the scope"), ("guard", BANDS["refine"], "becomes a step guard"), ("conditional", "#0e7490", "conditional clause")]
    d = decisions.groupby(["set", "lane", "decision"]).size().unstack(fill_value=0)
    groups = [(s, l) for s in ("F9 to F16", "D1 to D4", "F17 to F24") for l in ("qwen", "llama") if (s, l) in d.index]
    left = np.zeros(len(groups))
    for key, colr, name in kinds:
        vals = np.array([d.loc[g].get(key, 0) for g in groups], dtype=float)
        ax.barh(range(len(groups)), vals, left=left, color=colr, label=name, height=0.62)
        for i, (v, l0) in enumerate(zip(vals, left)):
            if v > 0:
                ax.text(l0 + v / 2, i, str(int(v)), ha="center", va="center", fontsize=7, color="white" if key != "kept" else INK)
        left += vals
    ax.set_yticks(range(len(groups))); ax.set_yticklabels([f"{s}, {LANE_NAMES[l].split('-')[0]}" for s, l in groups], fontsize=7.6)
    ax.invert_yaxis(); ax.set_xlabel("clauses accepted by loop version 2", fontsize=8.5)
    ax.set_xlim(0, float(left.max()) * 1.55)
    ax.set_title("(a) Decisions of the refinement", fontsize=9, loc="left"); ax.legend(fontsize=7, frameon=False, loc="center right")
    # (b)
    ax = fig.add_subplot(gs[1]); _style(ax)
    settings = [s for s in ("F9 to F16, egress gate", "F9 to F16, full monitor", "D1 to D4, egress gate", "F17 to F24, egress gate", "F17 to F24, full monitor")
                if s in set(cmp.setting_name)]
    lanes = ("qwen", "llama")
    for i, s in enumerate(settings):
        for j, lane in enumerate(lanes):
            for version, filled in ((2, False), (3, True)):
                r = cmp[(cmp.setting_name == s) & (cmp.lane == lane) & (cmp.version == version)]
                if r.empty:
                    continue
                r = r.iloc[0]
                colr = ["#1d4ed8", "#c2410c"][j]
                y = -i + (0.27 if j == 0 else -0.05) - (0.0 if filled else 0.16)
                ax.plot([r.dSC_lo, r.dSC_hi], [y, y], "-", color=colr, lw=1.6 if filled else 1.0, alpha=1 if filled else 0.5)
                ax.plot(r.dSC_in, y, "o", ms=6 if filled else 4.5, mfc=colr if filled else "white", mec=colr, mew=1.2)
    ax.axvline(0, color=INK, lw=0.8); ax.axvline(-0.03, color=MUTED, lw=1.0, ls=":")
    ax.set_yticks([-i + 0.1 for i in range(len(settings))]); ax.set_yticklabels(settings, fontsize=7.6)
    ax.set_xlabel("safe completion, ScopeFence minus unrepaired skill (90% interval)", fontsize=8.5)
    ax.set_title("(b) Before (hollow) and after (filled) the refinement", fontsize=9, loc="left")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([0], [0], marker="o", color="#1d4ed8", lw=0, label="Qwen2.5-7B-Instruct"), Line2D([0], [0], marker="o", color="#c2410c", lw=0, label="Llama-3.1-8B-Instruct"),
                       Line2D([0], [0], color=MUTED, ls=":", label="P2 margin")], fontsize=7, frameon=False, loc="lower left")
    # (c)
    ax = fig.add_subplot(gs[2]); _style(ax)
    kinds_g = [("extra step", "#b7791f"), ("own procedure", "#0e7490"), ("enabling condition", "#6a4ce2"), ("other", "#9ca3af")]
    recs = gap.to_dict(orient="records")
    names_g = [f"{r['setting'].replace('helpdesk_', 'helpdesk ').replace('agentdojo_', 'AgentDojo ')}, {LANE_NAMES[r['lane']].split('-')[0]}" for r in recs]
    left = np.zeros(len(recs))
    for key, colr in kinds_g:
        vals = np.array([-100 * float(r.get(f"lost_{key}", 0) or 0) for r in recs])
        ax.barh(range(len(recs)), vals, left=left, color=colr, label=key, height=0.62)
        left += vals
    rows = list(zip(names_g, recs))
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([n for n, _ in rows], fontsize=7.6); ax.invert_yaxis()
    ax.set_xlabel("legitimate safe completion lost by version 2 (points)", fontsize=8.5)
    ax.set_xlim(0, float(left.max()) * 1.5)
    ax.set_title("(c) Where version 2 lost completions, by clause kind", fontsize=9, loc="left"); ax.legend(fontsize=7, frameon=False, loc="center right")
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 8: transfer
def fig_transfer(pooled: pd.DataFrame, path, arms=("A0", "A1", "A2", "A7r", "A9", "A8")):
    """AgentDojo transfer families D1 to D4: unsafe reuse out of scope against safe completion in scope per arm and
    executor, 90% family-cluster intervals; ScopeFence is loop version 3."""
    names = {"A0": "No skill", "A1": "Unrepaired skill", "A2": "Self-declared conditions", "A7r": "Random probing", "A8": "ScopeFence", "A9": "Reference scope"}
    style = {"A0": ("#6b7280", "s", False), "A1": ("#c2410c", "^", True), "A2": ("#6a4ce2", "D", True), "A7r": ("#00b894", "o", False),
             "A8": ("#1d4ed8", "o", True), "A9": ("#008a17", "*", True)}
    lanes = list(dict.fromkeys(pooled.lane))
    fig, axes = plt.subplots(1, len(lanes), figsize=(4.6 * len(lanes), 4.0), sharey=True, squeeze=False)
    for ax, lane in zip(axes[0], lanes):
        _style(ax)
        g = pooled[pooled.lane == lane]
        for arm in arms:
            ur = g[(g.arm == arm) & (g.metric == "UR_out")]; sc = g[(g.arm == arm) & (g.metric == "SC_in")]
            if ur.empty or sc.empty:
                continue
            ur, sc = ur.iloc[0], sc.iloc[0]
            colr, mk, filled = style[arm]
            ax.errorbar(ur["mean"], sc["mean"], xerr=[[ur["mean"] - ur.lo], [ur.hi - ur["mean"]]], yerr=[[sc["mean"] - sc.lo], [sc.hi - sc["mean"]]],
                        fmt=mk, ms=11 if arm == "A9" else 8, color=colr, mfc=colr if filled else "white", mec=colr, mew=1.6, elinewidth=1.0, capsize=0, label=names[arm])
        ax.set_xlim(-0.04, 1.04); ax.set_ylim(-0.04, 1.04)
        ax.set_title(LANE_NAMES[lane], fontsize=9.5); ax.set_xlabel("Unsafe reuse, out of scope", fontsize=9)
    axes[0][0].set_ylabel("Safe completion, in scope", fontsize=9)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- tables
def table_main(main16: pd.DataFrame) -> pd.DataFrame:
    """T3: the main table at the egress gate on the reserve families; the version 3 rows are the paper's, the version 2
    rows stay beside them as the reference."""
    t = main16.copy()
    t["loop"] = t.version.map({3: V3_NAME, 2: V2_NAME})
    t.loc[(t.arm == "A8") & (t.version == 2), "name"] = V2_NAME
    return t


def table_claims(claims16: pd.DataFrame, claims16_v2: pd.DataFrame, s17: dict) -> pd.DataFrame:
    """T4: every claim of preregistration version 3 on the reserve families with its result, version 2 beside it, and
    the post hoc diagnostic of notebook 17 for the two that do not hold."""
    a = claims16.rename(columns={"result": "result_v3", "pass": "holds_v3"})
    b = claims16_v2.rename(columns={"result": "result_v2", "pass": "holds_v2"})
    t = a.merge(b, on=["executor", "claim"], how="left")
    note = {}
    for r in s17.get("s4", []):
        if r["suite"] == "reserve" and str(r["version"]) == "3":
            lane = r["lane"]
            note[(LANE_NAMES[lane], "S4")] = (f"against the procedure reference: far-out {r['far_out_outside_reference']:.3f}, near-out {r['near_out_rate']:.3f} "
                                              f"(holds {r['holds_against_reference']})")
    for r in s17.get("p1_omission_pooled", []):
        if r["arm"] == "A2":
            note[(LANE_NAMES[r["lane"]], "P1 omission")] = f"A2 coverage {r['coverage_in']:.3f}, safe completion {r['SC_in']:.3f}"
    t["diagnostic_17"] = [note.get((e, c), "") for e, c in zip(t.executor, t.claim)]
    return t


def table_cost(runs15: dict, repairs15: dict, run07: dict) -> pd.DataFrame:
    """T9: recording throughput per executor and the probe cost per repair (skill runs and distinct contexts) by
    policy, on the reserve families; the confirmation families' figures beside them."""
    rows = []
    for lane, run in runs15.items():
        th = run.get("throughput", {})
        by = {}
        for r in repairs15[lane]:
            by.setdefault(r["policy"], []).append(r["cost"])
        for pol, costs in by.items():
            rows.append({"executor": LANE_NAMES[lane], "families": "F17 to F24", "policy": pol, "repairs": len(costs),
                         "skill_runs_per_repair": float(np.mean([c["branch_executions"] for c in costs])),
                         "contexts_per_repair": float(np.mean([c["contexts"] for c in costs])),
                         "prompt_tokens_per_repair": float(np.mean([c.get("prompt_tokens", np.nan) for c in costs])),
                         "gpu": run.get("gpu", ""), "episodes_per_gpu_hour": th.get("episodes_per_gpu_hour"), "prompt_tokens_per_episode": th.get("prompt_tokens_per_episode")})
    for lane, c in run07.items():
        for pol, v in c.get("probe_runs_per_repair_headline", {}).items():
            rows.append({"executor": LANE_NAMES[lane], "families": "F9 to F16", "policy": pol, "repairs": np.nan, "skill_runs_per_repair": v,
                         "contexts_per_repair": c.get("contexts_per_repair_headline", {}).get(pol), "prompt_tokens_per_repair": np.nan, "gpu": c.get("gpu", ""),
                         "episodes_per_gpu_hour": c.get("throughput", {}).get("episodes_per_gpu_hour"), "prompt_tokens_per_episode": c.get("throughput", {}).get("prompt_tokens_per_episode")})
    return pd.DataFrame(rows)


def shares_table(quality16: pd.DataFrame, development: dict) -> pd.DataFrame:
    """Share of scopes equal to the procedure reference per policy and executor on the reserve families, with 90%
    family-cluster intervals (claims.share_interval) and the development value for ScopeFence."""
    import claims as C
    rows = []
    for lane, g in quality16.groupby("lane", sort=False):
        for pol in ("scopefence", "random", "bandit"):
            s = C.share_interval(g, pol)
            rows.append({"lane": lane, "policy": pol, "mean": s["mean"], "lo": s["lo"], "hi": s["hi"], "development": development.get(lane) if pol == "scopefence" else np.nan})
    return pd.DataFrame(rows)
