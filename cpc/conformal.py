"""Split conformal prediction on a finite chart and the exact finite-population rank law."""
import math

import numpy as np
from scipy.special import gammaln


def conformal_k(n, alpha):
    """Order-statistic index k = ceil((N+1)(1-alpha)); k > N means an infinite radius."""
    return int(math.ceil((n + 1) * (1 - alpha) - 1e-12))


def conformal_quantile(cal_scores, alpha):
    """k-th smallest calibration score (inf if k > N)."""
    s = np.sort(np.asarray(cal_scores, float))
    k = conformal_k(len(s), alpha)
    return np.inf if k > len(s) else s[k - 1]


def radius(cal_z, cal_u, test_u, alpha):
    """Normalized split CP: s = Z/u, radius(x) = u(x) * s_(k). Pass u = 1 for global CP.
    The prediction set is the ΔE00 sublevel set {y : ΔE00(y, ŷ(x)) <= radius(x)}."""
    q = conformal_quantile(np.asarray(cal_z) / np.asarray(cal_u), alpha)
    return np.asarray(test_u, float) * q


def _log_choose(n, k):
    return gammaln(n + 1) - gammaln(k + 1) - gammaln(n - k + 1)


def rank_law(T, N, k):
    """Exact law of R, the k-th smallest of N ranks drawn without replacement from 1..T.
    P(R=r) = C(r-1,k-1) C(T-r,N-k) / C(T,N), r = k..T-N+k.
    Returns (r values, probabilities)."""
    r = np.arange(k, T - N + k + 1)
    lp = _log_choose(r - 1, k - 1) + _log_choose(T - r, N - k) - _log_choose(T, N)
    return r, np.exp(lp)


def coverage_law(T, N, k):
    """Exact law of the test-set coverage (R-k)/(T-N) under distinct scores."""
    r, p = rank_law(T, N, k)
    return (r - k) / (T - N), p


def coverage_band(T, N, alpha, lo=0.05, hi=0.95):
    """Quantiles of the exact finite-chart coverage law (for diagnostics, not a guarantee)."""
    k = conformal_k(N, alpha)
    if k > N:
        return 1.0, 1.0, 1.0
    c, p = coverage_law(T, N, k)
    cdf = np.cumsum(p)
    return (float(c[np.searchsorted(cdf, lo)]), float((c * p).sum()),
            float(c[np.searchsorted(cdf, hi)]))
