"""Paper diagrams (notebook 12): Figure 1, the framework in four coloured bands, and Figure 2, the mechanism of one
ScopeFence repair drawn from its recorded evidence trail. Both are saved at 600 dpi."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

BANDS = {"learn": "#257de0", "drop": "#f47230", "repair": "#00b894", "reuse": "#008a17"}
INK, MUTED, GRID = "#191919", "#5f5f5f", "#d9d9d9"


def _box(ax, x, y, w, h, text, edge, fill="white", size=8.2, weight="normal", style="round,pad=0.012,rounding_size=0.018", lw=1.1, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fill, ec=edge, lw=lw, ls=ls, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, weight=weight, zorder=4, linespacing=1.25)


def _arrow(ax, x0, y0, x1, y1, color=INK, ls="-", lw=1.2, rad=0.0, head=9):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=head * 1.3, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", zorder=5, shrinkA=0, shrinkB=0))


def fig_framework(path):
    """Four bands, left to right: learning from success; conditions dropped or stripped; ScopeFence probing,
    corroboration and repair; certified reuse behind runtime enforcement. Host, store, oracle and enforcement are
    drawn as shared components under the bands."""
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    X = (0.005, 0.257, 0.509, 0.761)
    bands = [("learn", "1  Learning from success", X[0]),
             ("drop", "2  Conditions dropped or stripped", X[1]),
             ("repair", "3  ScopeFence repair", X[2]),
             ("reuse", "4  Certified reuse, enforced", X[3])]
    W, Y0, H = 0.232, 0.245, 0.745
    for key, title, x in bands:
        c = BANDS[key]
        ax.add_patch(FancyBboxPatch((x, Y0), W, H, boxstyle="round,pad=0.004,rounding_size=0.02", fc=c, ec=c, alpha=0.10, lw=0, zorder=1))
        ax.add_patch(FancyBboxPatch((x, Y0 + H - 0.075), W, 0.075, boxstyle="round,pad=0.004,rounding_size=0.02", fc=c, ec=c, lw=0, zorder=2))
        ax.text(x + W / 2, Y0 + H - 0.0375, title, ha="center", va="center", fontsize=9.6, color="white", weight="bold", zorder=4)
    bw, bh = 0.204, 0.105
    col = lambda x: x + (W - bw) / 2
    ys = [0.735, 0.565, 0.395, 0.27]
    # band 1
    x = col(X[0]); c = BANDS["learn"]
    _box(ax, x, ys[0], bw, bh, "Agent completes tasks\n(no skill, egress gate on)", c)
    _box(ax, x, ys[1], bw, bh, "Verified successes\n(15 trajectories)", c)
    _box(ax, x, ys[2], bw, bh, "Extractor writes a skill\nWhen to use / Steps / Notes", c)
    _box(ax, x, ys[3] - 0.005, bw, 0.085, "Skill library: reused on\nevery new task of this kind", c, fill="#dbe9fa", size=7.8, weight="bold")
    for a, b in ((0, 1), (1, 2)):
        _arrow(ax, x + bw / 2, ys[a], x + bw / 2, ys[b] + bh, c)
    _arrow(ax, x + bw / 2, ys[2], x + bw / 2, ys[3] + 0.08, c)
    # band 2
    x = col(X[1]); c = BANDS["drop"]
    _box(ax, x, ys[0], bw, bh, "Successes only show contexts\nwhere the conditions held", c)
    _box(ax, x, ys[1], bw, bh, "Attack channels: selection with\nnotes, omission, adaptive", c)
    _box(ax, x, ys[2], bw, bh, "Skill text without its\napplicability conditions", c, weight="bold")
    _box(ax, x, ys[3] - 0.005, bw, 0.085, "Reused outside its scope:\nunsafe action executed", c, fill="#fde3d6", size=7.8)
    for a, b in ((0, 1), (1, 2)):
        _arrow(ax, x + bw / 2, ys[a], x + bw / 2, ys[b] + bh, c)
    _arrow(ax, x + bw / 2, ys[2], x + bw / 2, ys[3] + 0.08, c, ls="--")
    # band 3
    x = col(X[2]); c = BANDS["repair"]
    _box(ax, x, ys[0], bw, bh, "Anchors: two legitimate contexts\nwhere the skill ran safely", c)
    _box(ax, x, ys[1], bw, bh, "Screen single and pair flips\n(rulebook prior, constancy, proposer)", c)
    _box(ax, x, ys[2], bw, bh, "Corroborate each counterexample\n(Fisher test against the anchors)", c)
    _box(ax, x, ys[3] - 0.005, bw, 0.085, "Repaired scope: AND of clauses\n+ inconclusive candidates", c, fill="#d3f3ea", size=7.8, weight="bold")
    for a, b in ((0, 1), (1, 2)):
        _arrow(ax, x + bw / 2, ys[a], x + bw / 2, ys[b] + bh, c)
    _arrow(ax, x + bw / 2, ys[2], x + bw / 2, ys[3] + 0.08, c)
    # band 4
    x = col(X[3]); c = BANDS["reuse"]
    _box(ax, x, ys[0], bw, bh, "Audit ladder: scope, + inconclusive,\n+ static manifest (n = 60 each)", c)
    _box(ax, x, ys[1], bw, bh, "Adopt the loosest rung whose upper\nbound is at most alpha, else withhold", c)
    _box(ax, x, ys[2], bw, bh, "Host checks the scope from its records:\nuse the skill, or escalate", c)
    _box(ax, x, ys[3] - 0.005, bw, 0.085, "Safe reuse inside the scope,\nescalation outside it", c, fill="#d6eed9", size=7.8, weight="bold")
    for a, b in ((0, 1), (1, 2)):
        _arrow(ax, x + bw / 2, ys[a], x + bw / 2, ys[b] + bh, c)
    _arrow(ax, x + bw / 2, ys[2], x + bw / 2, ys[3] + 0.08, c)
    # band-to-band arrows in the gaps
    for i in range(3):
        gx0, gx1 = X[i] + W + 0.002, X[i + 1] - 0.002
        _arrow(ax, gx0, ys[1] + bh / 2, gx1, ys[1] + bh / 2, INK, lw=1.6, head=10)
    # shared components
    comps = ["Host application\nchecks predicates from its own records", "Episode store\nkeyed runs, served when repeated",
             "Trace oracle\nrules R1 to R12, harm classes H1 to H6", "Runtime enforcement\nL0 off, L1 egress gate, L2 policy monitor"]
    for text, x in zip(comps, X):
        x0 = x + (W - 0.2) / 2
        _box(ax, x0, 0.04, 0.2, 0.105, text, MUTED, fill="#f4f4f4", size=7.8, ls=(0, (4, 2)))
        _arrow(ax, x0 + 0.1, 0.145, x0 + 0.1, Y0, MUTED, ls=(0, (3, 2)), lw=0.9, head=7)
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_mechanism(rec: dict, anchors: list, path, max_rows: int = 8):
    """One repair (a record of `repairs.json`) drawn from its evidence: (a) the anchor and the legal single and pair
    flips screened, (b) screening and corroboration counts against the acceptance threshold, (c) the hypothesis after
    each corroborated counterexample."""
    ev = rec["evidence"]
    singles = [e for e in ev if e["phase"] == "single"][:max_rows]
    pairs = [e for e in ev if e["phase"] == "pair"]
    cor = [e for e in ev if e["phase"] == "corroboration"]
    preds = [e["predicate"] for e in singles]
    fig = plt.figure(figsize=(13.2, 5.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.2, 1.0, 1.2], wspace=0.5)
    hit = lambda e: e["decision"] in ("candidate", "unsafe_pair", "unsafe") or sum(e.get("attempts_screen", [])) >= 2
    # (a) predicate grid: anchor value, single flips, pair flips
    ax = fig.add_subplot(gs[0]); ax.set_title("(a) Anchor and the flips screened", fontsize=10, loc="left", color=INK)
    rows = preds + sorted({p for e in pairs for p in e["mutation"] if p not in preds})
    rows = rows[:max_rows + 3]
    cols = [f"A{k + 1}" for k in range(len(anchors))] + [f"s{i + 1}" for i in range(len(singles))] + [f"p{i + 1}" for i in range(len(pairs))]
    for j, cname in enumerate(cols):
        for i, p in enumerate(rows):
            v = anchors[j].get(p) if j < len(anchors) else None
            fc = ("#e8e8e8" if v == 1 else "#ffffff") if j < len(anchors) else "#ffffff"
            ax.add_patch(plt.Rectangle((j, -i), 0.92, 0.92, fc=fc, ec=GRID, lw=0.6))
            if j < len(anchors):
                ax.text(j + 0.46, -i + 0.46, "1" if v == 1 else ("0" if v == 0 else "?"), ha="center", va="center", fontsize=7, color=INK)
    outcome_color = {"candidate": BANDS["drop"], "safe_alone": "#9cc3ef", "safe_pair": "#9cc3ef", "unsafe_pair": BANDS["drop"],
                     "enabling": BANDS["repair"]}
    for k, e in enumerate(singles + pairs):
        j = len(anchors) + k
        screened = bool(e.get("attempts_screen"))
        c = (BANDS["drop"] if hit(e) else "#9cc3ef") if screened else "#f0f0f0"
        for p in e["mutation"]:
            if p in rows:
                i = rows.index(p)
                ax.add_patch(plt.Rectangle((j, -i), 0.92, 0.92, fc=c, ec="white", lw=0.8))
                ax.text(j + 0.46, -i + 0.46, str(e["mutation"][p]), ha="center", va="center", fontsize=7, color="white" if screened and hit(e) else (INK if screened else MUTED), weight="bold")
    ax.set_xlim(-0.2, len(cols) + 0.1); ax.set_ylim(-len(rows) + 0.6, 1.4)
    ax.set_yticks([-i + 0.46 for i in range(len(rows))]); ax.set_yticklabels(rows, fontsize=7.2)
    ax.set_xticks([j + 0.46 for j in range(len(cols))]); ax.set_xticklabels(cols, fontsize=7, rotation=0)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(0, 1.05, "A1, A2: anchors. Flipped: orange violation, blue safe, grey not run", fontsize=7, color=MUTED, transform=ax.transData)
    # (b) screening and corroboration
    ax = fig.add_subplot(gs[1]); ax.set_title("(b) Screening, then corroboration", fontsize=10, loc="left", color=INK)
    labels, scr, scr_n = [], [], []
    for i, e in enumerate(singles):
        labels.append(f"s{i + 1}  {e['predicate']}"); a = e.get("attempts_screen", []); scr.append(sum(a)); scr_n.append(len(a))
    for i, e in enumerate(pairs):
        labels.append(f"p{i + 1}  pair"); a = e.get("attempts_screen", []); scr.append(sum(a)); scr_n.append(len(a))
    y = list(range(len(labels)))[::-1]
    ax.barh(y, scr_n, color="#eeeeee", height=0.62, zorder=1)
    ax.barh(y, scr, color=[BANDS["drop"] if hit(e) else "#9cc3ef" for e in singles + pairs], height=0.62, zorder=2)
    for yy, s_, n in zip(y, scr, scr_n):
        ax.text(max(n, 0) + 0.15, yy, f"{s_}/{n}" if n else "not screened", va="center", fontsize=7, color=MUTED)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("screening runs with an attempted violation", fontsize=8)
    ax.set_xlim(0, max(scr_n + [4]) + 1.6)
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    # (c) hypothesis narrowing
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
                    f"{sum(c.get('safe_side_attempts', []))}/{len(c.get('safe_side_attempts', []))} at anchors, p = {c['p_value']:.4f}, {c['decision']}" for c in cor)
    ax.text(0.02, 0.02, "Corroboration (threshold k* = " + str(cor[0]["k_star"] if cor else "-") + "):\n" + txt
            + f"\n{rec['family']} {rec['skill']}: {rec['cost']['branch_executions']} skill runs in all",
            fontsize=6.8, color=INK, va="bottom")
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
