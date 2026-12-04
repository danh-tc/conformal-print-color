"""G4: sparse refit, hybrid (sparse refit + cfBH) and colour groups (results/G4_PREREG.md).

Only labels of the sparse / adaptation set enter `sparse_predict` and `hybrid_stage`.
"""
import numpy as np
from scipy.interpolate import RBFInterpolator
from sklearn.model_selection import KFold

from .color import delta_e00
from .models import Residual, adapt_residual
from .ranking import RidgeLog, logz

CHART = 1588


def split_order(pair, seed):
    """One permutation of the non-white patches and the tie-break jitter, shared by all methods."""
    ss = np.random.SeedSequence(seed)
    s_perm, s_jit = ss.spawn(2)
    nonwhite = np.setdiff1d(np.arange(CHART), [pair["white_idx"]])
    return np.random.default_rng(s_perm).permutation(nonwhite), np.random.default_rng(s_jit).uniform(0, 1, CHART)


def sparse_predict(pair, idx, kind="ridge"):
    """Residual correction of the source lookup fitted on the measured patches idx only."""
    x = pair["cmyk"] / 100
    src = pair["lab_src"]
    resid = pair["lab_tgt"][idx] - src[idx]
    if kind == "ridge":
        return src + Residual().fit(x[idx], resid).predict(x)
    if kind == "rbf":
        return src + RBFInterpolator(x[idx], resid, kernel="thin_plate_spline", smoothing=1e-3)(x)
    raise ValueError(kind)


def hybrid_stage(pair, adapt, seed=0, kind="ridge"):
    """Sparse refit on `adapt` (ridge = G4 pre-registered; rbf = G4.3 exploratory) plus the frozen
    error ranker (ridge on 5-fold cross-fitted adaptation residuals). Returns (pred Lab, (m, s))."""
    x = pair["cmyk"] / 100
    if kind == "ridge":
        pred, oof = adapt_residual(x, pair["lab_src"], pair["lab_tgt"][adapt], adapt, seed=seed)
    else:
        pred = sparse_predict(pair, adapt, kind)
        oof = np.empty((len(adapt), 3))
        for tr, te in KFold(5, shuffle=True, random_state=seed).split(adapt):
            oof[te] = sparse_predict(pair, adapt[tr], kind)[adapt[te]]
    ya = logz(delta_e00(pair["lab_tgt"][adapt], oof))
    return pred, RidgeLog().fit(x[adapt], ya).predict(x)


def accepted_metrics(acc, zt, tau):
    """Metrics of an accepted subset of the test patches; measured = CHART - R."""
    acc = np.asarray(acc, bool)
    za = zt[acc]
    R = int(acc.sum())
    safe = zt < tau
    return {"R": R, "measured": CHART - R, "reduction": R / CHART,
            "fdp": float((za >= tau).mean()) if R else 0.0,
            "de_mean": float(za.mean()) if R else np.nan,
            "de_p95": float(np.percentile(za, 95)) if R else np.nan,
            "power": float((acc & safe).sum() / safe.sum()) if safe.any() else np.nan,
            "empty": R == 0}


def colour_groups(lab_pred, cmyk):
    """Group labels per patch (G4.2): dict name -> array of str."""
    L = lab_pred[:, 0]
    C = np.hypot(lab_pred[:, 1], lab_pred[:, 2])
    h = np.degrees(np.arctan2(lab_pred[:, 2], lab_pred[:, 1])) % 360
    tac = cmyk.sum(1)
    hue = np.where(C < 10, "near-neutral", np.array([f"h{int(k) * 60:03d}-{int(k) * 60 + 60:03d}"
                                                     for k in np.minimum(h // 60, 5)]))
    return {"L": np.select([L < 40, L < 70], ["dark<40", "mid40-70"], "light>=70"),
            "C": np.select([C < 10, C < 40], ["neutral<10", "medium10-40"], "saturated>=40"),
            "hue": hue,
            "TAC": np.select([tac < 100, tac < 200, tac < 300], ["0-100", "100-200", "200-300"], ">=300")}
