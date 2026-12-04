import numpy as np

from cpc.matched import envelope, mucal, mutopk, raw_files


def test_raw_files_exclude_summaries(tmp_path):
    for n in ("g33_matched_F51_F52.csv", "g33_matched_summary.csv", "g33_ablation_F51_F52.csv",
              "g34_matched_PC10_PC11.csv"):
        (tmp_path / n).write_text("x\n")
    assert [p.name for p in raw_files(tmp_path, "g33", "matched")] == ["g33_matched_F51_F52.csv"]


def test_raw_files_read_gzip_when_plain_absent(tmp_path):
    for n in ("g4_main_F51_F52.csv", "g4_main_F51_F52.csv.gz", "g4_main_PC10_PC11.csv.gz", "g4_main_summary.csv"):
        (tmp_path / n).write_text("x\n")
    assert [p.name for p in raw_files(tmp_path, "g4", "main")] == ["g4_main_F51_F52.csv", "g4_main_PC10_PC11.csv.gz"]


def test_envelope():
    assert envelope([0.02, 0.08, 0.12], [0.1, 0.3, 0.5], 0.10) == 0.3
    assert envelope([0.2], [0.9], 0.10) == 0.0


def test_mucal_chooses_smallest_valid_threshold():
    cal_mu = np.array([0.9, 0.8, 0.7, 0.6, 0.5])
    safe = np.array([True, True, False, True, False])
    # mu>=0.8: FDP 0; >=0.7: 1/3; >=0.6: 1/4; >=0.5: 2/5
    acc, c = mucal(cal_mu, safe, np.array([0.95, 0.75, 0.65]), q=0.3, chart_mu=np.array([0.0, 1.0]),
                   quantiles=np.array([]))
    assert c == 0.6 and acc.tolist() == [True, True, True]
    acc, c = mucal(cal_mu, safe, np.array([0.95, 0.75]), q=0.2, chart_mu=np.array([0.0, 1.0]),
                   quantiles=np.array([]))
    assert c == 0.8 and acc.tolist() == [True, False]


def test_mucal_empty_when_nothing_valid():
    acc, c = mucal(np.array([0.9]), np.array([False]), np.array([0.99, 0.5]), q=0.1,
                   chart_mu=np.array([0.0, 1.0]), quantiles=np.array([]))
    assert np.isinf(c) and not acc.any()


def test_mucal_does_not_use_test_labels():
    rng = np.random.default_rng(0)
    cm, cs, tm = rng.uniform(size=100), rng.uniform(size=100) < 0.6, rng.uniform(size=500)
    a1, _ = mucal(cm, cs, tm, 0.1, np.concatenate([cm, tm]))
    a2, _ = mucal(cm, cs, tm, 0.1, np.concatenate([cm, tm]))
    assert np.array_equal(a1, a2)


def test_mutopk():
    acc = mutopk(np.array([0.1, 0.9, 0.5, 0.7]), 0.5)
    assert acc.tolist() == [False, True, False, True]
    assert not mutopk(np.array([0.3]), 0.5).any()
