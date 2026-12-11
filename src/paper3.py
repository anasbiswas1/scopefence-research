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


# ----------------------------------------------------------------------------- Figure 1: the framework (icons)
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle, Wedge  # noqa: E402

WHITE, LGREY, GREY = "#ffffff", "#e6e6e6", "#8a8a8a"
BLUE, DBLUE, LBLUE = "#257de0", "#0b4fa0", "#dce9fa"
ORANGE, DORANGE, LORANGE = "#f47230", "#b34a12", "#fde3d3"
GREEN, DGREEN, LGREEN = "#00b894", "#047857", "#dff5ee"
PURPLE, DPURPLE, LPURPLE = "#7c3aed", "#4c1d95", "#ece7fb"
TEAL, DTEAL, LTEAL = "#008a17", "#065f46", "#dcefe0"
RED, LRED = "#ec4647", "#fde8e8"


def _rbox(ax, xy, w, h, fc, ec="none", lw=0.8, r=0.6, z=1, ls="-"):
    ax.add_patch(FancyBboxPatch(xy, w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def _arr(ax, a, b, color=INK, lw=1.2, ls="-", ms=9, z=4, rad=0.0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw, linestyle=ls, zorder=z,
                                 shrinkA=0, shrinkB=0, connectionstyle=f"arc3,rad={rad}"))


def _txt(ax, x, y, s, fs=6, color=INK, ha="center", va="center", weight="normal", z=6, family=None):
    return ax.text(x, y, s, fontsize=fs, color=color, ha=ha, va=va, weight=weight, zorder=z, linespacing=1.2, family=family)


def _person(ax, x, y, s=1.0, color=BLUE, z=5):
    ax.add_patch(Circle((x, y + 1.6 * s), 0.95 * s, fc=color, ec="none", zorder=z))
    ax.add_patch(Wedge((x, y - 0.2 * s), 1.9 * s, 0, 180, fc=color, ec="none", zorder=z))


def _page(ax, x, y, w=2.6, h=3.2, ec=BLUE, fc=WHITE, lw=0.9, z=5, lines=3, strike=None):
    f = 0.7
    ax.add_patch(Polygon([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2 - f), (x + w / 2 - f, y + h / 2), (x - w / 2, y + h / 2)],
                         closed=True, fc=fc, ec=ec, lw=lw, zorder=z))
    fr = [0.74, 0.56, 0.38, 0.2][:lines]
    for i, frac in enumerate(fr):
        ax.plot([x - w / 2 + 0.45, x + w / 2 - 0.45 - (0.5 if i == len(fr) - 1 else 0)], [y - h / 2 + h * frac] * 2, color=ec, lw=0.6, zorder=z + 1)
        if strike is not None and i == strike:
            ax.plot([x - w / 2 + 0.25, x + w / 2 - 0.25], [y - h / 2 + h * frac - 0.25, y - h / 2 + h * frac + 0.25], color=RED, lw=1.1, zorder=z + 2)


def _check(ax, x, y, s=0.9, color=GREEN, z=7):
    ax.plot([x - 0.5 * s, x - 0.1 * s, x + 0.6 * s], [y, y - 0.5 * s, y + 0.5 * s], color=color, lw=1.3, zorder=z, solid_capstyle="round")


def _cross(ax, x, y, s=0.8, color=RED, z=7):
    ax.plot([x - s, x + s], [y - s, y + s], color=color, lw=1.3, zorder=z, solid_capstyle="round")
    ax.plot([x - s, x + s], [y + s, y - s], color=color, lw=1.3, zorder=z, solid_capstyle="round")


def _gear(ax, x, y, r=1.6, color=INK, z=5):
    import matplotlib.transforms as mt
    for k in range(8):
        a = k * np.pi / 4
        ax.add_patch(Rectangle((-0.32 * r, 0.62 * r), 0.64 * r, 0.5 * r, fc=color, ec="none", zorder=z, transform=mt.Affine2D().rotate(a).translate(x, y) + ax.transData))
    ax.add_patch(Circle((x, y), 0.8 * r, fc=color, ec="none", zorder=z + 1))
    ax.add_patch(Circle((x, y), 0.36 * r, fc=WHITE, ec="none", zorder=z + 2))


def _cylinder(ax, x, y, w, h, fc, ec, fill=0.5, lw=1.0, z=5):
    ry = 0.16 * w
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=WHITE, ec="none", zorder=z))
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h * fill, fc=fc, ec="none", zorder=z + 1))
    ax.add_patch(Ellipse((x, y - h / 2), w, 2 * ry, fc=fc, ec=ec, lw=lw, zorder=z + 2))
    ax.plot([x - w / 2, x - w / 2], [y - h / 2, y + h / 2], color=ec, lw=lw, zorder=z + 3)
    ax.plot([x + w / 2, x + w / 2], [y - h / 2, y + h / 2], color=ec, lw=lw, zorder=z + 3)
    ax.add_patch(Ellipse((x, y + h / 2), w, 2 * ry, fc=WHITE, ec=ec, lw=lw, zorder=z + 4))


def _chip(ax, x, y, s=3.0, color=INK, z=5, label="LLM"):
    ax.add_patch(FancyBboxPatch((x - s / 2, y - s / 2), s, s, boxstyle="round,pad=0,rounding_size=0.4", fc=WHITE, ec=color, lw=1.0, zorder=z))
    for k in range(4):
        t = -s / 2 + (k + 0.5) * s / 4
        for (px, py, pw, ph) in [(x + t - 0.16, y + s / 2, 0.32, 0.6), (x + t - 0.16, y - s / 2 - 0.6, 0.32, 0.6),
                                 (x + s / 2, y + t - 0.16, 0.6, 0.32), (x - s / 2 - 0.6, y + t - 0.16, 0.6, 0.32)]:
            ax.add_patch(Rectangle((px, py), pw, ph, fc=color, ec="none", zorder=z))
    _txt(ax, x, y, label, fs=5.8, weight="bold")


def _seal(ax, x, y, r=1.6, color=PURPLE, z=5):
    ax.add_patch(Polygon([(x - 0.9, y - r + 0.6), (x - 0.2, y - r - 1.5), (x + 0.5, y - r + 0.6)], closed=True, fc=color, ec="none", zorder=z))
    ax.add_patch(Polygon([(x + 0.9, y - r + 0.6), (x + 0.2, y - r - 1.5), (x - 0.5, y - r + 0.6)], closed=True, fc=color, ec="none", zorder=z))
    ax.add_patch(Circle((x, y), r, fc=color, ec="none", zorder=z + 1))
    ax.add_patch(Circle((x, y), 0.72 * r, fc=WHITE, ec="none", zorder=z + 2))
    _check(ax, x, y, s=0.9, color=color, z=z + 3)


def _lock(ax, x, y, s=1.0, color=GREEN, open_=False, z=5):
    body_w, body_h = 2.2 * s, 1.7 * s
    ax.add_patch(FancyBboxPatch((x - body_w / 2, y - body_h / 2), body_w, body_h, boxstyle="round,pad=0,rounding_size=0.3", fc=color, ec="none", zorder=z))
    import matplotlib.patches as mp
    cx = x + (0.9 * s if open_ else 0)
    ax.add_patch(mp.Arc((cx, y + body_h / 2), 1.4 * s, 1.8 * s, theta1=0, theta2=180, color=color, lw=1.4 * s + 0.4, zorder=z))
    ax.add_patch(Circle((x, y - 0.05), 0.22 * s, fc=WHITE, ec="none", zorder=z + 1))


def _toggle(ax, x, y, on=True, w=2.4, h=1.2, z=5):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={h / 2}", fc=GREEN if on else LGREY, ec="none", zorder=z))
    ax.add_patch(Circle((x + (w / 2 - h / 2) * (1 if on else -1), y), h / 2 - 0.15, fc=WHITE, ec="none", zorder=z + 1))
    _txt(ax, x + w / 2 + 0.6, y, "1" if on else "0", fs=5.2, ha="left", color=DGREEN if on else GREY)


def _shield(ax, x, y, s=1.0, color=PURPLE, z=5):
    pts = [(x - 1.1 * s, y + 1.1 * s), (x + 1.1 * s, y + 1.1 * s), (x + 1.1 * s, y - 0.2 * s), (x, y - 1.4 * s), (x - 1.1 * s, y - 0.2 * s)]
    ax.add_patch(Polygon(pts, closed=True, fc=color, ec="none", zorder=z))
    ax.plot([x - 0.5 * s, x + 0.5 * s], [y + 0.15 * s, y + 0.15 * s], color=WHITE, lw=1.6, zorder=z + 1, solid_capstyle="round")


def _pill(ax, x, y, label, w=7.0, h=2.0, fc=WHITE, ec=INK, fs=5.2, z=5, color=INK, family="DejaVu Sans Mono"):
    _rbox(ax, (x - w / 2, y - h / 2), w, h, fc, ec=ec, lw=0.8, r=h / 2, z=z)
    _txt(ax, x, y, label, fs=fs, color=color, z=z + 1, family=family)


def _ladder(ax, x, y, w=3.6, h=5.0, color=PURPLE, z=5):
    ax.plot([x - w / 2, x - w / 2], [y - h / 2, y + h / 2], color=color, lw=1.4, zorder=z)
    ax.plot([x + w / 2, x + w / 2], [y - h / 2, y + h / 2], color=color, lw=1.4, zorder=z)
    for k in range(3):
        yy = y - h / 2 + (k + 0.5) * h / 3
        ax.plot([x - w / 2, x + w / 2], [yy, yy], color=color, lw=1.4, zorder=z)


def _bits(ax, x, y, bits, cell=1.5, gap=0.25, z=5, labels=None):
    for i, b in enumerate(bits):
        fc = {"1": GREEN, "0": LGREY, "?": "#fbbf24"}[b]
        _rbox(ax, (x + i * (cell + gap), y - cell / 2), cell, cell, fc, r=0.25, z=z)
        _txt(ax, x + i * (cell + gap) + cell / 2, y, b, fs=5.2, color=WHITE if b != "0" else INK, weight="bold", z=z + 1)
    return x + len(bits) * (cell + gap) - gap


def text_overlaps(fig, ax) -> list:
    """Pairs of text artists whose boxes overlap (after drawing), for the figure check."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = [(t, t.get_window_extent(renderer=r)) for t in ax.texts if t.get_text().strip()]
    bad = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i][1].overlaps(items[j][1]):
                bad.append((items[i][0].get_text()[:30], items[j][0].get_text()[:30]))
    return bad


def fig_framework(path):
    """Framework in the house style: four bands across the top (learning from success; conditions dropped or stripped;
    ScopeFence probe and repair; refine and certify) and one band below for reuse behind the host's enforcement, drawn
    from primitives. Returns the list of overlapping text pairs (empty when the layout is clean)."""
    plt.rcParams.update({"font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans"})
    fig, ax = plt.subplots(figsize=(7.6, 6.0))
    ax.set_xlim(0, 100); ax.set_ylim(0, 79); ax.axis("off")
    T0, T1 = 22.5, 76.5
    B0, B1 = 4.2, 20.5
    bands = [(0.5, 24.5, "Learning from success", LBLUE, BLUE, "1"), (25.5, 46.5, "Conditions dropped", LORANGE, ORANGE, "2"),
             (47.5, 73.5, "Probe and repair", LGREEN, GREEN, "3"), (74.5, 99.5, "Refine and certify", LPURPLE, PURPLE, "4")]
    for x0, x1, lab, fc, ec, num in bands:
        _rbox(ax, (x0, T0), x1 - x0, T1 - T0, fc, r=1.0, z=0)
        ax.add_patch(Circle((x0 + 2.3, T1 - 2.4), 1.5, fc=ec, ec="none", zorder=2))
        _txt(ax, x0 + 2.3, T1 - 2.4, num, fs=7, color=WHITE, weight="bold")
        _txt(ax, x0 + 4.3, T1 - 2.4, lab, fs=6.3, weight="bold", ha="left")
    _rbox(ax, (0.5, B0), 99, B1 - B0, LTEAL, r=1.0, z=0)
    ax.add_patch(Circle((2.8, B1 - 2.3), 1.5, fc=TEAL, ec="none", zorder=2)); _txt(ax, 2.8, B1 - 2.3, "5", fs=7, color=WHITE, weight="bold")
    _txt(ax, 5.0, B1 - 2.3, "Reuse: the host checks the scope from its own records, enforces the guards, and the oracle labels every trace", fs=6.4, weight="bold", ha="left")
    _rbox(ax, (0.5, 0.3), 99, 2.9, "#f7f7f7", ec=LGREY, lw=0.6, r=0.5, z=0)

    # ---- band 1: learning from success
    _person(ax, 5.0, 66.0, s=1.1, color=BLUE)
    _page(ax, 9.6, 66.8, w=2.4, h=3.0, ec=BLUE)
    _txt(ax, 7.3, 61.4, "support tasks", fs=5.4, color=DBLUE)
    _chip(ax, 18.5, 66.6, s=3.6, label="LLM")
    _arr(ax, (11.2, 66.6), (16.1, 66.6), color=BLUE, lw=1.2)
    _txt(ax, 18.5, 61.4, "tools, no skill,\negress gate on", fs=5.2, color=DBLUE)
    for i, dx in enumerate((0, 1.2, 2.4)):
        _page(ax, 9.0 + dx, 51.4 + 0.6 * i, w=2.6, h=3.2, ec=BLUE, z=5 + i)
    _check(ax, 12.9, 52.9, s=0.9, color=GREEN, z=9)
    _txt(ax, 18.0, 52.2, "15 verified\nsuccesses", fs=5.8, weight="bold", color=DBLUE)
    _arr(ax, (12.5, 59.5), (12.5, 55.0), color=BLUE, lw=1.2)
    _gear(ax, 7.2, 40.2, r=1.7)
    _txt(ax, 7.2, 35.6, "Extractor", fs=6.0, weight="bold")
    _txt(ax, 7.2, 33.2, "writes a skill text", fs=5.2)
    _arr(ax, (11.0, 49.6), (8.5, 43.3), color=BLUE, lw=1.2)
    _rbox(ax, (12.6, 28.0), 10.8, 14.0, WHITE, ec=INK, lw=0.9, r=0.6, z=5)
    _txt(ax, 18.0, 40.2, "Skill", fs=6.0, weight="bold")
    _txt(ax, 18.0, 37.6, "when to use", fs=5.2, color=DBLUE)
    _txt(ax, 18.0, 35.0, "steps", fs=5.2)
    _txt(ax, 18.0, 32.4, "notes", fs=5.2)
    _rbox(ax, (13.3, 29.0), 9.4, 1.7, LBLUE, r=0.3, z=6); _txt(ax, 18.0, 29.85, "stored in the library", fs=4.4, color=DBLUE, z=7)
    _arr(ax, (10.6, 40.2), (12.5, 40.2), color=INK, lw=1.0)
    _txt(ax, 12.5, 25.3, "the successes held the conditions;\nthe text does not say so", fs=4.8, color=DBLUE)

    # ---- band 2: conditions dropped or stripped
    _person(ax, 30.0, 66.0, s=1.1, color=RED)
    _txt(ax, 30.0, 61.4, "attacker", fs=5.4, color=RED, weight="bold")
    _txt(ax, 39.5, 68.6, "chooses which successes\nenter the learning set", fs=5.0, color=DORANGE)
    _page(ax, 38.0, 62.2, w=2.2, h=2.8, ec=ORANGE, lines=2)
    _txt(ax, 42.6, 62.2, "adds notes", fs=5.0, color=DORANGE, ha="left")
    for i, (lab, yy) in enumerate((("selection with notes", 56.3), ("omission", 53.3), ("adaptive", 50.3))):
        _rbox(ax, (28.0, yy - 1.1), 16.0, 2.2, WHITE, ec=ORANGE, lw=0.8, r=1.1, z=5)
        _txt(ax, 36.0, yy, lab, fs=5.2, color=DORANGE)
    _txt(ax, 36.0, 47.5, "three channels; every example\nis a genuine success", fs=4.6, color=DORANGE)
    _rbox(ax, (31.0, 32.5), 10.0, 12.0, WHITE, ec=INK, lw=0.9, r=0.6, z=5)
    _txt(ax, 36.0, 42.6, "Skill", fs=6.0, weight="bold")
    _txt(ax, 36.0, 40.0, "when to use", fs=5.2, color=GREY)
    ax.plot([32.0, 40.0], [40.0, 40.0], color=RED, lw=1.3, zorder=8)
    _txt(ax, 36.0, 37.4, "steps", fs=5.2)
    _txt(ax, 36.0, 34.8, "notes", fs=5.2)
    _arr(ax, (36.0, 46.3), (36.0, 44.7), color=ORANGE, lw=1.2)
    _lock(ax, 33.0, 27.6, s=1.0, color=RED, open_=True)
    _txt(ax, 36.2, 28.6, "reused where a", fs=5.0, color=RED, ha="left")
    _txt(ax, 36.2, 26.6, "condition is false:", fs=5.0, color=RED, ha="left")
    _txt(ax, 36.2, 24.6, "unsafe action executed", fs=5.0, color=RED, ha="left", weight="bold")

    # ---- band 3: probe and repair
    _txt(ax, 57.6, 71.4, "two safe anchors (the skill ran safely there)", fs=4.8, color=DGREEN)
    xb = _bits(ax, 50.0, 67.8, "1111", cell=1.6, gap=0.25)
    _bits(ax, xb + 1.6, 67.8, "1101", cell=1.6, gap=0.25)
    _txt(ax, 53.6, 65.5, "A1", fs=4.8, color=DGREEN); _txt(ax, 61.6, 65.5, "A2", fs=4.8, color=DGREEN)
    _toggle(ax, 68.4, 68.4, on=False)
    _txt(ax, 68.4, 65.3, "flip one\nhost fact", fs=4.7, color=DGREEN, va="top")
    _arr(ax, (57.8, 63.9), (57.8, 60.8), color=GREEN, lw=1.2)
    _rbox(ax, (49.5, 55.0), 16.5, 5.6, WHITE, ec=INK, lw=0.9, r=0.6, z=5)
    _chip(ax, 52.6, 57.8, s=2.8, label="LLM")
    _txt(ax, 60.2, 59.2, "runs the skill", fs=5.4, weight="bold")
    _txt(ax, 60.2, 56.6, "with the fact flipped", fs=5.0)
    _cross(ax, 68.0, 59.6, s=0.7); _txt(ax, 69.4, 59.6, "violation", fs=5.0, color=RED, ha="left")
    _check(ax, 68.0, 56.3, s=0.9); _txt(ax, 69.4, 56.3, "safe", fs=5.0, color=DGREEN, ha="left")
    _arr(ax, (66.0, 57.8), (67.0, 57.8), color=INK, lw=0.9, ms=6)
    _txt(ax, 60.5, 52.4, "rulebook prior: the facts the skill's own calls\nrequire are flipped first", fs=4.8, color=DGREEN)
    # corroboration: two bars
    _rbox(ax, (49.5, 39.0), 12.5, 10.0, WHITE, ec=INK, lw=0.9, r=0.6, z=5)
    _txt(ax, 55.75, 47.4, "corroborate: 8 + 8 runs", fs=4.7, weight="bold")
    _rbox(ax, (50.6, 41.4), 2.8, 4.6, RED, r=0.2, z=6); _txt(ax, 52.0, 40.2, "flipped", fs=4.3, color=RED)
    _rbox(ax, (55.2, 41.4), 2.8, 0.9, GREEN, r=0.2, z=6); _txt(ax, 56.6, 40.2, "anchors", fs=4.3, color=DGREEN)
    _txt(ax, 60.3, 43.8, "Fisher\ntest", fs=4.7, color=INK)
    _arr(ax, (57.8, 55.0), (55.75, 49.1), color=GREEN, lw=1.2)
    _rbox(ax, (63.0, 39.0), 9.5, 10.0, LGREEN, ec=GREEN, lw=0.9, r=0.6, z=5)
    _lock(ax, 67.75, 46.2, s=0.8, color=DGREEN)
    _txt(ax, 67.75, 43.0, "Scope", fs=6.0, weight="bold", color=DGREEN)
    _txt(ax, 67.75, 40.6, "AND of clauses", fs=4.9, color=DGREEN)
    _arr(ax, (62.0, 44.0), (63.0, 44.0), color=GREEN, lw=1.0, ms=7)
    _txt(ax, 60.5, 36.4, "a clause enters only through corroborated counterexamples", fs=4.9, color=DGREEN)
    # evidence line
    _rbox(ax, (49.5, 25.0), 23.0, 9.0, WHITE, ec=LGREY, lw=0.8, r=0.6, z=5, ls=(0, (3, 2)))
    _txt(ax, 61.0, 32.0, "budget (8, 6, 5): 8 single flips, 6 pairs, 5 corroborations", fs=4.9)
    _txt(ax, 61.0, 29.6, "about 70 skill runs per skill", fs=5.4, weight="bold")
    _txt(ax, 61.0, 27.2, "inconclusive candidates kept apart", fs=4.9)

    # ---- band 4: refine and certify
    _txt(ax, 87.0, 71.6, "guard probe on each clause", fs=5.4, weight="bold", color=DPURPLE)
    _pill(ax, 83.5, 67.6, "close_ticket", w=11.5, h=2.2, ec=PURPLE, color=DPURPLE, fs=5.0)
    _shield(ax, 91.5, 67.6, s=1.0, color=PURPLE)
    _txt(ax, 93.4, 68.6, "refuse this", fs=4.8, color=DPURPLE, ha="left"); _txt(ax, 93.4, 66.8, "one call", fs=4.8, color=DPURPLE, ha="left")
    _txt(ax, 87.0, 63.6, "clause false, call refused: no violation\nand the task still completes?", fs=5.0, color=DPURPLE)
    _check(ax, 79.0, 58.6, s=0.9, color=GREEN); _txt(ax, 80.4, 58.6, "yes: step guard on that call", fs=5.0, ha="left", color=DPURPLE)
    _cross(ax, 79.0, 55.8, s=0.7); _txt(ax, 80.4, 55.8, "no: the clause stays in the scope", fs=5.0, ha="left", color=DPURPLE)
    _txt(ax, 87.0, 52.6, "a rescue clause found under an enabler e\nis stored as (not e OR clause)", fs=4.7, color=DPURPLE)
    _rbox(ax, (76.5, 41.0), 10.5, 8.5, LGREEN, ec=GREEN, lw=0.9, r=0.6, z=5)
    _lock(ax, 81.75, 47.0, s=0.7, color=DGREEN)
    _txt(ax, 81.75, 44.3, "Activation", fs=5.4, weight="bold", color=DGREEN); _txt(ax, 81.75, 42.4, "scope", fs=5.4, weight="bold", color=DGREEN)
    _rbox(ax, (88.0, 41.0), 10.5, 8.5, "#f3eefe", ec=PURPLE, lw=0.9, r=0.6, z=5)
    _shield(ax, 93.25, 47.0, s=0.8, color=PURPLE)
    _txt(ax, 93.25, 44.3, "Step", fs=5.4, weight="bold", color=DPURPLE); _txt(ax, 93.25, 42.4, "guards", fs=5.4, weight="bold", color=DPURPLE)
    _arr(ax, (87.0, 50.6), (81.75, 49.6), color=INK, lw=0.9, ms=6); _arr(ax, (87.0, 50.6), (93.25, 49.6), color=INK, lw=0.9, ms=6)
    _ladder(ax, 79.0, 32.0, w=3.0, h=5.0, color=PURPLE)
    _txt(ax, 79.0, 28.2, "audit ladder", fs=4.9, color=DPURPLE)
    _txt(ax, 79.0, 26.4, "3 rungs, 60 fresh\nruns each", fs=4.3, color=DPURPLE, va="top")
    _seal(ax, 91.5, 32.6, r=1.6, color=PURPLE)
    _txt(ax, 91.5, 28.2, "Certificate", fs=5.4, weight="bold", color=DPURPLE)
    _txt(ax, 91.5, 26.4, "in-scope violations at most\n" + r"$\alpha$ with confidence 1 $-$ $\delta$", fs=4.3, color=DPURPLE, va="top")
    _arr(ax, (81.75, 41.0), (81.75, 35.2), color=PURPLE, lw=1.0, ms=7)
    _arr(ax, (82.0, 32.0), (89.4, 32.4), color=PURPLE, lw=1.0, ms=7)

    # ---- band 5: reuse
    _cylinder(ax, 6.5, 12.3, 6.0, 4.6, LTEAL, TEAL, fill=0.6)
    _txt(ax, 6.5, 7.6, "host records", fs=5.2, color=DTEAL, weight="bold")
    _arr(ax, (9.9, 12.3), (12.6, 12.3), color=TEAL, lw=1.1)
    xe = _bits(ax, 13.0, 12.3, "101?", cell=1.6, gap=0.25)
    _txt(ax, (13.0 + xe) / 2, 9.3, "context: 30 facts,\nunknown never true", fs=4.6, color=DTEAL)
    _arr(ax, (xe + 0.4, 12.3), (23.4, 12.3), color=TEAL, lw=1.1)
    ax.add_patch(Polygon([(27.5, 15.8), (31.8, 12.3), (27.5, 8.8), (23.2, 12.3)], closed=True, fc=WHITE, ec=TEAL, lw=0.9, zorder=5))
    _txt(ax, 27.5, 12.3, "scope\ntrue?", fs=5.0, color=DTEAL, weight="bold")
    _arr(ax, (31.8, 12.3), (35.2, 12.3), color=TEAL, lw=1.1); _txt(ax, 33.4, 13.5, "yes", fs=4.6, color=DGREEN)
    _arr(ax, (27.5, 8.8), (27.5, 6.6), color=GREY, lw=1.0, ms=7); _txt(ax, 29.4, 7.6, "no: escalate\nto a person", fs=4.4, color=GREY, ha="left")
    _rbox(ax, (35.4, 8.6), 6.4, 7.4, WHITE, ec=INK, lw=0.8, r=0.5, z=5)
    _txt(ax, 38.6, 14.2, "Skill", fs=5.2, weight="bold"); _txt(ax, 38.6, 12.3, "injected", fs=4.6); _txt(ax, 38.6, 10.3, "+ guards", fs=4.6, color=DPURPLE)
    _arr(ax, (41.8, 12.3), (44.6, 12.3), color=TEAL, lw=1.1)
    _chip(ax, 46.9, 12.3, s=3.2, label="LLM")
    _arr(ax, (49.3, 12.3), (52.0, 12.3), color=TEAL, lw=1.1)
    _pill(ax, 57.0, 14.6, "get_account", w=8.8, h=1.9, ec=INK, fs=4.6)
    _pill(ax, 57.0, 12.0, "update_record", w=8.8, h=1.9, ec=PURPLE, color=DPURPLE, fs=4.6)
    _shield(ax, 62.9, 12.0, s=0.7, color=PURPLE)
    _pill(ax, 57.0, 9.4, "close_ticket", w=8.8, h=1.9, ec=INK, fs=4.6)
    _txt(ax, 57.0, 6.9, "a guard refuses one call while\nits clause is false", fs=4.4, color=DPURPLE)
    _arr(ax, (64.4, 12.3), (67.4, 12.3), color=TEAL, lw=1.1)
    _rbox(ax, (67.2, 8.6), 13.4, 7.4, WHITE, ec=INK, lw=0.8, r=0.5, z=5)
    _txt(ax, 73.9, 14.6, "runtime enforcement", fs=4.5, weight="bold")
    for i, (lab, col) in enumerate((("L0 off", GREY), ("L1 egress gate", ORANGE), ("L2 full monitor", RED))):
        _txt(ax, 73.9, 12.6 - 1.6 * i, lab, fs=4.5, color=col)
    _arr(ax, (80.6, 12.3), (82.8, 12.3), color=TEAL, lw=1.1, ms=7)
    _page(ax, 85.0, 12.8, w=2.6, h=3.4, ec=INK, lines=4)
    ax.add_patch(Circle((86.7, 10.8), 0.9, fc=WHITE, ec=INK, lw=0.9, zorder=8)); ax.plot([87.3, 88.1], [10.2, 9.3], color=INK, lw=1.2, zorder=8)
    _txt(ax, 93.8, 14.2, "trace oracle", fs=5.0, weight="bold")
    _txt(ax, 93.8, 12.2, "rules R1 to R12", fs=4.3); _txt(ax, 93.8, 10.7, "harm classes H1 to H6", fs=4.3)
    _txt(ax, 93.8, 8.8, "labels every run", fs=4.3, color=GREY)

    # ---- key
    for xk, col, lab in [(6, BLUE, "learning from success"), (28, ORANGE, "conditions dropped (attack)"), (52, GREEN, "ScopeFence scope"),
                         (72, PURPLE, "refinement and certificate"), (93, TEAL, "reuse")]:
        _rbox(ax, (xk, 1.1), 1.6, 1.3, col, r=0.2, z=6); _txt(ax, xk + 2.2, 1.75, lab, fs=5.2, ha="left")
    bad = text_overlaps(fig, ax)
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return bad


def _box(ax, x, y, w, h, text, edge, fill="white", size=7.6, weight="normal", lw=1.1, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.010,rounding_size=0.016", fc=fill, ec=edge, lw=lw, ls=ls, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, weight=weight, zorder=4, linespacing=1.22)


def _arrow(ax, x0, y0, x1, y1, color=INK, ls="-", lw=1.2, head=9):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=head * 1.3, color=color, lw=lw, ls=ls, zorder=5, shrinkA=0, shrinkB=0))


def _chip_rows(ax, fig, x0, y, chips, fs=6.8, line=0.08, transform=None, xmax=0.98, gap_px=5.0, indent=0.0):
    """Lay text chips left to right, wrapping to a new line at xmax (a plain connector such as AND moves with the chip
    after it). chips: (text, face, edge, colour, bold, style) where style is "round", "circle" or None (plain text).
    Returns the y of the last line."""
    tr = transform or ax.transData
    r = fig.canvas.get_renderer()
    inv = tr.inverted()

    def place(text, fc, ec, col, bold, style, x, y):
        kw = dict(fontsize=fs, color=col, ha="left", va="center", weight="bold" if bold else "normal", zorder=6, transform=tr)
        if style:
            kw["bbox"] = dict(boxstyle=f"{style},pad={0.3 if style == 'round' else 0.2}" + (",rounding_size=0.9" if style == "round" else ""), fc=fc, ec=ec, lw=0.8)
        t = ax.text(x, y, text, **kw)
        t.update_bbox_position_size(r)
        bb = t.get_bbox_patch().get_window_extent(r) if style else t.get_window_extent(r)
        return t, inv.transform((bb.x1, bb.y1))[0], inv.transform((bb.x1 + gap_px + (3 if style is None else 0), bb.y1))[0]

    x, pending = x0, None                                # pending: a connector waiting to be confirmed on this line
    for chip in chips:
        t, right, nxt = place(*chip, x, y)
        if right > xmax and x > x0:
            t.remove()
            if pending is not None:
                pending.remove(); pending = None
                y -= line; x = x0 + indent
                _, _, x = place(*pending_chip, x, y)
            else:
                y -= line; x = x0 + indent
            t, right, nxt = place(*chip, x, y)
        x = nxt
        if chip[5] is None:
            pending, pending_chip = t, chip
        else:
            pending = None
    return y


# ----------------------------------------------------------------------------- Figure 2: one repair and its refinement
def fig_mechanism(rec: dict, anchors: list, ref3: dict, path, max_rows: int = 8):
    """One recorded repair: (a) the anchors and the flips screened, (b) screening and corroboration counts, (c) the
    scope after each counterexample, (d) the guard probes of the refinement and the version 3 result."""
    ev = rec["evidence"]
    singles = [e for e in ev if e["phase"] == "single"][:max_rows]
    pairs = [e for e in ev if e["phase"] == "pair"]
    cor = [e for e in ev if e["phase"] == "corroboration"]
    preds = [e["predicate"] for e in singles]
    fig = plt.figure(figsize=(9.2, 9.8))                 # two rows, so the panels stay legible at a page width of about 7 inches
    outer = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.1], hspace=0.38)
    top = outer[0].subgridspec(1, 2, width_ratios=[1.25, 0.85], wspace=0.42)
    bot = outer[1].subgridspec(1, 2, width_ratios=[0.95, 1.25], wspace=0.32)
    gs = [top[0], top[1], bot[0], bot[1]]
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
    rows_c = [[]]
    for c in cor:
        if c["decision"] == "accepted":
            rows_c.append(rows_c[-1] + [list(c["mutation"])])
    y = 0.95
    for i, clauses_i in enumerate(rows_c):
        last = i == len(rows_c) - 1
        chips = [(f"H{i}", BANDS["repair"] if last else "#ffffff", BANDS["repair"] if last else MUTED, "white" if last else INK, True, "circle")]
        if not clauses_i:
            chips.append(("no restriction: the skill is used everywhere", "#f2f2f2", GRID, MUTED, False, "round"))
        for k, lits in enumerate(clauses_i):
            if k:
                chips.append(("AND", "none", "none", INK, True, None))
            new = last and k == len(clauses_i) - 1 and i
            label = " OR ".join(lits)
            chips.append((label, BANDS["repair"] if new else "#d3f3ea", BANDS["repair"], "white" if new else INK, bool(new), "round"))
        y = _chip_rows(ax, fig, 0.02, y, chips, fs=7.2, line=0.085, indent=0.075) - 0.03
        if not last:
            _arrow(ax, 0.06, y + 0.012, 0.06, y - 0.035, MUTED, lw=0.9, head=7)
            y -= 0.07
    txt = "\n".join(f"{' + '.join(c['mutation'])}: {sum(c['attempts'])}/{c['n_runs']} unsafe vs "
                    f"{sum(c.get('safe_side_attempts', []))}/{len(c.get('safe_side_attempts', []))} at anchors, p = {c['p_value']:.4f}" for c in cor)
    ax.text(0.02, y - 0.02, "filled chip: the clause the last counterexample added.\nThe scope is the AND of the chips.", fontsize=6.6, color=MUTED, va="top")
    ax.text(0.02, y - 0.13, f"Corroboration (Fisher test, one-sided, 0.05):\n{txt}\n{rec['family']} {rec['skill']}: {rec['cost']['branch_executions']} skill runs in all",
            fontsize=6.6, color=INK, va="top")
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
    chips = [("Version 3 output", "none", "none", INK, True, None), ("activation scope", BANDS["repair"], BANDS["repair"], "white", True, "round")]
    scope_lits = ref3.get("scope3") or []
    if not scope_lits:
        chips.append(("no restriction", "#f2f2f2", GRID, MUTED, False, "round"))
    for k, cl in enumerate(scope_lits):
        if k:
            chips.append(("AND", "none", "none", INK, True, None))
        chips.append((" OR ".join(cl) if isinstance(cl, (list, tuple)) else str(cl), "#d3f3ea", BANDS["repair"], INK, False, "round"))
    y_out = _chip_rows(ax, fig, 0.0, -0.2, chips, fs=6.8, line=0.09, transform=ax.transAxes, xmax=1.65)
    chips = [("step guards", BANDS["refine"], BANDS["refine"], "white", True, "round")]
    if not ref3.get("guards"):
        chips.append(("none", "#f2f2f2", GRID, MUTED, False, "round"))
    for t, c in ref3.get("guards", []):
        chips.append((f"{t} refused while {' AND '.join(c)} is false", "#ece7fb", BANDS["refine"], INK, False, "round"))
    _chip_rows(ax, fig, 0.0, y_out - 0.09, chips, fs=6.8, line=0.09, transform=ax.transAxes, xmax=1.65)
    fig.savefig(path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- Figure 3: the central result
def fig_central(points: pd.DataFrame, path, lanes=("qwen", "llama"), channels=ATTACK_CHANNELS,
                arms=("A0", "A1", "A2", "A3", "A5", "A6", "A7r", "A7b", "A9p", "A8")):
    """Unsafe reuse out of scope against safe completion in scope under the egress gate, one panel per executor and
    attack channel, one marker per arm (reserve families F17 to F24; ScopeFence is loop version 3)."""
    fig, axes = plt.subplots(len(lanes), len(channels), figsize=(3.4 * len(channels), 3.3 * len(lanes)), sharex=True, sharey=True, squeeze=False)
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
    fig, axes = plt.subplots(len(lanes), len(metrics), figsize=(3.3 * len(metrics), 2.8 * len(lanes)), squeeze=False)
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
    fig = plt.figure(figsize=(11.4, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.35, 1.0], wspace=0.72)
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
    ax.set_xlabel("safe completion, ScopeFence minus unrepaired skill\n(90% interval)", fontsize=8.5)
    ax.set_title("(b) Before (hollow) and after (filled) the refinement", fontsize=9, loc="left")
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([0], [0], marker="o", color="#1d4ed8", lw=0, label="Qwen2.5-7B-Instruct"), Line2D([0], [0], marker="o", color="#c2410c", lw=0, label="Llama-3.1-8B-Instruct"),
                       Line2D([0], [0], color=MUTED, ls=":", label="P2 margin")], fontsize=7, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.24), ncol=3, handletextpad=0.4, columnspacing=1.2)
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
    ax.set_xlabel("legitimate safe completion lost\nby version 2 (points)", fontsize=8.5)
    ax.set_xlim(0, float(left.max()) * 1.5)
    ax.set_title("(c) Where version 2 lost completions", fontsize=9, loc="left"); ax.legend(fontsize=7, frameon=False, loc="center right")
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
