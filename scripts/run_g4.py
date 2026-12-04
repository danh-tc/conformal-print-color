"""G4 (results/G4_PREREG.md). Usage: OMP_NUM_THREADS=1 python -I scripts/run_g4.py SRC TGT [n_splits]
Outputs results/g4_main_SRC_TGT.csv (per split) and results/g4_groups_SRC_TGT.csv (G4.2, pooled)."""
import functools
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cpc.color import delta_e00  # noqa: E402
from cpc.data import load_pair  # noqa: E402
from cpc.matched import mucal  # noqa: E402
from cpc.ranking import RidgeLog, predict_fixed, to_r_u_mu, xd_training  # noqa: E402
from cpc.selection import bh, cf_pvalues  # noqa: E402
from cpc.sparse import CHART, accepted_metrics, colour_groups, hybrid_stage, sparse_predict, split_order  # noqa: E402

SEED0 = 60_000
TAUS, QS = (1.0, 2.0, 3.0), (0.02, 0.05, 0.10, 0.15, 0.20)
B_RIDGE = tuple(range(25, 1201, 25))
B_RBF = (50, 100, 200, 400, 800, 1200)
AS, NS = (50, 100, 200, 400), (50, 100, 200)
G42 = {("M4", 50, 100), ("M3", 1, 100)}  # (method, A, N) at q = 0.10, tau = 2


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n_splits = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    t0 = time.time()
    log = lambda m: print(f"[{time.time() - t0:7.1f}s] {src}->{tgt} {m}", flush=True)  # noqa: E731
    lp = functools.lru_cache(None)(load_pair)
    pair = lp(src, tgt)
    x, lab = pair["cmyk"] / 100, pair["lab_tgt"]
    # M1 and M3 static parts (no target label except the paper white for M1b / M3)
    pred1, _ = predict_fixed(pair, 1, None)
    d = xd_training(lp, tgt, 1)
    ms3 = RidgeLog().fit(d["x"], d["y"]).predict(x)
    z0, z1 = delta_e00(lab, pair["lab_src"]), delta_e00(lab, pred1)
    white = pair["white_idx"]
    groups = {"M3": colour_groups(pred1, pair["cmyk"])}
    pooled = defaultdict(lambda: {"n": 0, "acc": 0, "unsafe": 0, "safe": 0, "z": []})
    rows = []
    pr = f"{src}->{tgt}"

    def add(method, A, N, B, tau, q, acc, zt):
        rows.append(dict(pair=pr, split=s, method=method, A=A, N=N, B=B, tau=tau, q=q, **accepted_metrics(acc, zt, tau)))

    def select(method, A, N, z, mu_by_tau, eps, cal, test, pred_groups):
        for tau in TAUS:
            mu = mu_by_tau[tau]
            zc, zt = z[cal], z[test]
            p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], tau)
            for q in QS:
                acc = bh(p, q)
                add(method, A, N, np.nan, tau, q, acc, zt)
                if method == "M4":
                    add("M5", A, N, np.nan, tau, q, mucal(mu[cal], zc < tau, mu[test], q, mu)[0], zt)
                if (method, A, N) in G42 and tau == 2.0 and q == 0.10:
                    for gname, lab_g in pred_groups.items():
                        for g in np.unique(lab_g[test]):
                            sel = lab_g[test] == g
                            st = pooled[(method, gname, g)]
                            st["n"] += int(sel.sum())
                            st["safe"] += int((zt[sel] < tau).sum())
                            st["acc"] += int(acc[sel].sum())
                            st["unsafe"] += int((acc[sel] & (zt[sel] >= tau)).sum())
                            st["z"].append(zt[sel & acc])

    mu3 = {t: to_r_u_mu(*ms3, t)[2] for t in TAUS}
    for s in range(n_splits):
        perm, eps = split_order(pair, SEED0 + s)
        allidx = np.arange(CHART)
        for tau in TAUS:  # M1: accept every patch not measured
            add("M1a", 0, 0, 0, tau, np.nan, np.ones(CHART, bool), z0)
            add("M1b", 1, 0, 1, tau, np.nan, np.ones(CHART - 1, bool), np.delete(z1, white))
        for kind, Bs in (("M2r", B_RIDGE), ("M2k", B_RBF)):
            for B in Bs:
                meas = perm[:B]
                rest = np.setdiff1d(allidx, meas)
                z = delta_e00(lab[rest], sparse_predict(pair, meas, "ridge" if kind == "M2r" else "rbf")[rest])
                for tau in TAUS:
                    add(kind, 0, 0, B, tau, np.nan, np.ones(len(rest), bool), z)
        for N in NS:  # M3: paper white + calibration from the same permutation
            select("M3", 1, N, z1, mu3, eps, perm[:N], perm[N:], groups["M3"])
        for A in AS:
            adapt = np.sort(perm[:A])
            pred, ms = hybrid_stage(pair, adapt)
            z = delta_e00(lab, pred)
            mu = {t: to_r_u_mu(*ms, t)[2] for t in TAUS}
            gp = colour_groups(pred, pair["cmyk"]) if A == 50 else None
            for N in NS:
                select("M4", A, N, z, mu, eps, perm[A:A + N], perm[A + N:], gp)
        if (s + 1) % 25 == 0:
            log(f"split {s + 1}/{n_splits}")
    pd.DataFrame(rows).to_csv(ROOT / "results" / f"g4_main_{src}_{tgt}.csv", index=False)
    g = []
    for (method, gname, grp), st in sorted(pooled.items()):
        za = np.concatenate(st["z"]) if st["z"] else np.array([])
        g.append({"pair": pr, "method": method, "feature": gname, "group": grp, "n_test_patch_splits": st["n"],
                  "accept_rate": st["acc"] / max(st["n"], 1), "oracle_safe": st["safe"] / max(st["n"], 1),
                  "false_accept_prop": st["unsafe"] / max(st["acc"], 1),
                  "de_mean_acc": float(za.mean()) if len(za) else np.nan,
                  "de_p95_acc": float(np.percentile(za, 95)) if len(za) else np.nan, "n_splits": n_splits})
    pd.DataFrame(g).to_csv(ROOT / "results" / f"g4_groups_{src}_{tgt}.csv", index=False)
    log("finished")


if __name__ == "__main__":
    main()
