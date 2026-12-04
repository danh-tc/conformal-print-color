"""Summarise G3.4 P1-P2 per results/G3_4_PREREG.md. Usage: python -I scripts/summarize_g34.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
sys.path.insert(0, str(ROOT))
from cpc.matched import raw_files  # noqa: E402

Q, LEVELS, B = 0.10, (0.05, 0.10), 1000
DEPLOYABLE = ("naive", "cpnorm", "plugin", "mucal")


def load(kind):
    return pd.concat([pd.read_csv(p) for p in raw_files(RES, "g34", kind)])


def ci(x):
    x = np.asarray(x, float)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x))
    return m, m - 1.96 * se, m + 1.96 * se


def nominal(d):
    out = []
    for (pair, N, rk), g in d.groupby(["pair", "N", "ranker"], sort=False):
        a = g[(g.method == "cfbh") & np.isclose(g.param, Q)].set_index("split")
        b = g[(g.method == "mucal") & np.isclose(g.param, Q)].set_index("split")
        r = {"pair": pair, "N": N, "ranker": rk}
        for nm, h in (("cfbh", a), ("mucal", b)):
            r.update({f"{nm}_FDR": h.fdp.mean(), f"{nm}_FDR_se": h.fdp.std(ddof=1) / np.sqrt(len(h)),
                      f"{nm}_P95": np.percentile(h.fdp, 95), f"{nm}_PgtQ": (h.fdp > Q).mean(),
                      f"{nm}_R": h.reduction.mean(), f"{nm}_power": h.power.mean(), f"{nm}_empty": h["empty"].mean()})
        m, lo, hi = ci(a.reduction - b.reduction)
        r.update({"cfbh-mucal_R": m, "lo": lo, "hi": hi})
        out.append(r)
    return pd.DataFrame(out)


def matched(d, rng):
    out = []
    for (pair, N, rk), g in d.groupby(["pair", "N", "ranker"], sort=False):
        keys = list(g.groupby(["method", "param"]).groups)
        fd = g.pivot_table(index=["method", "param"], columns="split", values="fdp").loc[keys].to_numpy()
        rd = g.pivot_table(index=["method", "param"], columns="split", values="reduction").loc[keys].to_numpy()
        meth = np.array([k[0] for k in keys])
        n = fd.shape[1]

        def env(idx):
            mf, mr = fd[:, idx].mean(1), rd[:, idx].mean(1)
            return {(mt, f): (mr[(meth == mt) & (mf <= f)].max() if ((meth == mt) & (mf <= f)).any() else 0.0)
                    for mt in ("cfbh", "mutopk") + DEPLOYABLE for f in LEVELS}

        full = env(np.arange(n))
        boots = [env(rng.integers(0, n, n)) for _ in range(B)]
        for f in LEVELS:
            r = {"pair": pair, "N": N, "ranker": rk, "level": f,
                 **{f"env_{mt}": full[(mt, f)] for mt in ("cfbh", "mutopk") + DEPLOYABLE}}
            for other in ("mucal", "mutopk"):
                dd = np.array([b[("cfbh", f)] - b[(other, f)] for b in boots])
                r[f"cfbh-{other}"] = full[("cfbh", f)] - full[(other, f)]
                r[f"lo_{other}"], r[f"hi_{other}"] = np.percentile(dd, [2.5, 97.5])
            best = max(DEPLOYABLE, key=lambda mt: full[(mt, f)])
            r["best_deployable_baseline"] = best
            r["cfbh-best"] = full[("cfbh", f)] - full[(best, f)]
            out.append(r)
    return pd.DataFrame(out)


def decision(nom, mat):
    PRIMARY_N = (100, 200)
    res = []
    for rk in nom.ranker.unique():
        m10 = mat[(mat.ranker == rk) & (mat.level == 0.10)]
        better = all((m10[m10.N == N].lo_mucal > 0).sum() >= 3 for N in PRIMARY_N)
        nm = nom[nom.ranker == rk]
        worse_ctrl = ((nm.mucal_FDR > Q + 2 * nm.mucal_FDR_se) | (nm.mucal_PgtQ >= nm.cfbh_PgtQ + 0.05))
        n_dir = nm[worse_ctrl].pair.nunique()
        verdict = ("cfBH better at matched FDR" if better else
                   "cfBH equal but better FDR control" if n_dir >= 2 else "trade-off")
        res.append({"ranker": rk, "matched_better_all_N": better, "dirs_mucal_worse_control": n_dir, "verdict": verdict})
    return pd.DataFrame(res)


def ablation(d):
    out = []
    for (pair, N), g in d.groupby(["pair", "N"], sort=False):
        w = g.pivot(index="split", columns="ranker", values="reduction")
        f = g.pivot(index="split", columns="ranker", values="fdp")
        r = {"pair": pair, "N": N, **{f"R_{k}": w[k].mean() for k in w}, **{f"FDR_{k}": f[k].mean() for k in f}}
        for a, b in (("col_gpr", "cmyk_gpr_std"), ("col_ridge", "cmyk_ridge"), ("cmyk_gpr_std", "cmyk_gpr")):
            m, lo, hi = ci(w[a] - w[b])
            r[f"{a}-{b}"], r[f"lo_{a}-{b}"], r[f"hi_{a}-{b}"] = m, lo, hi
        r["colour_contributes"] = bool(r["lo_col_gpr-cmyk_gpr_std"] > 0 and r["lo_col_ridge-cmyk_ridge"] > 0)
        out.append(r)
    return pd.DataFrame(out)


def stress(d):
    return d.groupby(["pair", "ranker", "scenario"], sort=False).agg(
        oracle=("oracle_safe_frac", "mean"), FDR=("fdp", "mean"),
        FDR_se=("fdp", lambda x: x.std(ddof=1) / np.sqrt(len(x))),
        P95=("fdp", lambda x: np.percentile(x, 95)), PgtQ=("fdp", lambda x: (x > Q).mean()),
        R1588=("reduction", "mean"), power=("power", "mean"), empty=("empty", "mean")).reset_index()


def main():
    pd.set_option("display.width", 260, "display.max_columns", 50, "display.max_rows", 500)
    dm = load("matched")
    nom, mat = nominal(dm), matched(dm, np.random.default_rng(0))
    dec = decision(nom, mat)
    abl, st = ablation(load("ablation")), stress(load("stress"))
    ds = load("sens")
    se = ds.groupby(["pair", "ranker", "N", "q", "tau"], sort=False).apply(
        lambda g: pd.Series({"oracle": g.oracle_tau.mean(), "FDR": g.fdp.mean(),
                             "P95": np.percentile(g.fdp, 95), "PgtQ": (g.fdp > g.name[3]).mean(),
                             "R1588": g.reduction.mean(), "empty": g["empty"].mean(), "power": g.power.mean()}),
        include_groups=False).reset_index()
    for nm, df in (("nominal", nom), ("matched", mat), ("decision", dec), ("ablation", abl),
                   ("stress", st), ("sens", se)):
        df.to_csv(RES / f"g34_{nm}_summary.csv", index=False)
        print(f"== {nm}")
        print(df.round(3).to_string(index=False), "\n")


if __name__ == "__main__":
    main()
