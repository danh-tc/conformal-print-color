"""Summarise G4.3 (exploratory). Usage: python -I scripts/summarize_g43.py N_SPLITS"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
NBOOT, CHART = 1000, 1588


def env(S, sb, F, M, idx, f):
    sf, hf, hm = S[idx].mean(0), F[idx].mean(0), M[idx].mean(0)
    ms = sb[sf <= f].min() if (sf <= f).any() else CHART
    mh = hm[hf <= f].min() if (hf <= f).any() else CHART
    return mh, ms


def main():
    n = sys.argv[1]
    pd.set_option("display.width", 250, "display.max_rows", 200)
    d = pd.concat([pd.read_csv(p) for p in sorted(RES.glob(f"g43_main_*_{n}.csv*"))])
    rng = np.random.default_rng(0)
    sel = d[d.method.str.contains("cfbh|mucal")]
    nom = sel.assign(gt=sel.fdp > sel.q).groupby(["pair", "method", "A", "N", "q"]).agg(
        measured=("measured", "mean"), FDR=("fdp", "mean"),
        FDR_se=("fdp", lambda x: x.std(ddof=1) / np.sqrt(len(x))), P95=("fdp", lambda x: np.percentile(x, 95)),
        PgtQ=("gt", "mean"), empty=("empty", "mean"), de_mean=("de_mean", "mean")).reset_index()
    nom["fdr_ok"] = nom.FDR <= nom.q + 2 * nom.FDR_se
    sp = d[d.method.str.startswith("sparse")].groupby(["pair", "method", "B"]).agg(
        FDP=("fdp", "mean"), de_mean=("de_mean", "mean"), de_p95=("de_p95", "mean")).reset_index()
    e1 = []
    for _, r in nom[nom.method == "rbf_cfbh"].iterrows():
        c = sp[(sp.pair == r.pair) & (sp.method == "sparse_rbf") & (sp.FDP <= r.FDR)]
        b = c.B.min() if len(c) else CHART
        e1.append({"pair": r.pair, "A": r.A, "N": r.N, "q": r.q, "measured": r.measured, "FDR": r.FDR,
                   "B_rbf_same_FDR": b, "extra": r.measured - b})
    e1 = pd.DataFrame(e1)
    e2 = []
    for pair, g in d.groupby("pair"):
        s = g[g.method.str.startswith("sparse")].assign(c=lambda x: x.method + x.B.astype(str))
        S = s.pivot(index="split", columns="c", values="fdp")
        sb = s.drop_duplicates("c").set_index("c").B.reindex(S.columns).values
        for hyb in ("rbf_cfbh", "ridge_cfbh", "rbf_mucal"):
            h = g[g.method == hyb].assign(c=lambda x: x.A.astype(str) + "_" + x.N.astype(str) + "_" + x.q.astype(str))
            F = h.pivot(index="split", columns="c", values="fdp")
            M = h.pivot(index="split", columns="c", values="measured").reindex(columns=F.columns)
            k = len(S)
            for f in (0.05, 0.10):
                mh, ms = env(S.values, sb, F.values, M.values, np.arange(k), f)
                bt = [np.subtract(*env(S.values, sb, F.values, M.values, rng.integers(0, k, k), f)) for _ in range(NBOOT)]
                e2.append({"pair": pair, "hybrid": hyb, "level": f, "meas_hybrid": mh, "meas_best_sparse": ms,
                           "delta": mh - ms, "lo": np.percentile(bt, 2.5), "hi": np.percentile(bt, 97.5)})
    e2 = pd.DataFrame(e2)
    p = e2[(e2.hybrid == "rbf_cfbh") & np.isclose(e2.level, 0.10)]
    e3 = bool(nom[nom.method == "rbf_cfbh"].fdr_ok.all())
    verdict = ("small overhead" if (p.delta <= 100).all() and e3 else
               "moderate overhead" if (p.delta <= 200).all() and e3 else "not useful")
    signal = bool((p.delta <= 200).any())
    out = pd.DataFrame([{"n_splits": n, "E3_rbf_cfbh_fdr_ok_all": e3, "signal_for_500": signal, "verdict": verdict}])
    for nm, df in (("nominal", nom), ("sparse", sp), ("extra", e1), ("envelope", e2), ("verdict", out)):
        df.to_csv(RES / f"g43_{nm}_{n}_summary.csv", index=False)
    print("== nominal q in {.05,.10}\n", nom[nom.q.isin([0.05, 0.10])].round(3).to_string(index=False))
    print("== sparse (selected B)\n", sp[sp.B.isin([25, 50, 75, 100, 125, 150, 200, 300, 400])].round(3).to_string(index=False))
    print("== E1 extra cost\n", e1[e1.q.isin([0.05, 0.10])].round(3).to_string(index=False))
    print("== E2 envelope\n", e2.round(2).to_string(index=False))
    print("== verdict\n", out.to_string(index=False))


if __name__ == "__main__":
    main()
