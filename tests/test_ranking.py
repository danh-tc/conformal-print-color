import numpy as np
import pytest

from cpc.data import FILES, RAW, load_pair
from cpc.ranking import OTHER, RANKERS, predict_fixed, ranker_r_u_mu, split_rankers, xd_training

have = all((RAW / f).exists() for f in FILES.values())


def test_cross_domain_uses_other_family_only():
    for tgt, others in OTHER.items():
        fam = {"F51", "F52"} if tgt.startswith("F") else {"PC10", "PC11"}
        assert not (set(others) & fam)


@pytest.mark.skipif(not have, reason="raw registry files not present")
def test_xd_training_never_loads_evaluated_pair():
    seen = []

    def spy(s, t):
        seen.append((s, t))
        return load_pair(s, t)

    xd_training(spy, "PC11", 1)
    assert all(not ({"PC10", "PC11"} & set(p)) for p in seen)


@pytest.mark.skipif(not have, reason="raw registry files not present")
def test_a50_rankers_ignore_non_adaptation_target_labels():
    p = load_pair("F51", "F52")
    adapt = np.sort(np.random.default_rng(1).choice(1588, 50, replace=False))
    static = {50: {"xd": (np.zeros(1588), np.ones(1588))}}
    pred, oof = predict_fixed(p, 50, adapt)
    rk1 = split_rankers(p, 50, adapt, static, None, np.random.default_rng(0), pred, oof)
    p2 = dict(p)
    lab = p["lab_tgt"].copy()
    rest = np.setdiff1d(np.arange(1588), adapt)
    lab[rest] += np.random.default_rng(2).normal(0, 5, (len(rest), 3))
    p2["lab_tgt"] = lab
    pred2, oof2 = predict_fixed(p2, 50, adapt)
    rk2 = split_rankers(p2, 50, adapt, static, None, np.random.default_rng(0), pred2, oof2)
    assert set(rk1) == set(RANKERS)
    for k in rk1:
        for a, b in zip(rk1[k], rk2[k]):
            if a is not None:
                np.testing.assert_array_equal(a, b)


def test_mu_monotone_in_m():
    m = np.linspace(-2, 3, 50)
    _, _, mu = ranker_r_u_mu("res_poly", (m, np.full(50, 0.7)), 2.0)
    assert np.all(np.diff(mu) < 0) and mu.min() > 0 and mu.max() < 1
