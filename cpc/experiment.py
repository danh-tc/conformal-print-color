"""G2 prototype: CP + cfBH on a finite chart with random calibration splits.

Design per split (seed s), fixed before any target label is used:
  * per-patch jitter eps ~ U[0, 1e-8] for all 1588 chart patches;
  * a uniform random permutation of the target pool:
      A = 0  : pool = 1588 patches; first N -> calibration, rest -> test.
      A = 1  : the paper white (CMYK 0,0,0,0) is measured; pool = remaining 1587.
      A = 50 : pool = 1588; first 50 -> adaptation, next N -> calibration, rest -> test.
  Measurement budget = A + N; reduction = R / 1588 (chart size).
Target test labels are only used in `evaluate`, after all decisions are made.
"""
import numpy as np

from .color import delta_e00, paper_white_correct
from .conformal import coverage_band, radius
from .models import BASES, ErrorModel, adapt_residual, fit_source
from .selection import cfbh, r_min, selection_metrics

CHART = 1588


def source_stage(pair, seed=0, bases=BASES, log=print):
    """Source-only fits, reused across splits. Returns per-base full-chart prediction and
    the error model fitted on source out-of-fold ΔE00 (for A = 0 / 1)."""
    x = pair["cmyk"] / 100
    out = {}
    fits = {}
    for b in bases:
        if b == "lookup":
            continue
        log(f"  fitting source {b}")
        fits[b] = fit_source(b, x, pair["lab_src"], seed=seed)
    for b in bases:
        if b == "lookup":
            # Source lookup is exact on the source chart; its error model uses the
            # polynomial's source OOF residuals (prespecified).
            pred, oof = pair["lab_src"], fits["poly"][1]
        else:
            pred, oof = fits[b]
        z_oof = delta_e00(pair["lab_src"], oof)
        out[b] = {"pred": pred, "err": ErrorModel(seed).fit(x, z_oof), "src_oof_mean": float(z_oof.mean())}
    return out


def make_split(pair, A, N, rng):
    T = CHART
    w = pair["white_idx"]
    if A == 1:
        pool = np.setdiff1d(np.arange(T), [w])
        perm = rng.permutation(pool)
        adapt, cal, test = np.array([w]), perm[:N], perm[N:]
    else:
        perm = rng.permutation(T)
        adapt, cal, test = perm[:A], perm[A:A + N], perm[A + N:]
    assert len(np.intersect1d(adapt, cal)) == 0 and len(np.intersect1d(adapt, test)) == 0
    assert len(np.intersect1d(cal, test)) == 0
    assert len(adapt) + len(cal) + len(test) == T
    return adapt, cal, test


def predictor(pair, src, base, A, adapt, tau, seed=0):
    """Return (pred Lab on chart, r_hat, u, mu). Uses target labels of `adapt` only."""
    x = pair["cmyk"] / 100
    s = src[base]
    if A == 0:
        pred = s["pred"]
        r, u, mu = s["err"].predict(x, tau)
    elif A == 1:
        w = pair["white_idx"]
        pred = paper_white_correct(s["pred"], s["pred"][w], pair["lab_tgt"][w])
        r, u, mu = s["err"].predict(x, tau)
    else:
        lab_a = pair["lab_tgt"][adapt]
        pred, oof = adapt_residual(x, s["pred"], lab_a, adapt, seed=seed)
        em = ErrorModel(seed).fit(x[adapt], delta_e00(lab_a, oof))
        r, u, mu = em.predict(x, tau)
    return pred, r, u, mu


def evaluate(z, r, u, mu, eps, cal, test, tau, q, alphas):
    """All decisions use z[cal] only; z[test] is used afterwards for scoring."""
    zc, zt = z[cal], z[test]
    res = {
        "z_mean": float(zt.mean()), "z_med": float(np.median(zt)), "z_p95": float(np.percentile(zt, 95)),
        "oracle_safe_frac": float((zt < tau).mean()),          # among test patches
        "oracle_reduction": float((zt < tau).sum() / CHART),  # threshold-free upper bound on R/1588
    }
    for a in alphas:
        for kind, uu in (("global", np.ones_like(u)), ("norm", u)):
            rad = radius(zc, uu[cal], uu[test], a)
            fin = np.isfinite(rad)
            res[f"cov_{kind}_{a}"] = float((zt <= rad).mean())
            res[f"rad_mean_{kind}_{a}"] = float(rad[fin].mean()) if fin.any() else np.inf
            res[f"rad_p95_{kind}_{a}"] = float(np.percentile(rad[fin], 95)) if fin.any() else np.inf
            res[f"rad_inf_{kind}_{a}"] = float((~fin).mean())
    acc = cfbh(zc, mu[cal], eps[cal], mu[test], eps[test], tau, q)
    for k, v in selection_metrics(acc, zt, tau, CHART).items():
        res[f"cfbh_{k}"] = v
    res["cfbh_rmin"] = r_min(len(test), len(cal), q)
    naive = r[test] < tau  # uncalibrated rule, descriptive only
    for k, v in selection_metrics(naive, zt, tau, CHART).items():
        res[f"naive_{k}"] = v
    return res


def run_pair(pair, n_splits=30, As=(0, 1, 50), Ns=(100, 200), q=0.10, tau=2.0,
             alphas=(0.10, 0.05), bases=BASES, seed0=0, src=None, log=print):
    if src is None:
        src = source_stage(pair, bases=bases, log=log)
    rows = []
    for s in range(n_splits):
        rng = np.random.default_rng(seed0 + s)
        eps = rng.uniform(0, 1e-8, CHART)  # fixed per patch before the split
        for A in As:
            for N in Ns:
                # Same permutation for every base model and both N (paired comparison).
                adapt, cal, test = make_split(pair, A, N, np.random.default_rng([seed0 + s, A]))
                for b in bases:
                    pred, r, u, mu = predictor(pair, src, b, A, adapt, tau, seed=s)
                    z = delta_e00(pair["lab_tgt"], pred)
                    res = evaluate(z, r, u, mu, eps, cal, test, tau, q, alphas)
                    res.update(pair=f"{pair['src']}->{pair['tgt']}", split=s, A=A, N=N, base=b,
                               m=len(test), budget=len(adapt) + N)
                    rows.append(res)
        log(f"  split {s + 1}/{n_splits} done")
    return rows


def finite_cov_band(A, N, alpha):
    T = CHART - (1 if A == 1 else A)
    return coverage_band(T, N, alpha)
