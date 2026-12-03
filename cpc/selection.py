"""Conformal selection (cfBH, Jin & Candès 2023) for Accept/Measure decisions.

Convention (G1 audit §4.2): Y = -Z with Z = ΔE00, c = -tau, H0_j: Y_j <= c (i.e. Z_j >= tau).
Accept = reject H0 = skip measurement. Clipped score
    V(x, y) = M * 1{y > c} - mu(x) (+ eps(x)),     M = 2,
with mu in [0, 1] and eps a per-patch jitter fixed before the split, used only to break exact
ties lexicographically (see cf_pvalues).
"""
import math

import numpy as np

M_CLIP = 2.0


def bh(pvals, q):
    """Benjamini-Hochberg step-up. R = max{k : p_(k) <= q k / m}; select p <= q R / m.
    Ties in p are handled naturally: all tied p-values at or below the threshold are selected."""
    p = np.asarray(pvals, float)
    m = len(p)
    if m == 0:
        return np.zeros(0, bool)
    ps = np.sort(p)
    ok = np.nonzero(ps <= q * np.arange(1, m + 1) / m)[0]
    if len(ok) == 0:
        return np.zeros(m, bool)
    R = ok[-1] + 1
    return p <= q * R / m


def clipped_scores(z, mu, tau):
    """V(x_i, Y_i) without jitter for calibration points with observed Z_i:
    safe (Z < tau) points get M - mu, unsafe points get -mu."""
    return M_CLIP * (np.asarray(z) < tau) - np.asarray(mu)


def cf_pvalues(cal_z, cal_mu, cal_eps, test_mu, test_eps, tau):
    """Deterministic conformal p-values p_j = (1 + #{i : V_i < V_hat_j}) / (N + 1),
    with V_hat_j = V(x_j, c) = -mu_j (the indicator is 0 at y = c).

    Ties are broken lexicographically: (V, eps) is compared first on V and only on exact
    ties in V by the per-patch jitter eps. This is the exact-arithmetic meaning of
    V + eps with infinitesimal eps, so the jitter never reorders distinct mu values
    (adding eps numerically could, when gaps in mu are below the jitter scale)."""
    V = clipped_scores(cal_z, cal_mu, tau)
    Vh = -np.asarray(test_mu, float)
    ce, te = np.asarray(cal_eps, float), np.asarray(test_eps, float)
    allv = np.concatenate([V, Vh])
    alle = np.concatenate([ce, te])
    assert len(set(zip(allv.tolist(), alle.tolist()))) == len(allv), \
        "tied (score, jitter) pairs: Theorem 6 requires distinct scores"
    order = np.lexsort((ce, V))
    Vs, es = V[order], ce[order]
    lo = np.searchsorted(Vs, Vh, side="left")   # #{V_i < Vh_j}
    hi = np.searchsorted(Vs, Vh, side="right")  # #{V_i <= Vh_j}
    cnt = lo.copy()
    for j in np.nonzero(hi > lo)[0]:            # exact ties in V: compare jitter
        cnt[j] += int((es[lo[j]:hi[j]] < te[j]).sum())
    return (1.0 + cnt) / (len(V) + 1.0)


def cfbh(cal_z, cal_mu, cal_eps, test_mu, test_eps, tau, q):
    """Return boolean Accept mask over test patches. Uses only calibration labels."""
    p = cf_pvalues(cal_z, cal_mu, cal_eps, test_mu, test_eps, tau)
    return bh(p, q)


def mu_diagnostics(mu, eps_scale=1e-8):
    """Saturation / resolution diagnostics of the ranking score mu."""
    mu = np.asarray(mu, float)
    gaps = np.diff(np.sort(mu))
    return {
        "mu_max": float(mu.max()),
        "mu_n_sat": int((mu > 1 - 1e-9).sum()),          # numerically saturated near 1
        "mu_n_ties": int(len(mu) - len(np.unique(mu))),   # exact ties (broken by jitter)
        "mu_n_gaps_below_eps": int((gaps < eps_scale).sum()),
    }


def r_min(m, n, q):
    """Smallest non-zero selection size: R_min = ceil(m / (q (N+1)))."""
    return int(math.ceil(m / (q * (n + 1)) - 1e-12))


def selection_metrics(accept, test_z, tau, chart_size):
    """FDP, power, R and R/chart_size. A false accept is Z >= tau."""
    accept = np.asarray(accept, bool)
    safe = np.asarray(test_z) < tau
    R = int(accept.sum())
    V = int((accept & ~safe).sum())
    n_safe = int(safe.sum())
    return {
        "R": R,
        "fdp": V / max(R, 1),
        "power": (int((accept & safe).sum()) / n_safe) if n_safe > 0 else np.nan,
        "empty": R == 0,
        "reduction": R / chart_size,
    }
