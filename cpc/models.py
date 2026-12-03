"""Base models (CMYK -> CIELAB), residual adaptation and the error model.

All hyperparameters are prespecified here; nothing is tuned on target labels.
Inputs are CMYK / 100.
"""
import warnings

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.special import expit
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

BASES = ("lookup", "poly", "rbf", "gpr", "mlp")


class _Poly:
    def __init__(self, degree=4, alpha=1e-3):
        self.m = make_pipeline(PolynomialFeatures(degree), StandardScaler(), Ridge(alpha=alpha))

    def fit(self, x, y):
        self.m.fit(x, y)
        return self

    def predict(self, x):
        return self.m.predict(x)


class _RBF:
    def __init__(self, smoothing=1e-3):
        self.smoothing = smoothing

    def fit(self, x, y):
        self.f = RBFInterpolator(x, y, kernel="thin_plate_spline", smoothing=self.smoothing)
        return self

    def predict(self, x):
        return self.f(x)


class _GPR:
    def __init__(self, seed=0):
        k = ConstantKernel(1.0) * RBF(length_scale=[0.5] * 4, length_scale_bounds=(1e-2, 1e2)) \
            + WhiteKernel(1e-3, noise_level_bounds=(1e-8, 1e0))
        self.m = GaussianProcessRegressor(k, normalize_y=True, n_restarts_optimizer=0, random_state=seed)

    def fit(self, x, y):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            self.m.fit(x, y)
        return self

    def predict(self, x):
        return self.m.predict(x)


class _MLP:
    def __init__(self, seed=0):
        self.sx, self.sy = StandardScaler(), StandardScaler()
        self.m = MLPRegressor(hidden_layer_sizes=(64, 64), activation="tanh", solver="lbfgs", alpha=1e-4,
                              max_iter=5000, random_state=seed)

    def fit(self, x, y):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            self.m.fit(self.sx.fit_transform(x), self.sy.fit_transform(y))
        return self

    def predict(self, x):
        return self.sy.inverse_transform(self.m.predict(self.sx.transform(x)))


def make_model(name, seed=0):
    return {"poly": _Poly, "rbf": _RBF, "gpr": lambda: _GPR(seed), "mlp": lambda: _MLP(seed)}[name]()


def fit_source(name, x, lab_src, n_folds=5, seed=0):
    """Fit a base model on all source labels and return (full-chart prediction, source OOF prediction).
    Source labels of every CMYK are legitimate inputs (G1 audit §3)."""
    full = make_model(name, seed).fit(x, lab_src).predict(x)
    oof = np.empty_like(lab_src)
    for tr, te in KFold(n_folds, shuffle=True, random_state=seed).split(x):
        oof[te] = make_model(name, seed).fit(x[tr], lab_src[tr]).predict(x[te])
    return full, oof


class Residual:
    """Residual adaptation on A target labels: Lab_tgt - base_pred ~ ridge on degree-2 CMYK features."""

    def __init__(self, alpha=1.0):
        self.m = make_pipeline(PolynomialFeatures(2), StandardScaler(), Ridge(alpha=alpha))

    def fit(self, x, resid):
        self.m.fit(x, resid)
        return self

    def predict(self, x):
        return self.m.predict(x)


class ErrorModel:
    """Predicts the ΔE00 magnitude r(x) from labelled residuals that are disjoint from
    calibration and test. GPR on log(Z + 0.1). Provides
      u(x)  = max(r(x), 0.05)                      (normalized CP scale)
      mu(x) = expit((log(tau+0.1) - m(x)) / (2 s(x)))  in (0, 1)  (cfBH ranking; monotone in z-score)
    """

    def __init__(self, seed=0):
        k = ConstantKernel(1.0) * RBF([0.5] * 4, (1e-2, 1e2)) + WhiteKernel(0.1, (1e-4, 1e1))
        self.m = GaussianProcessRegressor(k, normalize_y=True, random_state=seed)

    def fit(self, x, z):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            self.m.fit(x, np.log(np.asarray(z) + 0.1))
        return self

    def predict(self, x, tau):
        m, s = self.m.predict(x, return_std=True)
        r = np.maximum(np.exp(m) - 0.1, 0.0)
        u = np.maximum(r, 0.05)
        mu = expit((np.log(tau + 0.1) - m) / (2 * np.maximum(s, 1e-6)))
        return r, u, mu


def adapt_residual(x, base_pred, lab_tgt_adapt, adapt_idx, n_folds=5, seed=0):
    """A = 50: fit residual correction on the adaptation set only.
    Returns (adapted prediction on the whole chart, cross-fitted OOF adapted prediction on adapt_idx)."""
    xa = x[adapt_idx]
    ra = lab_tgt_adapt - base_pred[adapt_idx]
    pred = base_pred + Residual().fit(xa, ra).predict(x)
    oof = np.empty_like(lab_tgt_adapt)
    for tr, te in KFold(n_folds, shuffle=True, random_state=seed).split(xa):
        oof[te] = base_pred[adapt_idx][te] + Residual().fit(xa[tr], ra[tr]).predict(xa[te])
    return pred, oof
