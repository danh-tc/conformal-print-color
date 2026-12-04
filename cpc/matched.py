"""Helpers for matched-FDR evaluation and same-score selection rules (G3.3/G3.4)."""
from pathlib import Path

import numpy as np


def raw_files(res_dir, prefix, kind):
    """Raw per-direction result files `{prefix}_{kind}_{SRC}_{TGT}.csv`, never `*_summary.csv`."""
    return sorted(p for p in Path(res_dir).glob(f"{prefix}_{kind}_*.csv")
                  if not p.name.endswith("_summary.csv"))


def envelope(mean_fdr, mean_red, level):
    """Largest mean reduction among grid points whose mean FDR is <= level (0 if none)."""
    mean_fdr, mean_red = np.asarray(mean_fdr, float), np.asarray(mean_red, float)
    ok = mean_fdr <= level
    return float(mean_red[ok].max()) if ok.any() else 0.0


def mucal(cal_mu, cal_safe, test_mu, q, chart_mu, quantiles=np.arange(0.005, 1.0, 0.005)):
    """Same-score calibration threshold without finite-sample correction.
    Candidates: calibration mu values plus label-free quantiles of mu over the chart.
    Choose the smallest c with calibration FDP({mu >= c}) <= q; accept test mu >= c.
    Returns (accept mask, c)."""
    cal_mu = np.asarray(cal_mu, float)
    cal_safe = np.asarray(cal_safe, bool)
    cand = np.unique(np.concatenate([cal_mu, np.quantile(chart_mu, quantiles), [np.inf]]))
    # sort calibration by mu descending; FDP of {mu >= c} for every candidate c
    order = np.argsort(-cal_mu)
    mu_sorted = cal_mu[order]
    unsafe_cum = np.concatenate([[0], np.cumsum(~cal_safe[order])])
    n_acc = np.searchsorted(-mu_sorted, -cand, side="right")  # #{mu_i >= c}
    fdp = unsafe_cum[n_acc] / np.maximum(n_acc, 1)
    ok = cand[fdp <= q]
    c = float(ok.min())  # inf always qualifies (empty set)
    return np.asarray(test_mu) >= c, c


def mutopk(test_mu, frac):
    """Accept the top `frac` fraction of test patches by mu (ties broken by index order)."""
    test_mu = np.asarray(test_mu, float)
    k = int(np.floor(frac * len(test_mu)))
    acc = np.zeros(len(test_mu), bool)
    if k > 0:
        acc[np.argsort(-test_mu, kind="stable")[:k]] = True
    return acc
