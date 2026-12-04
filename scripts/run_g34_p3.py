"""G3.4 P3 on CRPC (results/G3_4_P3_PREREG.md). Usage: OMP_NUM_THREADS=1 python -I scripts/run_g34_p3.py SRC TGT [n_splits]"""
import functools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import run_g33 as g33  # noqa: E402
from cpc.color import delta_e00  # noqa: E402
from cpc.conformal import radius  # noqa: E402
from cpc.data import load_pair  # noqa: E402
from cpc.experiment import draw_adaptation, split_streams  # noqa: E402
from cpc.matched import mucal, mutopk  # noqa: E402
from cpc.models import fit_source  # noqa: E402
from cpc.ranking import (GPRLog, RidgeLog, colour_features, logz, predict_fixed, to_r_u_mu,  # noqa: E402
                         xd_training)
from cpc.selection import bh, cf_pvalues, selection_metrics  # noqa: E402

CHART, SEED0, TAU0, Q0 = 1588, 50_000, 2.0, 0.10
AS, NS = (0, 1, 50), (100, 200)
RANKERS = ("res_gpr", "res_rbf", "cmyk_ridge", "col_ridge")
TOPK = np.round(np.arange(0.01, 0.951, 0.01), 2)


def metrics(acc, zt):
    m = selection_metrics(acc, zt, TAU0, CHART)
    return {"R": m["R"], "fdp": m["fdp"], "reduction": m["reduction"], "power": m["power"], "empty": m["empty"]}


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n_splits = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    t0 = time.time()
    log = lambda m: print(f"[{time.time() - t0:7.1f}s] {src}->{tgt} {m}", flush=True)  # noqa: E731
    lp = functools.lru_cache(None)(load_pair)
    pair = lp(src, tgt)
    x = pair["cmyk"] / 100
    res = {}
    for b in ("rbf", "gpr"):
        log(f"  source OOF {b}")
        _, oof = fit_source(b, x, pair["lab_src"])
        res[b] = GPRLog().fit(x, logz(delta_e00(pair["lab_src"], oof))).predict(x)
    static, preds = {}, {}
    for A in (0, 1):
        preds[A], _ = predict_fixed(pair, A, None)
        log(f"  cross-domain rows A={A}")
        d = xd_training(lp, tgt, A)
        static[A] = {"res_gpr": res["gpr"], "res_rbf": res["rbf"],
                     "cmyk_ridge": RidgeLog().fit(d["x"], d["y"]).predict(x),
                     "col_ridge": RidgeLog().fit(d["f"], d["y"]).predict(colour_features(preds[A], pair["cmyk"]))}
    rows = []
    for s in range(n_splits):
        rng_jit, rng_ada, cal_seeds = split_streams(SEED0 + s)
        eps = rng_jit.uniform(0, 1, CHART)
        adapt50 = draw_adaptation(pair, 50, rng_ada)
        for A in AS:
            adapt = {0: np.array([], int), 1: np.array([pair["white_idx"]]), 50: adapt50}[A]
            g = np.random.default_rng()
            g.bit_generator.state = cal_seeds[A].bit_generator.state
            perm = g.permutation(np.setdiff1d(np.arange(CHART), adapt))
            if A == 50:
                pred, oof = predict_fixed(pair, 50, adapt)
                r50 = g33.a50_rankers(pair, adapt, pred, oof)
                rk = {k: r50[k] for k in RANKERS}
            else:
                pred, rk = preds[A], static[A]
            z = delta_e00(pair["lab_tgt"], pred)
            for name in RANKERS:
                r, u, mu = to_r_u_mu(*rk[name], TAU0)
                for N in NS:
                    cal, test = perm[:N], perm[N:]
                    zc, zt = z[cal], z[test]
                    base = {"pair": f"{src}->{tgt}", "A": A, "split": s, "N": N, "ranker": name,
                            "m": len(test), "oracle_safe_frac": float((zt < TAU0).mean())}
                    cov = {}
                    for kind, uu in (("global", np.ones_like(u)), ("norm", u)):
                        rad = radius(zc, uu[cal], uu[test], 0.10)
                        cov[f"cov_{kind}"] = float((zt <= rad).mean())
                        fin = np.isfinite(rad)
                        cov[f"rad_{kind}"] = float(rad[fin].mean()) if fin.any() else np.inf
                    p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], TAU0)
                    for q in g33.QS:
                        rows.append(dict(base, method="cfbh", param=q, **cov, **metrics(bh(p, q), zt)))
                        acc, _ = mucal(mu[cal], zc < TAU0, mu[test], q, mu)
                        rows.append(dict(base, method="mucal", param=q, **metrics(acc, zt)))
                    for k in TOPK:
                        rows.append(dict(base, method="mutopk", param=k, **metrics(mutopk(mu[test], k), zt)))
                    for t in g33.TS:
                        rows.append(dict(base, method="naive", param=t, **metrics(r[test] < t, zt)))
                    for a in g33.ALPHAS:
                        rows.append(dict(base, method="cpnorm", param=a,
                                         **metrics(radius(zc, u[cal], u[test], a) < TAU0, zt)))
                    safe_c = zc < TAU0
                    for q in g33.QS:
                        t_star = None
                        for t in g33.TS:
                            acc_c = r[cal] < t
                            if acc_c.sum() == 0 or (acc_c & ~safe_c).sum() / acc_c.sum() <= q:
                                t_star = t
                        acc = (r[test] < t_star) if t_star is not None else np.zeros(len(test), bool)
                        rows.append(dict(base, method="plugin", param=q, **metrics(acc, zt)))
        if (s + 1) % 50 == 0:
            log(f"split {s + 1}/{n_splits}")
    pd.DataFrame(rows).to_csv(ROOT / "results" / f"g34p3_matched_{src}_{tgt}.csv", index=False)
    log("finished")


if __name__ == "__main__":
    main()
