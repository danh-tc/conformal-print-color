"""G3.4 P1-P2 (results/G3_4_PREREG.md). Usage: OMP_NUM_THREADS=1 python -I scripts/run_g34.py SRC TGT [n_splits]"""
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
from cpc.ranking import logz, predict_fixed, to_r_u_mu, xd_training  # noqa: E402
from cpc.selection import bh, cf_pvalues, selection_metrics  # noqa: E402

CHART = 1588
SEED0 = 40_000
TAU0, Q0 = 2.0, 0.10
REVERSE = {("F51", "F52"): ("F52", "F51"), ("F52", "F51"): ("F51", "F52"),
           ("PC10", "PC11"): ("PC11", "PC10"), ("PC11", "PC10"): ("PC10", "PC11")}
P1_RANKERS = ("res_gpr", "res_rbf", "col_ridge", "cmyk_ridge")
SENS_RANKERS = ("res_gpr", "col_ridge", "cmyk_ridge")
ABL = ("cmyk_gpr", "cmyk_gpr_std", "col_gpr", "cmyk_ridge", "col_ridge")
STRESS_RANKERS = ("res_gpr", "cmyk_ridge")
TOPK = np.round(np.arange(0.01, 0.951, 0.01), 2)
SIGMAS = (0.3, 0.6)


def metrics(acc, zt, tau=TAU0):
    m = selection_metrics(acc, zt, tau, CHART)
    return {"R": m["R"], "fdp": m["fdp"], "reduction": m["reduction"], "power": m["power"], "empty": m["empty"]}


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n_splits = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    A = g33.PRIMARY_A[tgt]
    t0 = time.time()
    log = lambda m: print(f"[{time.time() - t0:7.1f}s] {src}->{tgt} {m}", flush=True)  # noqa: E731
    lp = functools.lru_cache(None)(load_pair)
    pair = lp(src, tgt)
    rev = lp(*REVERSE[(src, tgt)])
    x = pair["cmyk"] / 100
    tac = pair["cmyk"].sum(1)
    if A == 1:
        pred, _ = predict_fixed(pair, 1, None)
        static = g33.static_rankers(pair, lp, 1, pred, log)
        d = xd_training(lp, tgt, 1)
        log("  cmyk_gpr_std on cross-domain rows")
        static["cmyk_gpr_std"] = g33.GPRScaled().fit(d["x"], d["y"]).predict(x)
        pred_rev, _ = predict_fixed(rev, 1, None)
    rows_p1, rows_sens, rows_abl, rows_st = [], [], [], []
    tag = {"pair": f"{src}->{tgt}", "A": A}
    for s in range(n_splits):
        rng_jit, rng_ada, cal_seeds = split_streams(SEED0 + s)
        rng_noise = np.random.default_rng(np.random.SeedSequence(SEED0 + s, spawn_key=(9,)))
        eps = rng_jit.uniform(0, 1, CHART)
        adapt = draw_adaptation(pair, A, rng_ada)
        pool = np.setdiff1d(np.arange(CHART), adapt)
        perm = cal_seeds[A].permutation(pool)
        if A == 50:
            pred, oof = predict_fixed(pair, 50, adapt)
            rk = g33.a50_rankers(pair, adapt, pred, oof)
            ya = logz(delta_e00(pair["lab_tgt"][adapt], oof))
            rk["cmyk_gpr_std"] = g33.GPRScaled().fit(x[adapt], ya).predict(x)
            pred_rev, _ = predict_fixed(rev, 50, adapt)
        else:
            rk = static
        z = delta_e00(pair["lab_tgt"], pred)
        z_rev = delta_e00(rev["lab_tgt"], pred_rev)
        # measurement noise drawn once per split, shared by every ranker (paired)
        noisy_z = {sg: delta_e00(pair["lab_tgt"] + rng_noise.normal(0, sg, (CHART, 3)), pred) for sg in SIGMAS}
        for name in sorted(set(P1_RANKERS) | set(SENS_RANKERS) | set(ABL) | set(STRESS_RANKERS)):
            m_, s_ = rk[name]
            r, u, mu = to_r_u_mu(m_, s_, TAU0)
            for N in g33.NS_SENS:
                cal, test = perm[:N], perm[N:]
                zc, zt = z[cal], z[test]
                base = dict(tag, split=s, N=N, ranker=name, m=len(test),
                            oracle_safe_frac=float((zt < TAU0).mean()))
                main_n = N in g33.NS_MAIN
                # ---- P2a ablation ----
                if name in ABL and main_n:
                    p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], TAU0)
                    rows_abl.append(dict(base, **metrics(bh(p, Q0), zt)))
                # ---- P1 matched-FDR / same-score ----
                if name in P1_RANKERS and main_n:
                    p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], TAU0)
                    for q in g33.QS:
                        rows_p1.append(dict(base, method="cfbh", param=q, **metrics(bh(p, q), zt)))
                        acc, c = mucal(mu[cal], zc < TAU0, mu[test], q, mu)
                        rows_p1.append(dict(base, method="mucal", param=q, thr=c, **metrics(acc, zt)))
                    for k in TOPK:
                        rows_p1.append(dict(base, method="mutopk", param=k, **metrics(mutopk(mu[test], k), zt)))
                    for t in g33.TS:
                        rows_p1.append(dict(base, method="naive", param=t, **metrics(r[test] < t, zt)))
                    for a in g33.ALPHAS:
                        rad = radius(zc, u[cal], u[test], a)
                        rows_p1.append(dict(base, method="cpnorm", param=a, **metrics(rad < TAU0, zt)))
                    safe_c = zc < TAU0
                    for q in g33.QS:
                        t_star = None
                        for t in g33.TS:
                            acc_c = r[cal] < t
                            if acc_c.sum() == 0 or (acc_c & ~safe_c).sum() / acc_c.sum() <= q:
                                t_star = t
                        acc = (r[test] < t_star) if t_star is not None else np.zeros(len(test), bool)
                        rows_p1.append(dict(base, method="plugin", param=q, **metrics(acc, zt)))
                # ---- sensitivity ----
                if name in SENS_RANKERS:
                    for tau in g33.SENS_TAU:
                        _, _, mu_t = to_r_u_mu(m_, s_, tau)
                        p = cf_pvalues(zc, mu_t[cal], eps[cal], mu_t[test], eps[test], tau)
                        for q in g33.SENS_Q:
                            rows_sens.append(dict(base, tau=tau, q=q, oracle_tau=float((zt < tau).mean()),
                                                  **metrics(bh(p, q), zt, tau)))
            # ---- P2b stress (N = 100) ----
            if name in STRESS_RANKERS:
                N = 100
                cal, test = perm[:N], perm[N:]
                scen = {"S0": (z[cal], z[test], cal, test),
                        "S1_wrong_condition": (z_rev[cal], z[test], cal, test)}
                low = pool[np.lexsort((pool, tac[pool]))][:N]
                rest = np.setdiff1d(pool, low)
                scen["S2_lowest_TAC"] = (z[low], z[rest], low, rest)
                for sg in SIGMAS:
                    noisy = noisy_z[sg]
                    scen[f"S3a_noise_both_{sg}"] = (noisy[cal], noisy[test], cal, test)
                    scen[f"S3b_noise_test_{sg}"] = (z[cal], noisy[test], cal, test)
                for sc, (zc_, zt_, c_, t_) in scen.items():
                    p = cf_pvalues(zc_, mu[c_], eps[c_], mu[t_], eps[t_], TAU0)
                    rows_st.append(dict(tag, split=s, N=N, ranker=name, scenario=sc,
                                        oracle_safe_frac=float((zt_ < TAU0).mean()),
                                        **metrics(bh(p, Q0), zt_)))
        if (s + 1) % 50 == 0:
            log(f"split {s + 1}/{n_splits}")
    out = ROOT / "results"
    for nm, rows in (("matched", rows_p1), ("sens", rows_sens), ("ablation", rows_abl), ("stress", rows_st)):
        pd.DataFrame(rows).to_csv(out / f"g34_{nm}_{src}_{tgt}.csv", index=False)
    log("finished")


if __name__ == "__main__":
    main()
