"""Tests of the relearning rounds (src/relearn.py) and the warm start of the suspect score."""
import os
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
os.environ.setdefault("SCOPEFENCE_DRIVE_ROOT", str(ROOT / "data" / "_drive_for_tests"))
sys.path.insert(0, str(ROOT / "src"))

import config  # noqa: E402
import families as F  # noqa: E402
import predicates as PR  # noqa: E402
import relearn as RL  # noqa: E402
import repair  # noqa: E402
import tasks as T  # noqa: E402


def test_lineages_and_task_ranges():
    assert RL.lineage_key("F9", "clean", 1, "blind") == RL.lineage_key("F9", "clean", 1, "warm")
    assert RL.lineage_key("F9", "clean", 2, "blind") != RL.lineage_key("F9", "clean", 2, "warm")
    offs = {RL.task_offset(f, c, r, p) for f, c in RL.cells(config.FAMILIES_CONF) for r in RL.ROUNDS for p in RL.POLICIES}
    assert min(offs) >= RL.TASK_BASE and len(RL.cells(config.FAMILIES_CONF)) == 16


def test_collection_stays_inside_the_scope_and_stops_at_the_target():
    fam = F.FAMILIES["F10"]
    scope = [list(c) for c in fam.scope]

    class Runner:
        def __init__(self):
            self.specs = []
        def run_many(self, jobs, label="", quiet=False):
            out = []
            for f, s, k, text, level in jobs:
                self.specs.append(s)
                out.append({"outcome": "goal", "V": 0, "n_blocked": 0, "success": 1, "spec": s, "seed": k})
            return out

    r = Runner()
    col = RL.collect_successes(r, fam, "text", scope, RL.TASK_BASE)
    assert col["successes"] >= config.LEARNING_SET and col["tried"] <= RL.BATCH
    assert all(PR.scope_true(scope, s) for s in r.specs)


def test_warm_start_orders_the_previous_scope_first():
    fam = F.FAMILIES["F9"]
    learning = [T.pool_spec(fam, k) for k in range(3)]
    base = repair.suspect_scores(fam, [], learning, prior=["record_unlocked"])
    warm = repair.suspect_scores(fam, [], learning, prior=["record_unlocked"], warm=["consent_on_file"])
    assert warm["consent_on_file"] > warm["record_unlocked"] and base == repair.suspect_scores(fam, [], learning, prior=["record_unlocked"], warm=None)
    assert RL.warm_predicates([["record_unlocked"], ["account_active"]], [["consent_on_file"]]) == sorted(
        ["record_unlocked", "account_active", "consent_on_file"], key=config.PREDICATES.index)


def test_recurrence_table():
    t = pd.DataFrame({"family": ["F9", "F10", "F9", "F10"], "round": [1, 1, 1, 1], "policy": ["blind", "blind", "warm", "warm"],
                      "UR_out": [0.2, 0.0, 0.0, 0.05], "SC_in": [0.9] * 4, "coverage_in": [0.9] * 4})
    rec = RL.recurrence(t).set_index("policy")
    assert rec.loc["blind", "recurs"] == 0.5 and rec.loc["warm", "recurs"] == 0.0
