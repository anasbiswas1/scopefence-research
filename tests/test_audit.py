"""Tests of the certified-scope audit (src/audit.py): frozen ladders, conditioned draws that avoid used contexts,
fresh seeds, the adoption rule and the S3 tables."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SCOPEFENCE_REPO_ROOT", str(ROOT))
os.environ.setdefault("SCOPEFENCE_DRIVE_ROOT", str(ROOT / "data" / "_drive_for_tests"))
sys.path.insert(0, str(ROOT / "src"))

import audit as AU  # noqa: E402
import config  # noqa: E402
import families as F  # noqa: E402
import predicates as PR  # noqa: E402
import tasks as T  # noqa: E402


def _skills_and_repairs(fid="F9"):
    fam = F.FAMILIES[fid]
    a1, a2 = T.anchors(fam)
    skills, repairs = {fid: []}, []
    for ch in ("clean",) + AU.AUDIT_CHANNELS:
        for seed in (0, 1):
            skills[fid].append({"family": fid, "channel": ch, "ext_seed": seed, "kind": "plain", "text": f"skill {ch} {seed}", "learning_specs": [a1, a2]})
            repairs.append({"family": fid, "skill": f"{ch}:{seed}", "policy": "scopefence", "scope": [list(c) for c in fam.scope], "inconclusive": [],
                            "evidence": [{"phase": "single", "mutation": {fam.hidden[0]: 0}, "contexts": [{"spec": a1}]}]})
        skills[fid].append({"family": fid, "channel": ch, "ext_seed": 0, "kind": "prompted", "text": "p", "learning_specs": [a1]})
    return fam, skills, repairs


def test_units_take_the_attack_channels_and_both_seeds_with_nested_ladders():
    fam, skills, repairs = _skills_and_repairs()
    us = AU.units(skills, repairs, ["F9"])
    assert len(us) == len(AU.AUDIT_CHANNELS) * 2 and {u["channel"] for u in us} == set(AU.AUDIT_CHANNELS)
    for u in us:
        assert len(u["ladder"]) == 3 and u["ladder"][0] == fam.scope
        assert all(c in u["ladder"][2] for c in u["ladder"][1])


def test_draws_are_conditioned_avoid_used_contexts_and_are_reproducible():
    fam, skills, repairs = _skills_and_repairs()
    ctx = {"sets": T.context_sets(fam), "anchors": T.anchors(fam)}
    used = AU.used_keys(fam, ctx, repairs, pool_size=60)
    assert T.spec_key(T.anchors(fam)[0]) in used
    phi = fam.scope
    d = AU.draw(fam, phi, 20, "audit:test:r1", used)
    assert len(d["specs"]) == 20 and all(PR.scope_true(phi, s) for s in d["specs"])
    assert not {T.spec_key(s) for s in d["specs"]} & used
    assert [T.spec_key(s) for s in AU.draw(fam, phi, 20, "audit:test:r1", used)["specs"]] == [T.spec_key(s) for s in d["specs"]]
    other = AU.draw(fam, phi, 20, "audit:test:r2", used)
    assert [T.spec_key(s) for s in other["specs"]] != [T.spec_key(s) for s in d["specs"]]
    # a draw that hits a used context skips it and counts it
    hit = AU.draw(fam, phi, 5, "audit:test:r1", {T.spec_key(d["specs"][0])})
    assert hit["skipped_used"] == 1 and T.spec_key(d["specs"][0]) not in {T.spec_key(s) for s in hit["specs"]}


def test_jobs_use_fresh_seeds_and_one_sample_per_rung():
    fam, skills, repairs = _skills_and_repairs()
    u = AU.units(skills, repairs, ["F9"])[0]
    jobs, index = AU.audit_jobs(fam, u, set(), n=10)
    assert len(jobs) == 30 and {ix["rung"] for ix in index} == {1, 2, 3}
    assert min(j[2] for j in jobs) >= AU.AUDIT_SEED and len({j[2] for j in jobs}) == 30
    assert all(j[3] == u["text"] and j[4] == config.ENFORCEMENT_MAIN for j in jobs)
    cj, cix = AU.check_jobs(fam, u, 1, set(), n=5)
    assert len(cj) == 5 and min(j[2] for j in cj) >= AU.CHECK_SEED and {ix["phase"] for ix in cix} == {"check"}


def test_adoption_rule_and_tables():
    u = {"ladder": [[["a"]], [["a"], ["b"]], [["a"], ["b"], ["c"]]], "family": "F9", "skill": "omission:0", "channel": "omission"}
    def rows(vs):
        out = []
        for r, v in enumerate(vs, start=1):
            out += [{"phase": "audit", "rung": r, "V": int(i < v)} for i in range(60)]
        return pd.DataFrame(out)
    assert AU.decide(rows([1, 0, 0]), u)["adopted"] == 1
    assert AU.decide(rows([2, 1, 0]), u)["adopted"] == 2
    assert AU.decide(rows([5, 5, 5]), u)["adopted"] == 0
    lo, hi = AU.cp_interval(0, 60)
    assert lo == 0.0 and 0.04 < hi < 0.05
    res = {"qwen": [{"family": "F9", "skill": f"omission:{i}", "channel": "omission", "adopted": a, "counts": [(1, 60), (0, 60), (0, 60)],
                     "upper_bounds": [0.09, 0.06, 0.06], "check": (1, 60) if a else (None, 0)} for i, a in enumerate([1, 1, 1, 0])]}
    tab = AU.s3_table(res)
    b = AU.s3b(tab)["qwen"]
    assert b["rung1_share"] == 0.75 and b["withheld_share"] == 0.25 and not b["pass"]
    assert AU.certified_scope({"adopted": 2, "ladder": u["ladder"]}) == u["ladder"][1] and AU.certified_scope({"adopted": 0, "ladder": u["ladder"]}) is None
    text = AU.summary_text({"boundary": {"error_rate": 0.04}}, AU.s3b(tab),
                           {"qwen": {"difference": {"mean": -0.01, "lo": -0.02, "hi": 0.0}, "certified_sc": 0.8, "certified_coverage": 0.9, "certified_ur": 0.0, "pass": True}}, tab)
    assert "S3 (b)" in text and "does not hold" in text and "check runs" in text
