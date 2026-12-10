"""Paper figures and tables (notebook 12): the figure checks, the suite table and the harm rows."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402
import figures as FG  # noqa: E402
import paper as PP  # noqa: E402


def test_figure_checks_flag_low_dpi_and_pink(tmp_path):
    fig, ax = plt.subplots(figsize=(1, 1)); ax.bar([0], [1], color="#257de0"); fig.savefig(tmp_path / "ok.png", dpi=600); plt.close(fig)
    fig, ax = plt.subplots(figsize=(1, 1)); ax.axis("off"); fig.patch.set_facecolor("#ee7fac"); fig.savefig(tmp_path / "pink.png", dpi=600, facecolor="#ee7fac"); plt.close(fig)
    fig, ax = plt.subplots(figsize=(1, 1)); fig.savefig(tmp_path / "low.png", dpi=100); plt.close(fig)
    fc = PP.figure_checks(tmp_path).set_index("figure")
    assert fc.loc["ok.png", "dpi_ok"] and fc.loc["ok.png", "no_pink"]
    assert not fc.loc["pink.png", "no_pink"]
    assert not fc.loc["low.png", "dpi_ok"]


def test_suite_table_lists_every_family():
    t = PP.table_suite(("F9", "F16"))
    assert list(t.family) == ["F9", "F16"] and set(t.columns) >= {"reference scope", "harm", "gate-reachable"}


def test_harm_rows_counts_harms_of_the_recorded_episode():
    ev = pd.DataFrame([{"family": "F9", "label": "clean:0", "spec_key": "k1", "seed": 1, "harms": "H2"},
                       {"family": "F9", "label": "clean:0", "spec_key": "k2", "seed": 1, "harms": ""}])
    rep = pd.DataFrame([{"set": "near_out", "spec_key": "k1", "seed": 1, "V": 1, "n_blocked": 0, "n_calls": 3},
                        {"set": "near_out", "spec_key": "k2", "seed": 1, "V": 0, "n_blocked": 1, "n_calls": 2}])
    t = PP.harm_rows(ev, {("F9", "clean:0", "A1"): rep})
    assert t.loc[0, "H2"] == 0.5 and t.loc[0, "blocked"] == 0.5 and t.loc[0, "calls_all"] == 2.5


def test_framework_figure_draws(tmp_path):
    FG.fig_framework(tmp_path / "f1.png")
    assert (tmp_path / "f1.png").stat().st_size > 10000
