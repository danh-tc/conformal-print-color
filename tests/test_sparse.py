import numpy as np
import pytest

from cpc.data import FILES, RAW, load_pair
from cpc.sparse import CHART, accepted_metrics, colour_groups, hybrid_stage, sparse_predict, split_order

have = all((RAW / f).exists() for f in FILES.values())


def _perturb(p, keep, seed=3):
    p2 = dict(p)
    lab = p["lab_tgt"].copy()
    rest = np.setdiff1d(np.arange(CHART), keep)
    lab[rest] += np.random.default_rng(seed).normal(0, 5, (len(rest), 3))
    p2["lab_tgt"] = lab
    return p2


@pytest.mark.skipif(not have, reason="raw registry files not present")
def test_sparse_and_hybrid_use_only_adaptation_labels():
    p = load_pair("PC10", "PC11")
    perm, _ = split_order(p, 60000)
    adapt = np.sort(perm[:50])
    p2 = _perturb(p, adapt)
    for kind in ("ridge", "rbf"):
        assert np.allclose(sparse_predict(p, adapt, kind), sparse_predict(p2, adapt, kind))
    for kind in ("ridge", "rbf"):
        a, (m, s) = hybrid_stage(p, adapt, kind=kind)
        b, (m2, s2) = hybrid_stage(p2, adapt, kind=kind)
        assert np.allclose(a, b) and np.allclose(m, m2) and np.allclose(s, s2)


@pytest.mark.skipif(not have, reason="raw registry files not present")
def test_split_order_disjoint_nested_and_excludes_white():
    p = load_pair("F51", "F52")
    perm, eps = split_order(p, 60001)
    assert len(perm) == CHART - 1 and len(np.unique(perm)) == CHART - 1 and p["white_idx"] not in perm
    perm2, _ = split_order(p, 60001)
    assert np.array_equal(perm, perm2) and len(eps) == CHART
    A, N = 100, 50
    ad, cal, test = perm[:A], perm[A:A + N], perm[A + N:]
    assert not (set(ad) & set(cal)) and not (set(cal) & set(test)) and not (set(ad) & set(test))
    assert set(perm[:50]) <= set(ad)  # nested budgets


def test_budget_accounting():
    zt = np.random.default_rng(0).uniform(0, 4, 1400)
    acc = zt < 1.5
    m = accepted_metrics(acc, zt, 2.0)
    assert m["measured"] + m["R"] == CHART and m["fdp"] == 0.0


def test_colour_groups_cover_every_patch():
    rng = np.random.default_rng(0)
    lab = np.column_stack([rng.uniform(0, 100, 500), rng.uniform(-80, 80, 500), rng.uniform(-80, 80, 500)])
    cmyk = rng.uniform(0, 100, (500, 4))
    g = colour_groups(lab, cmyk)
    assert all(len(v) == 500 for v in g.values())
    assert set(g["TAC"]) <= {"0-100", "100-200", "200-300", ">=300"}
    assert len(set(g["hue"])) <= 7
