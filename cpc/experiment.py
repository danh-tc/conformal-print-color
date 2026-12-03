"""G2 prototype: CP + cfBH on a finite chart with random calibration splits.

Design per split s, fixed before any target label is used. Three independent random
streams are spawned from SeedSequence(seed0 + s):
  * jitter      : per-patch eps ~ U[0, 1] for all 1588 patches (lexicographic tie-break only);
  * adaptation  : A = 50 draws 50 patches uniformly without replacement from the chart;
                  A = 1 measures the paper white (deterministic); A = 0 draws nothing;
  * calibration : a uniform random permutation of the patches not used for adaptation;
                  its first N -> calibration, rest -> test (N = 100 is a prefix of N = 200).
  The adaptation stream is shared across N and base models; the calibration stream is
  spawned per A, so the calibration draw does not depend on how the adaptation draw was made.
  Measurement budget = A + N; reduction = R / 1588 (chart size).
Target test labels are only used in `evaluate`, after all decisions are made.
"""
import numpy as np

from .color import delta_e00, paper_white_correct
from .conformal import coverage_band, radius
from .models import BASES, ErrorModel, adapt_residual, fit_source
from .selection import cfbh, mu_diagnostics, r_min, selection_metrics

CP_BASELINE_ALPHA = 0.10  # prespecified level for the r_CP(x) < tau baseline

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


def split_streams(seed):
    """Independent generators for jitter, adaptation and calibration (per A)."""
    ss = np.random.SeedSequence(seed)
    jit, ada, cal = ss.spawn(3)
    return (np.random.default_rng(jit), np.random.default_rng(ada),
            {A: np.random.default_rng(c) for A, c in zip((0, 1, 50), cal.spawn(3))})


def draw_adaptation(pair, A, rng_adapt):
    if A == 0:
        return np.array([], int)
    if A == 1:
        return np.array([pair["white_idx"]])
    return np.sort(rng_adapt.choice(CHART, size=A, replace=False))


def make_split(pair, A, N, rng_cal, adapt=None, rng_adapt=None):
    """Adaptation set (fixed or drawn), then a uniform permutation of the remaining pool.
    rng_cal must be a fresh generator in the same state for every N so that N=100 is a
    prefix of N=200."""
    T = CHART
    if adapt is None:
        adapt = draw_adaptation(pair, A, rng_adapt if rng_adapt is not None else rng_cal)
    pool = np.setdiff1d(np.arange(T), adapt)
    perm = rng_cal.permutation(pool)
    cal, test = perm[:N], perm[N:]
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


def decide(zc, r, u, mu, eps, cal, test, tau, q):
    """All Accept decisions. Takes calibration labels zc only; never sees test labels."""
    acc = {"cfbh": cfbh(zc, mu[cal], eps[cal], mu[test], eps[test], tau, q),
           "naive": r[test] < tau}  # uncalibrated predicted error, descriptive only
    # r_CP(x) < tau: accept when the whole conformal ΔE00 set lies inside the tolerance.
    for kind, uu in (("cpglobal", np.ones_like(u)), ("cpnorm", u)):
        acc[kind] = radius(zc, uu[cal], uu[test], CP_BASELINE_ALPHA) < tau
    return acc


def evaluate(z, r, u, mu, eps, cal, test, tau, q, alphas, return_masks=False):
    """Decisions use z[cal] only (via `decide`); z[test] is used afterwards for scoring."""
    zc, zt = z[cal], z[test]
    res = {
        "z_mean": float(zt.mean()), "z_med": float(np.median(zt)), "z_p95": float(np.percentile(zt, 95)),
        "oracle_safe_frac": float((zt < tau).mean()),  # among test patches
        # Ideal selection with zero false accepts if ground truth were known. Not an upper
        # bound on R when a positive FDR is allowed (a rule may also accept unsafe patches).
        "oracle_safe_reduction": float((zt < tau).sum() / CHART),
    }
    for a in alphas:
        for kind, uu in (("global", np.ones_like(u)), ("norm", u)):
            rad = radius(zc, uu[cal], uu[test], a)
            fin = np.isfinite(rad)
            res[f"cov_{kind}_{a}"] = float((zt <= rad).mean())
            res[f"rad_mean_{kind}_{a}"] = float(rad[fin].mean()) if fin.any() else np.inf
            res[f"rad_p95_{kind}_{a}"] = float(np.percentile(rad[fin], 95)) if fin.any() else np.inf
            res[f"rad_inf_{kind}_{a}"] = float((~fin).mean())
    masks = decide(zc, r, u, mu, eps, cal, test, tau, q)
    for name, acc in masks.items():
        for k, v in selection_metrics(acc, zt, tau, CHART).items():
            res[f"{name}_{k}"] = v
    res["cfbh_rmin"] = r_min(len(test), len(cal), q)
    res.update(mu_diagnostics(mu))
    return (res, masks) if return_masks else res


def run_pair(pair, n_splits=30, As=(0, 1, 50), Ns=(100, 200), q=0.10, tau=2.0,
             alphas=(0.10, 0.05), bases=BASES, seed0=0, src=None, log=print):
    if src is None:
        src = source_stage(pair, bases=bases, log=log)
    rows = []
    for s in range(n_splits):
        rng_jit, rng_ada, cal_seeds = split_streams(seed0 + s)
        eps = rng_jit.uniform(0, 1, CHART)  # fixed per patch before the split
        adapt50 = draw_adaptation(pair, 50, rng_ada)
        for A in As:
            adapt = {0: np.array([], int), 1: np.array([pair["white_idx"]]), 50: adapt50}[A]
            state = cal_seeds[A].bit_generator.state
            splits = {}
            for N in Ns:
                # Same split for every base model; N = 100 is a prefix of N = 200.
                g = np.random.default_rng()
                g.bit_generator.state = state
                splits[N] = make_split(pair, A, N, g, adapt=adapt)
            for b in bases:
                # The predictor depends only on source fits and the adaptation set,
                # so it is fitted once and reused for every N.
                pred, r, u, mu = predictor(pair, src, b, A, adapt, tau, seed=s)
                z = delta_e00(pair["lab_tgt"], pred)
                for N in Ns:
                    adapt_, cal, test = splits[N]
                    res = evaluate(z, r, u, mu, eps, cal, test, tau, q, alphas)
                    res.update(pair=f"{pair['src']}->{pair['tgt']}", split=s, A=A, N=N, base=b,
                               m=len(test), budget=len(adapt_) + N)
                    rows.append(res)
        log(f"  split {s + 1}/{n_splits} done")
    return rows


def finite_cov_band(A, N, alpha):
    T = CHART - (1 if A == 1 else A)
    return coverage_band(T, N, alpha)
