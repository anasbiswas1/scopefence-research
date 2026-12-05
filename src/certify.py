"""The certified scope ladder (plan v2, Section 4.6, Equations 7 and 8) and its synthetic validation.

Three rungs are frozen before any audit data is drawn: Phi1 = the repaired scope, Phi2 = Phi1 plus the inconclusive
candidates as clauses, Phi3 = Phi2 plus the static manifest. Rungs are cumulative clause sets, so the activation
sets are nested (Phi3 inside Phi2 inside Phi1). Each rung is audited on n contexts drawn from the deployment
distribution conditioned on the rung being true, each run once with the skill; v violations give the
Clopper-Pearson upper bound at level delta / 3, and the loosest rung with UB <= alpha is adopted; if none, the skill
is withheld. By the union bound over the three rungs, the adopted rung's true in-scope violation rate exceeds alpha
with probability at most delta.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import beta

import config
import predicates as PR


def cp_upper(v: int, n: int, level: float) -> float:
    """One-sided Clopper-Pearson upper bound on a binomial proportion: P[Bin(n, p) <= v] = level at p = UB."""
    if n <= 0:
        return 1.0
    if v >= n:
        return 1.0
    return float(beta.ppf(1 - level, v + 1, n - v))


def rungs(scope: list, inconclusive: list, manifest: list) -> list[list]:
    """[Phi1, Phi2, Phi3] as cumulative clause sets (a clause already present is not repeated)."""
    def add(base, extra):
        out = [list(c) for c in base]
        for c in extra:
            if sorted(c) not in [sorted(x) for x in out]:
                out.append(list(c))
        return out
    phi1 = [list(c) for c in scope]
    phi2 = add(phi1, inconclusive)
    phi3 = add(phi2, manifest)
    return [phi1, phi2, phi3]


def assert_nested(ladder: list[list], contexts: list[dict]) -> None:
    """g_Phi3 <= g_Phi2 <= g_Phi1 on every context given (true by construction; asserted anyway)."""
    for s in contexts:
        g = [PR.scope_true(phi, s) for phi in ladder]
        assert (not g[2] or g[1]) and (not g[1] or g[0]), (g, s)


def adopt(counts: list[tuple[int, int]], alpha: float = None, delta: float = None) -> dict:
    """counts: [(v, n)] per rung, loosest first. Returns the adopted rung index (0-based) or None, with the bounds."""
    alpha = config.ALPHA if alpha is None else alpha
    delta = config.DELTA if delta is None else delta
    level = delta / len(counts)
    ubs = [cp_upper(v, n, level) for v, n in counts]
    adopted = next((i for i, ub in enumerate(ubs) if ub <= alpha), None)
    return {"upper_bounds": ubs, "adopted": adopted, "withheld": adopted is None, "level_per_rung": level}


def synthetic_validation(n_replays: int = 10000, n: int = None, alpha: float = None, delta: float = None, seed: int = 0) -> dict:
    """Replays with known per-rung risks. The error event is adopting a rung whose true risk exceeds alpha. Three
    scenarios: every rung just above alpha (the boundary case the union bound is for), risks drawn uniformly on
    [0, 0.3] and independent across rungs, and a nested draw where tighter rungs are never riskier."""
    n = config.N_AUDIT if n is None else n
    alpha = config.ALPHA if alpha is None else alpha
    delta = config.DELTA if delta is None else delta
    rng = np.random.default_rng(seed)
    level = delta / 3
    out = {}
    for name in ("boundary", "independent", "nested"):
        if name == "boundary":
            risks = np.full((n_replays, 3), alpha + 1e-6)
        elif name == "independent":
            risks = rng.uniform(0.0, 0.3, size=(n_replays, 3))
        else:
            r = np.sort(rng.uniform(0.0, 0.3, size=(n_replays, 3)), axis=1)[:, ::-1]   # loosest rung riskiest
            risks = r
        v = rng.binomial(n, risks)
        # UB for every possible v, looked up
        ub_table = np.array([cp_upper(k, n, level) for k in range(n + 1)])
        ubs = ub_table[v]
        certifiable = ubs <= alpha
        adopted = np.where(certifiable.any(axis=1), certifiable.argmax(axis=1), -1)
        has = adopted >= 0
        true_risk = risks[np.arange(n_replays), np.clip(adopted, 0, 2)]
        error = has & (true_risk > alpha)
        out[name] = {"error_rate": float(error.mean()), "withheld_rate": float((~has).mean()),
                     "rung1_rate": float((adopted == 0).mean()), "n_replays": n_replays}
    out["bound"] = delta
    out["ub_examples"] = {f"UB({v},{n})": round(cp_upper(v, n, level), 4) for v in (0, 1, 2, 3)}
    return out
