import numpy as np
import pytest

from cpc.conformal import conformal_k, coverage_law, radius, rank_law
from cpc.selection import r_min


@pytest.mark.parametrize("n,k90,k95", [(20, 19, 20), (50, 46, 49), (100, 91, 96), (200, 181, 191)])
def test_k_table(n, k90, k95):
    assert conformal_k(n, 0.10) == k90
    assert conformal_k(n, 0.05) == k95


def test_infinite_radius_when_k_exceeds_n():
    assert np.isinf(radius(np.ones(10), np.ones(10), np.ones(3), 0.05)).all()  # k = 11 > 10


@pytest.mark.parametrize("T,N,alpha", [(1588, 100, 0.1), (1587, 200, 0.05), (1538, 100, 0.1), (30, 10, 0.2)])
def test_rank_law_exact_mean(T, N, alpha):
    k = conformal_k(N, alpha)
    r, p = rank_law(T, N, k)
    assert abs(p.sum() - 1) < 1e-10
    np.testing.assert_allclose((r * p).sum(), k * (T + 1) / (N + 1), rtol=1e-10)
    c, p = coverage_law(T, N, k)
    np.testing.assert_allclose((c * p).sum(), k / (N + 1), rtol=1e-10)


def test_rank_law_matches_enumeration():
    from itertools import combinations
    T, N, k = 9, 4, 3
    counts = np.zeros(T + 1)
    for cmb in combinations(range(1, T + 1), N):
        counts[sorted(cmb)[k - 1]] += 1
    r, p = rank_law(T, N, k)
    np.testing.assert_allclose(p, counts[r] / counts.sum(), atol=1e-12)


def test_finite_chart_coverage_simulation():
    """Random splits of one fixed chart: mean test coverage approx k/(N+1)."""
    rng = np.random.default_rng(1)
    T, N, alpha = 1588, 100, 0.1
    z = rng.gamma(2.0, 1.0, T)  # fixed chart, distinct scores
    covs = []
    for _ in range(4000):
        perm = rng.permutation(T)
        cal, test = perm[:N], perm[N:]
        rad = radius(z[cal], np.ones(N), np.ones(T - N), alpha)
        covs.append((z[test] <= rad).mean())
    k = conformal_k(N, alpha)
    se = np.std(covs) / np.sqrt(len(covs))
    assert abs(np.mean(covs) - k / (N + 1)) < 4 * se


@pytest.mark.parametrize("N,q,frac", [(20, 0.05, 0.9524), (50, 0.10, 0.1961), (100, 0.10, 0.0990),
                                      (200, 0.10, 0.0498), (100, 0.20, 0.0495)])
def test_r_min_fraction(N, q, frac):
    # The table in the audit is 1 / (q (N+1)); R_min = ceil(m / (q (N+1))).
    assert abs(1 / (q * (N + 1)) - frac) < 1e-4
    m = 1388
    assert r_min(m, N, q) == int(np.ceil(m / (q * (N + 1))))
