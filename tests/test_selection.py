import numpy as np
import pytest

from cpc.selection import bh, cf_pvalues, cfbh, selection_metrics


def test_bh_basic():
    p = np.array([0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216])
    # q = 0.05, m = 10: thresholds 0.005k -> largest k with p_(k) <= 0.005k is k = 2
    assert bh(p, 0.05).tolist() == [True, True] + [False] * 8


def test_bh_ties_selected_together():
    p = np.array([0.02, 0.02, 0.02, 0.9])
    # q = 0.1, m = 4: k = 3 -> 0.02 <= 0.075; all three tied p-values selected
    assert bh(p, 0.1).tolist() == [True, True, True, False]
    p = np.array([0.04, 0.04, 0.5])
    # m = 3, q = 0.1: k=2 thr 0.0667 >= 0.04 -> both selected
    assert bh(p, 0.1).tolist() == [True, True, False]


def test_bh_none_and_empty():
    assert not bh(np.array([0.5, 0.9]), 0.1).any()
    assert bh(np.array([]), 0.1).shape == (0,)


def test_bh_matches_bruteforce():
    rng = np.random.default_rng(0)
    for _ in range(200):
        m = rng.integers(1, 30)
        p = np.round(rng.uniform(0, 0.3, m), 2)  # forces ties
        q = 0.1
        ps = np.sort(p)
        R = max([k for k in range(1, m + 1) if ps[k - 1] <= q * k / m], default=0)
        assert bh(p, q).sum() == (p <= q * R / m).sum()


def test_cf_pvalue_definition():
    tau = 2.0
    cal_z = np.array([0.5, 3.0, 2.5, 1.0])   # safe, unsafe, unsafe, safe
    cal_mu = np.array([0.9, 0.2, 0.6, 0.4])
    eps0 = np.zeros(4)
    test_mu = np.array([0.7, 0.1])
    p = cf_pvalues(cal_z, cal_mu, eps0 + [1e-9, 2e-9, 3e-9, 4e-9], test_mu, np.array([5e-9, 6e-9]), tau)
    # V_cal = [2-.9, -.2, -.6, 2-.4]; V_hat = [-.7, -.1]
    # #V < -.7 = 0 -> p = 1/5; #V < -.1 = 2 -> p = 3/5
    np.testing.assert_allclose(p, [1 / 5, 3 / 5])


def test_ties_are_rejected():
    with pytest.raises(AssertionError):
        cf_pvalues(np.array([3.0, 3.0]), np.array([0.5, 0.5]), np.zeros(2), np.array([0.1]), np.zeros(1), 2.0)


def test_decisions_do_not_depend_on_test_labels():
    """Leakage check at the experiment level: replacing every test label must leave every
    Accept mask (cfBH, naive, r_CP < tau) and the CP radii unchanged, element by element."""
    from cpc.experiment import evaluate
    rng = np.random.default_rng(3)
    T, N = 600, 100
    z = rng.gamma(1.5, 1, T)
    r = z * np.exp(rng.normal(0, 0.2, T))       # informative predicted error
    mu, eps = 1 / (1 + r), rng.uniform(0, 1, T)
    u = np.maximum(r, 0.05)
    perm = rng.permutation(T)
    cal, test = perm[:N], perm[N:]
    z2 = z.copy()
    z2[test] = rng.gamma(2, 1, len(test))
    e1, m1 = evaluate(z, r, u, mu, eps, cal, test, 2.0, 0.1, (0.1,), return_masks=True)
    e2, m2 = evaluate(z2, r, u, mu, eps, cal, test, 2.0, 0.1, (0.1,), return_masks=True)
    assert set(m1) == {"cfbh", "naive", "cpglobal", "cpnorm"}
    assert m1["cfbh"].any()  # non-trivial selection, so the comparison means something
    for k in m1:
        assert np.array_equal(m1[k], m2[k]), k
    for k in ("rad_mean_norm_0.1", "rad_mean_global_0.1"):
        assert e1[k] == e2[k]
    # and changing a calibration label does change the decisions
    z3 = z.copy()
    z3[cal] = 0.0
    _, m3 = evaluate(z3, r, u, mu, eps, cal, test, 2.0, 0.1, (0.1,), return_masks=True)
    assert not np.array_equal(m1["cfbh"], m3["cfbh"])


def test_jitter_never_reorders_distinct_mu():
    """mu gaps far below any additive jitter scale must still be ranked by mu."""
    tau = 2.0
    cal_z = np.array([3.0, 3.0])                 # two unsafe calibration points
    cal_mu = np.array([0.5, 0.5 + 1e-12])
    cal_eps = np.array([0.9, 0.0])
    test_mu = np.array([0.5 + 5e-13])            # strictly between the two
    p = cf_pvalues(cal_z, cal_mu, cal_eps, test_mu, np.array([0.0]), tau)
    # V_cal = [-0.5, -0.5-1e-12]; V_hat = -0.5-5e-13 -> exactly one V_i < V_hat
    np.testing.assert_allclose(p, [2 / 3])


def test_exact_mu_ties_broken_by_jitter():
    cal_z = np.array([3.0, 3.0, 3.0])
    cal_mu = np.array([0.7, 0.7, 0.7])
    cal_eps = np.array([0.1, 0.5, 0.9])
    p = cf_pvalues(cal_z, cal_mu, cal_eps, np.array([0.7]), np.array([0.6]), 2.0)
    np.testing.assert_allclose(p, [(1 + 2) / 4])  # eps 0.1, 0.5 < 0.6


def test_cfbh_fdr_finite_population_simulation():
    """Fixed finite chart, random calibration subsets drawn without replacement:
    mean FDP should be <= q (Theorem 6), up to Monte Carlo error."""
    rng = np.random.default_rng(7)
    T, N, q, tau = 1588, 100, 0.10, 2.0
    signal = rng.normal(0, 1, T)
    z = np.exp(0.6 * signal + rng.normal(0, 0.5, T))      # true ΔE on the chart
    mu = 1 / (1 + np.exp(2 * signal + rng.normal(0, 0.7, T)))  # informative ranking
    fdps, Rs = [], []
    for s in range(1500):
        r = np.random.default_rng(s)
        eps = r.uniform(0, 1, T)
        perm = r.permutation(T)
        cal, test = perm[:N], perm[N:]
        acc = cfbh(z[cal], mu[cal], eps[cal], mu[test], eps[test], tau, q)
        met = selection_metrics(acc, z[test], tau, T)
        fdps.append(met["fdp"])
        Rs.append(met["R"])
    se = np.std(fdps) / np.sqrt(len(fdps))
    assert np.mean(Rs) > 50  # the simulation has power, so the check is meaningful
    assert np.mean(fdps) <= q + 3 * se


def test_selection_metrics():
    met = selection_metrics(np.array([1, 1, 0, 0], bool), np.array([1.0, 2.0, 0.5, 3.0]), 2.0, 10)
    assert met["R"] == 2 and met["fdp"] == 0.5 and met["power"] == 0.5 and met["reduction"] == 0.2
