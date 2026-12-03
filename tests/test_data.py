import numpy as np
import pytest

from cpc.data import FILES, RAW, load_domain, load_pair
from cpc.experiment import make_split

have = all((RAW / f).exists() for f in FILES.values())
pytestmark = pytest.mark.skipif(not have, reason="raw registry files not present")


@pytest.mark.parametrize("name", list(FILES))
def test_domain_counts(name):
    d = load_domain(name)
    assert d["cmyk"].shape == (1588, 4) and d["dup_groups"] == 29


@pytest.mark.parametrize("src,tgt", [("F51", "F52"), ("PC10", "PC11")])
def test_pair_join_and_splits(src, tgt):
    p = load_pair(src, tgt)
    assert np.array_equal(p["cmyk"][p["white_idx"]], [0, 0, 0, 0])
    for A in (0, 1, 50):
        for N in (100, 200):
            a, c, t = make_split(p, A, N, np.random.default_rng(0))
            assert len(a) == A and len(c) == N and len(t) == 1588 - A - N
            if A == 1:
                assert a[0] == p["white_idx"] and p["white_idx"] not in c and p["white_idx"] not in t
