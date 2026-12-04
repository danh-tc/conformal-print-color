"""G3.3 (results/G3_3_PREREG.md): feature ablation, matched-FDR grids, sensitivity.
Usage: OMP_NUM_THREADS=1 python -I scripts/run_g33.py SRC TGT [n_splits]"""
import functools
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.exceptions import ConvergenceWarning  # noqa: E402
from sklearn.gaussian_process import GaussianProcessRegressor  # noqa: E402
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from cpc.color import delta_e00  # noqa: E402
from cpc.conformal import radius  # noqa: E402
from cpc.data import load_pair  # noqa: E402
from cpc.experiment import draw_adaptation, make_split, split_streams  # noqa: E402
from cpc.models import fit_source  # noqa: E402
from cpc.ranking import (GPRLog, RBFLog, RidgeLog, colour_features, logz, predict_fixed,  # noqa: E402
                         to_r_u_mu, xd_training)
from cpc.selection import bh, cf_pvalues, selection_metrics  # noqa: E402

CHART = 1588
PRIMARY_A = {"F51": 50, "F52": 50, "PC10": 1, "PC11": 1}
SEED0 = 30_000
TAU0, Q0 = 2.0, 0.10
NS_MAIN = (100, 200)
NS_SENS = (20, 50, 100, 200)
QS = (0.02, 0.05, 0.10, 0.15, 0.20, 0.30)
TS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
ALPHAS = (0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50)
SENS_Q = (0.05, 0.10, 0.20)
SENS_TAU = (1.0, 2.0, 3.0)
ABLATION = ("cmyk_ridge", "cmyk_gpr", "col_ridge", "col_gpr")
MATCHED = ("res_gpr", "res_rbf", "col_ridge")
SENS = ("res_gpr", "col_ridge")


class GPRScaled:
    """GPR with standardized inputs and ARD over all input dimensions (colour features)."""

    def fit(self, X, y):
        self.sc = StandardScaler().fit(X)
        d = X.shape[1]
        k = ConstantKernel(1.0) * RBF([1.0] * d, (1e-2, 1e2)) + WhiteKernel(0.1, (1e-4, 1e1))
        self.m = GaussianProcessRegressor(k, normalize_y=True, random_state=0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            self.m.fit(self.sc.transform(X), y)
        return self

    def predict(self, X):
        return self.m.predict(self.sc.transform(X), return_std=True)


def static_rankers(pair, lp, A, pred, log):
    """A = 1: rankers fixed for all splits. Returns {name: (m, s)}."""
    x = pair["cmyk"] / 100
    out = {}
    for b in ("rbf", "gpr"):
        log(f"  source OOF {b}")
        _, oof = fit_source(b, x, pair["lab_src"])
        out[f"res_{b}"] = GPRLog().fit(x, logz(delta_e00(pair["lab_src"], oof))).predict(x)
    d = xd_training(lp, pair["tgt"], A)
    f_eval = colour_features(pred, pair["cmyk"])
    log("  ablation fits on cross-domain rows")
    out["cmyk_ridge"] = RidgeLog().fit(d["x"], d["y"]).predict(x)
    out["cmyk_gpr"] = GPRLog().fit(d["x"], d["y"]).predict(x)
    out["col_ridge"] = RidgeLog().fit(d["f"], d["y"]).predict(f_eval)
    out["col_gpr"] = GPRScaled().fit(d["f"], d["y"]).predict(f_eval)
    return out


def a50_rankers(pair, adapt, pred, oof):
    x = pair["cmyk"] / 100
    xa = x[adapt]
    ya = logz(delta_e00(pair["lab_tgt"][adapt], oof))
    f = colour_features(pred, pair["cmyk"])
    g = GPRLog().fit(xa, ya).predict(x)
    return {"cmyk_ridge": RidgeLog().fit(xa, ya).predict(x), "cmyk_gpr": g, "res_gpr": g,
            "res_rbf": RBFLog().fit(xa, ya).predict(x),
            "col_ridge": RidgeLog().fit(f[adapt], ya).predict(f),
            "col_gpr": GPRScaled().fit(f[adapt], ya).predict(f)}


def sel(acc, zt, tau):
    m = selection_metrics(acc, zt, tau, CHART)
    return m["R"], m["fdp"], m["reduction"], m["power"], m["empty"]


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n_splits = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    A = PRIMARY_A[tgt]
    t0 = time.time()
    log = lambda m: print(f"[{time.time() - t0:7.1f}s] {src}->{tgt} {m}", flush=True)  # noqa: E731
    lp = functools.lru_cache(None)(load_pair)
    pair = lp(src, tgt)
    if A == 1:
        pred, _ = predict_fixed(pair, 1, None)
        static = static_rankers(pair, lp, 1, pred, log)
    rows_a, rows_b, rows_c = [], [], []
    tag = {"pair": f"{src}->{tgt}", "A": A}
    for s in range(n_splits):
        rng_jit, rng_ada, cal_seeds = split_streams(SEED0 + s)
        eps = rng_jit.uniform(0, 1, CHART)
        adapt = draw_adaptation(pair, A, rng_ada)
        state = cal_seeds[A].bit_generator.state
        g = np.random.default_rng()
        g.bit_generator.state = state
        _, cal_all, _ = make_split(pair, A, max(NS_SENS), g, adapt=adapt)
        # the same permutation for every N: first N -> calibration, rest -> test
        g = np.random.default_rng()
        g.bit_generator.state = state
        perm = g.permutation(np.setdiff1d(np.arange(CHART), adapt))
        assert np.array_equal(perm[:max(NS_SENS)], cal_all)
        if A == 50:
            pred, oof = predict_fixed(pair, 50, adapt)
            rk = a50_rankers(pair, adapt, pred, oof)
        else:
            rk = static
        z = delta_e00(pair["lab_tgt"], pred)
        for name in set(ABLATION) | set(MATCHED) | set(SENS):
            m_, s_ = rk[name]
            for N in NS_SENS:
                cal, test = perm[:N], perm[N:]
                zc, zt = z[cal], z[test]
                base = dict(tag, split=s, N=N, ranker=name, m=len(test),
                            oracle_safe_frac=float((zt < TAU0).mean()))
                # ---- Part C: sensitivity (also supplies part A at q=0.1, tau=2) ----
                if name in SENS or (name in ABLATION and N in NS_MAIN):
                    r0, u0, _ = to_r_u_mu(m_, s_, TAU0)
                    cov = {}
                    if name in SENS:
                        for a in (0.10, 0.05):
                            for kind, uu in (("global", np.ones_like(u0)), ("norm", u0)):
                                rad = radius(zc, uu[cal], uu[test], a)
                                cov[f"cov_{kind}_{a}"] = float((zt <= rad).mean())
                                fin = np.isfinite(rad)
                                cov[f"rad_{kind}_{a}"] = float(rad[fin].mean()) if fin.any() else np.inf
                    for tau in SENS_TAU:
                        _, _, mu = to_r_u_mu(m_, s_, tau)
                        p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], tau)
                        for q in SENS_Q:
                            if name not in SENS and not (tau == TAU0 and q == Q0):
                                continue
                            R, fdp, red, pw, emp = sel(bh(p, q), zt, tau)
                            row = dict(base, tau=tau, q=q, R=R, fdp=fdp, reduction=red, power=pw,
                                       empty=emp, oracle_tau=float((zt < tau).mean()), **cov)
                            if name in ABLATION and N in NS_MAIN and tau == TAU0 and q == Q0:
                                rows_a.append(row)
                            if name in SENS:
                                rows_c.append(row)
                # ---- Part B: matched-FDR grids (tau = 2, N in NS_MAIN) ----
                if name in MATCHED and N in NS_MAIN:
                    r, u, mu = to_r_u_mu(m_, s_, TAU0)
                    p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], TAU0)
                    for q in QS:
                        R, fdp, red, *_ = sel(bh(p, q), zt, TAU0)
                        rows_b.append(dict(base, method="cfbh", param=q, R=R, fdp=fdp, reduction=red))
                    for t in TS:
                        R, fdp, red, *_ = sel(r[test] < t, zt, TAU0)
                        rows_b.append(dict(base, method="naive", param=t, R=R, fdp=fdp, reduction=red))
                    for a in ALPHAS:
                        rad = radius(zc, u[cal], u[test], a)
                        R, fdp, red, *_ = sel(rad < TAU0, zt, TAU0)
                        rows_b.append(dict(base, method="cpnorm", param=a, R=R, fdp=fdp, reduction=red))
                    safe_c = zc < TAU0
                    for q in QS:
                        t_star = None
                        for t in TS:  # calibration labels only
                            acc_c = r[cal] < t
                            if acc_c.sum() == 0 or (acc_c & ~safe_c).sum() / acc_c.sum() <= q:
                                t_star = t
                        acc = (r[test] < t_star) if t_star is not None else np.zeros(len(test), bool)
                        R, fdp, red, *_ = sel(acc, zt, TAU0)
                        rows_b.append(dict(base, method="plugin", param=q, R=R, fdp=fdp, reduction=red,
                                           t_star=t_star if t_star is not None else np.nan))
        if (s + 1) % 50 == 0:
            log(f"split {s + 1}/{n_splits}")
    out = ROOT / "results"
    for nm, rows in (("ablation", rows_a), ("matched", rows_b), ("sens", rows_c)):
        pd.DataFrame(rows).to_csv(out / f"g33_{nm}_{src}_{tgt}.csv", index=False)
    log("finished")


if __name__ == "__main__":
    main()
