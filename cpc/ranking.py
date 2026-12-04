"""G3.2: reliability rankers for cfBH with the predicted Lab held fixed (see results/G3_2_PREREG.md).

Every ranker returns m(x) (predicted log(ΔE00 + 0.1)) and s(x) > 0, mapped to
    r(x)  = max(exp(m) - 0.1, 0)        predicted ΔE00 (naive rule, normalized-CP scale)
    mu(x) = expit((log(tau + 0.1) - m) / (2 s))
No ranker sees calibration or test labels of the evaluated target.
"""
import warnings

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from .color import delta_e00, paper_white_correct
from .models import adapt_residual, fit_source

OFF = 0.1
RANKERS_STATIC = ("res_poly", "res_rbf", "res_gpr", "colour", "xd")
RANKERS = ("random",) + RANKERS_STATIC + ("xd_adapt",)
OTHER = {"F51": ("PC10", "PC11"), "F52": ("PC10", "PC11"),
         "PC10": ("F51", "F52"), "PC11": ("F51", "F52")}
# CRPC targets learn from all four Fogra and APTEC directions (G3.4 P3 pre-registration).
OTHER_PAIRS = {t: [("F51", "F52"), ("F52", "F51"), ("PC10", "PC11"), ("PC11", "PC10")] for t in ("CR5", "CR6")}
XD_ADAPT_SEED = 0


def logz(z):
    return np.log(np.asarray(z) + OFF)


def to_r_u_mu(m, s, tau):
    r = np.maximum(np.exp(m) - OFF, 0.0)
    return r, np.maximum(r, 0.05), expit((np.log(tau + OFF) - m) / (2 * np.maximum(s, 1e-6)))


# ---- regressors on log error ---------------------------------------------------------

class GPRLog:
    def __init__(self, seed=0):
        k = ConstantKernel(1.0) * RBF([0.5] * 4, (1e-2, 1e2)) + WhiteKernel(0.1, (1e-4, 1e1))
        self.m = GaussianProcessRegressor(k, normalize_y=True, random_state=seed)

    def fit(self, x, y):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            self.m.fit(x, y)
        return self

    def predict(self, x):
        return self.m.predict(x, return_std=True)


class _ConstScale:
    """Wraps a point regressor; s = SD of its training residuals."""

    def fit(self, x, y):
        self._fit(x, y)
        self.s = float(np.std(y - self._pred(x))) or 1.0
        return self

    def predict(self, x):
        m = self._pred(x)
        return m, np.full(len(m), self.s)


class RidgeLog(_ConstScale):
    def __init__(self, degree=2, alpha=1.0):
        self.p = make_pipeline(PolynomialFeatures(degree), StandardScaler(), Ridge(alpha=alpha))

    def _fit(self, x, y):
        self.p.fit(x, y)

    def _pred(self, x):
        return self.p.predict(x)


class RBFLog(_ConstScale):
    def __init__(self, smoothing=1.0):
        self.smoothing = smoothing

    def _fit(self, x, y):
        self.f = RBFInterpolator(x, y, kernel="thin_plate_spline", smoothing=self.smoothing)

    def _pred(self, x):
        return self.f(x)


def colour_features(lab_pred, cmyk):
    lab = np.asarray(lab_pred, float)
    C = np.hypot(lab[:, 1], lab[:, 2])
    return np.column_stack([lab[:, 0], C, lab[:, 1], lab[:, 2], cmyk.sum(1) / 100.0])


# ---- fixed prediction (lookup-based) ---------------------------------------------------

def predict_fixed(pair, A, adapt):
    """Prediction shared by every ranker. Returns (pred on chart, OOF pred on adapt or None)."""
    x = pair["cmyk"] / 100
    src = pair["lab_src"]
    if A == 0:
        return src, None
    if A == 1:
        w = pair["white_idx"]
        return paper_white_correct(src, src[w], pair["lab_tgt"][w]), None
    pred, oof = adapt_residual(x, src, pair["lab_tgt"][adapt], adapt)
    return pred, oof


# ---- cross-domain residuals ------------------------------------------------------------

def xd_training(load_pair, tgt, A):
    """Residuals from the two directions of the *other* family at the same A.
    Returns (cmyk rows, colour-feature rows, log z rows) stacked over both directions, and
    the per-patch mean log z with its patch index (for the GPR on CMYK)."""
    if tgt in OTHER_PAIRS:
        pairs = OTHER_PAIRS[tgt]
    else:
        a, b = OTHER[tgt]
        pairs = ((a, b), (b, a))
    rows_x, rows_f, rows_y, per = [], [], [], []
    adapt = np.sort(np.random.default_rng(XD_ADAPT_SEED).choice(1588, 50, replace=False))
    for s, t in pairs:
        p = load_pair(s, t)
        pred, _ = predict_fixed(p, A, adapt if A == 50 else None)
        z = delta_e00(p["lab_tgt"], pred)
        keep = np.ones(1588, bool)
        if A == 50:
            keep[adapt] = False
        if A == 1:
            keep[p["white_idx"]] = False
        rows_x.append(p["cmyk"][keep] / 100)
        rows_f.append(colour_features(pred, p["cmyk"])[keep])
        rows_y.append(logz(z)[keep])
        per.append(np.where(keep, logz(z), np.nan))
        cmyk = p["cmyk"]
    mean = np.nanmean(np.vstack(per), 0)
    idx = np.nonzero(np.isfinite(mean))[0]
    return {"x": np.vstack(rows_x), "f": np.vstack(rows_f), "y": np.concatenate(rows_y),
            "x_mean": cmyk[idx] / 100, "y_mean": mean[idx]}


# ---- assembling the rankers -------------------------------------------------------------

def static_stage(pair, load_pair, tau, As=(0, 1, 50), log=print):
    """Rankers that do not depend on the split. Returns {A: {name: (m, s)}} plus the fitted
    cross-domain GPR per A (needed by xd_adapt)."""
    x = pair["cmyk"] / 100
    out = {A: {} for A in As}
    res = {}
    for b in ("poly", "rbf", "gpr"):
        log(f"  source OOF {b}")
        _, oof = fit_source(b, x, pair["lab_src"])
        res[b] = GPRLog().fit(x, logz(delta_e00(pair["lab_src"], oof))).predict(x)
    xd_models = {}
    for A in As:
        log(f"  cross-domain residuals A={A}")
        d = xd_training(load_pair, pair["tgt"], A)
        g = GPRLog().fit(d["x_mean"], d["y_mean"])
        xd_models[A] = g
        out[A]["xd"] = g.predict(x)
        if A <= 1:
            for b in ("poly", "rbf", "gpr"):
                out[A][f"res_{b}"] = res[b]
            pred, _ = predict_fixed(pair, A, None)
            out[A]["colour"] = RidgeLog().fit(d["f"], d["y"]).predict(colour_features(pred, pair["cmyk"]))
    return out, xd_models


def split_rankers(pair, A, adapt, static, xd_models, rng_random, pred=None, oof=None):
    """All rankers for one split. Returns {name: (m, s)}."""
    x = pair["cmyk"] / 100
    rk = {"random": None}
    if A <= 1:
        rk.update(static[A])
    else:
        xa = x[adapt]
        ya = logz(delta_e00(pair["lab_tgt"][adapt], oof))
        rk["res_poly"] = RidgeLog().fit(xa, ya).predict(x)
        rk["res_rbf"] = RBFLog().fit(xa, ya).predict(x)
        rk["res_gpr"] = GPRLog().fit(xa, ya).predict(x)
        feats = colour_features(pred, pair["cmyk"])
        rk["colour"] = RidgeLog().fit(feats[adapt], ya).predict(feats)
        rk["xd"] = static[A]["xd"]
        m_xd, _ = rk["xd"]
        g = GPRLog().fit(xa, ya - m_xd[adapt])
        mr, sr = g.predict(x)
        rk["xd_adapt"] = (m_xd + mr, sr)
    u = rng_random.uniform(0, 1, len(x))
    rk["random"] = (u, None)
    return rk


def ranker_r_u_mu(name, ms, tau):
    m, s = ms
    if name == "random":  # mu uniform, r constant (naive and normalized-CP baselines degenerate)
        r = np.ones_like(m)
        return r, r, m
    return to_r_u_mu(m, s, tau)
