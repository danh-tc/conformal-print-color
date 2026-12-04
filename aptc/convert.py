"""Discrete CMYK-to-CMYK conversion prototype (G1).

A source condition S and a target condition T share the same 1588 CMYK chart.
For a source colour c_s the aim is Lab_S(c_s). We pick a target CMYK c_t from a
candidate set (unmeasured target patches) to minimise ΔE00(Lab_T(c_t), Lab_S(c_s)).
Lab_T of candidates is hidden from all models and used only for evaluation.

Target models (CMYK -> Lab_T), fitted on N measured target patches:
  pw        source Lab + ICC media-relative paper-white correction (no fitting
            beyond target white, which is read from the reference: optimistic)
  direct    RBF on the N target patches only
  transfer  Lab_S(c) + RBF residual (Lab_T - Lab_S) fitted on N patches
  cvsel     direct or transfer, chosen by 5-fold CV ΔE00 on the N patches
  stack     w*direct + (1-w)*transfer, w in [0,1] chosen by 5-fold CV ΔE00
"""
import numpy as np
from scipy.interpolate import RBFInterpolator

from .color import delta_e00, paper_white_correct

SMOOTHINGS = (1e-4, 1e-3, 1e-2, 1e-1)
WGRID = np.linspace(0, 1, 11)


FALLBACKS = [0]  # count of rank-deficient fits refitted with a constant tail


def rbf_fit(x, y, smoothing):
    # thin-plate spline with linear tail; inputs CMYK/100. If the training CMYK do not span
    # 4-D affinely (rank-deficient linear tail), refit with a constant tail (G2 addendum 1).
    try:
        return RBFInterpolator(x / 100.0, y, kernel="thin_plate_spline", degree=1,
                               smoothing=smoothing)
    except np.linalg.LinAlgError:
        FALLBACKS[0] += 1
        return RBFInterpolator(x / 100.0, y, kernel="thin_plate_spline", degree=0,
                               smoothing=smoothing)


def _folds(n, k, rng):
    p = rng.permutation(n)
    return [p[i::k] for i in range(k)]


def cv_oof(xa, ya_tgt, ya_src, rng, k=5):
    """Out-of-fold predictions for direct and transfer at each smoothing.

    Returns dict[(model, s)] -> (n,3) OOF Lab_T predictions."""
    n = len(xa)
    folds = _folds(n, min(k, n), rng)
    out = {}
    for s in SMOOTHINGS:
        d = np.zeros((n, 3))
        t = np.zeros((n, 3))
        for f in folds:
            tr = np.setdiff1d(np.arange(n), f)
            d[f] = rbf_fit(xa[tr], ya_tgt[tr], s)(xa[f] / 100.0)
            t[f] = ya_src[f] + rbf_fit(xa[tr], ya_tgt[tr] - ya_src[tr], s)(xa[f] / 100.0)
        out[("direct", s)] = d
        out[("transfer", s)] = t
    return out


def fit_predict(x_all, lab_src_all, adapt, cand, lab_tgt_all, white_idx, rng):
    """Predict Lab_T on candidates for every model. Uses lab_tgt only at `adapt`
    (and white for pw)."""
    xa, ya, sa = x_all[adapt], lab_tgt_all[adapt], lab_src_all[adapt]
    xc, sc = x_all[cand], lab_src_all[cand]
    oof = cv_oof(xa, ya, sa, rng)
    cv = {key: delta_e00(v, ya).mean() for key, v in oof.items()}
    s_dir = min(SMOOTHINGS, key=lambda s: cv[("direct", s)])
    s_tr = min(SMOOTHINGS, key=lambda s: cv[("transfer", s)])
    pred = {}
    pred["pw"] = paper_white_correct(sc, lab_src_all[white_idx], lab_tgt_all[white_idx])
    pred["direct"] = rbf_fit(xa, ya, s_dir)(xc / 100.0)
    pred["transfer"] = sc + rbf_fit(xa, ya - sa, s_tr)(xc / 100.0)
    cv_d, cv_t = cv[("direct", s_dir)], cv[("transfer", s_tr)]
    pred["cvsel"] = pred["direct"] if cv_d < cv_t else pred["transfer"]
    od, ot = oof[("direct", s_dir)], oof[("transfer", s_tr)]
    wcv = [delta_e00(w * od + (1 - w) * ot, ya).mean() for w in WGRID]
    w = WGRID[int(np.argmin(wcv))]
    pred["stack"] = w * pred["direct"] + (1 - w) * pred["transfer"]
    info = dict(cv_direct=cv_d, cv_transfer=cv_t, s_direct=s_dir, s_transfer=s_tr,
                w_stack=w, chose_direct=float(cv_d < cv_t))
    return pred, info


def choose(pred_cand, aims, feasible):
    """For each aim Lab (q,3) return index into candidates minimising predicted ΔE00
    among feasible candidates. feasible: (q, m) bool."""
    de = delta_e00(pred_cand[None, :, :], aims[:, None, :])
    de = np.where(feasible, de, np.inf)
    return de.argmin(1)


