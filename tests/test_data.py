import numpy as np
import pytest

from cpc.data import FILES, RAW, load_domain, load_pair
from cpc.experiment import draw_adaptation, make_split, split_streams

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
            a, c, t = make_split(p, A, N, np.random.default_rng(0), rng_adapt=np.random.default_rng(1))
            assert len(a) == A and len(c) == N and len(t) == 1588 - A - N
            if A == 1:
                assert a[0] == p["white_idx"] and p["white_idx"] not in c and p["white_idx"] not in t


def test_streams_independent_and_prefix():
    p = load_pair("PC10", "PC11")
    _, ra, cs = split_streams(5)
    adapt = draw_adaptation(p, 50, ra)
    st = cs[50].bit_generator.state
    out = {}
    for N in (100, 200):
        g = np.random.default_rng()
        g.bit_generator.state = st
        out[N] = make_split(p, 50, N, g, adapt=adapt)
    assert np.array_equal(out[100][0], out[200][0])
    assert np.array_equal(out[100][1], out[200][1][:100])  # N = 100 is a prefix of N = 200
    # the jitter stream does not change the split: same seed -> same streams
    _, ra2, cs2 = split_streams(5)
    assert np.array_equal(adapt, draw_adaptation(p, 50, ra2))
    # different A use different calibration streams
    assert cs2[0].bit_generator.state != cs2[50].bit_generator.state
