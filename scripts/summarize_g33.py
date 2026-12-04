"""Summarise G3.3 per the pre-registration. Usage: python -I scripts/summarize_g33.py"""
from pathlib import Path

import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
sys.path.insert(0, str(ROOT))
from cpc.matched import raw_files  # noqa: E402
Q = 0.10
LEVELS = (0.05, 0.10)
BASELINES = ("naive", "cpnorm", "plugin")
B = 1000


def load(kind):
    return pd.concat([pd.read_csv(p) for p in raw_files(RES, "g33", kind)])


def ci(x):
    x = np.asarray(x, float)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x))
    return m, m - 1.96 * se, m + 1.96 * se


def part_a():
    d = load("ablation")
    out = []
    for (pair, N), g in d.groupby(["pair", "N"], sort=False):
        w = g.pivot(index="split", columns="ranker", values="reduction")
        f = g.pivot(index="split", columns="ranker", values="fdp")
        r = {"pair": pair, "N": N}
        for rk in w:
            r[f"R_{rk}"] = w[rk].mean()
            r[f"FDR_{rk}"] = f[rk].mean()
            r[f"FDRok_{rk}"] = f[rk].mean() <= Q + 2 * f[rk].std(ddof=1) / np.sqrt(len(f))
        for reg in ("ridge", "gpr"):
            m, lo, hi = ci(w[f"col_{reg}"] - w[f"cmyk_{reg}"])
            r[f"col-cmyk_{reg}"], r[f"lo_{reg}"], r[f"hi_{reg}"] = m, lo, hi
        r["colour_contributes"] = bool(r["lo_ridge"] > 0 and r["lo_gpr"] > 0
                                       and r["FDRok_col_ridge"] and r["FDRok_col_gpr"])
        out.append(r)
    s = pd.DataFrame(out)
    s.to_csv(RES / "g33_ablation_summary.csv", index=False)
    return s


def envelope(means, f):
    """means: DataFrame with columns fdr, red per grid point -> max red with fdr <= f (0 if none)."""
    ok = means[means.fdr <= f]
    return float(ok.red.max()) if len(ok) else 0.0


def part_b(rng):
    d = load("matched")
    out, nominal = [], []
    for (pair, N, rk), g in d.groupby(["pair", "N", "ranker"], sort=False):
        splits = np.sort(g.split.unique())
        # arrays: (method,param) x split
        keys = list(g.groupby(["method", "param"]).groups)
        fd = g.pivot_table(index=["method", "param"], columns="split", values="fdp").loc[keys].to_numpy()
        rd = g.pivot_table(index=["method", "param"], columns="split", values="reduction").loc[keys].to_numpy()
        meth = np.array([k[0] for k in keys])

        def stats(idx):
            mf, mr = fd[:, idx].mean(1), rd[:, idx].mean(1)
            res = {}
            for f in LEVELS:
                for mt in ("cfbh",) + BASELINES:
                    sel = (meth == mt) & (mf <= f)
                    res[(mt, f)] = mr[sel].max() if sel.any() else 0.0
            return res

        full = stats(np.arange(len(splits)))
        boots = [stats(rng.integers(0, len(splits), len(splits))) for _ in range(B)]
        for f in LEVELS:
            best = max(BASELINES, key=lambda mt: full[(mt, f)])
            diff = np.array([b[("cfbh", f)] - max(b[(mt, f)] for mt in BASELINES) for b in boots])
            r = {"pair": pair, "N": N, "ranker": rk, "fdr_level": f,
                 **{f"env_{mt}": full[(mt, f)] for mt in ("cfbh",) + BASELINES},
                 "best_baseline": best,
                 "cfbh_minus_best": full[("cfbh", f)] - full[(best, f)],
                 "boot_lo": np.percentile(diff, 2.5), "boot_hi": np.percentile(diff, 97.5)}
            out.append(r)
        for mt in ("cfbh", "plugin"):
            h = g[(g.method == mt) & (np.isclose(g.param, Q))]
            nominal.append({"pair": pair, "N": N, "ranker": rk, "method": mt, "q": Q,
                            "FDR": h.fdp.mean(), "FDR_se": h.fdp.std(ddof=1) / np.sqrt(len(h)),
                            "FDP_p95": np.percentile(h.fdp, 95), "R/1588": h.reduction.mean(),
                            "P(FDP>q)": (h.fdp > Q).mean()})
    s, n = pd.DataFrame(out), pd.DataFrame(nominal)
    s.to_csv(RES / "g33_matched_summary.csv", index=False)
    n.to_csv(RES / "g33_nominal_summary.csv", index=False)
    return s, n


def part_c():
    d = load("sens")
    s = d.groupby(["pair", "ranker", "N", "q", "tau"], sort=False).agg(
        oracle=("oracle_tau", "mean"), FDR=("fdp", "mean"), FDP_p95=("fdp", lambda x: np.percentile(x, 95)),
        R1588=("reduction", "mean"), empty=("empty", "mean"), power=("power", "mean"),
        cov_g10=("cov_global_0.1", "mean"), cov_n10=("cov_norm_0.1", "mean"),
        cov_g05=("cov_global_0.05", "mean"), cov_n05=("cov_norm_0.05", "mean"),
        rad_g10=("rad_global_0.1", "mean"), rad_n10=("rad_norm_0.1", "mean")).reset_index()
    s.to_csv(RES / "g33_sens_summary.csv", index=False)
    return s


def main():
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 400)
    a = part_a()
    print(a.round(3).to_string(index=False), "\n")
    b, n = part_b(np.random.default_rng(0))
    print(b.round(3).to_string(index=False), "\n")
    print(n.round(3).to_string(index=False), "\n")
    c = part_c()
    print(c.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
