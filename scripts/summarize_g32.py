"""Summarise G3.2 (pre-registered endpoints). Usage: python -I scripts/summarize_g32.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

Q = 0.10
PRIMARY = {"F51->F52": 50, "F52->F51": 50, "PC10->PC11": 1, "PC11->PC10": 1}


def se(x):
    x = np.asarray(x, float)
    return x.std(ddof=1) / np.sqrt(len(x))


def main():
    df = pd.concat([pd.read_csv(p) for p in sorted((ROOT / "results").glob("g32_runs_*.csv"))])
    rows = []
    for (pair, A, N, rk), g in df.groupby(["pair", "A", "N", "ranker"], sort=False):
        ref = df[(df.pair == pair) & (df.A == A) & (df.N == N) & (df.ranker == "res_gpr")].set_index("split")
        d = g.set_index("split").cfbh_reduction - ref.cfbh_reduction
        r = {"pair": pair, "A": A, "N": N, "ranker": rk, "primary": PRIMARY[pair] == A,
             "oracle_safe_frac": g.oracle_safe_frac.mean(),
             "FDR": g.cfbh_fdp.mean(), "FDR_se": se(g.cfbh_fdp), "FDP_p95": np.percentile(g.cfbh_fdp, 95),
             "R/1588": g.cfbh_reduction.mean(), "R/1588_se": se(g.cfbh_reduction),
             "power": g.cfbh_power.mean(), "empty": g.cfbh_empty.mean(),
             "diff_vs_res_gpr": d.mean(), "diff_lo": d.mean() - 1.96 * se(d), "diff_hi": d.mean() + 1.96 * se(d),
             "cov_norm": g["cov_norm_0.1"].mean(), "rad_norm": g["rad_mean_norm_0.1"].mean(),
             "rad_global": g["rad_mean_global_0.1"].mean(),
             "cpnorm_FDR": g.cpnorm_fdp.mean(), "cpnorm_R/1588": g.cpnorm_reduction.mean()}
        r["fdr_ok"] = r["FDR"] <= Q + 2 * r["FDR_se"]
        r["improves"] = bool(rk != "res_gpr" and r["diff_lo"] > 0 and r["fdr_ok"])
        rows.append(r)
    s = pd.DataFrame(rows)
    s.to_csv(ROOT / "results" / "g32_summary.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 300)
    c = ["pair", "A", "N", "ranker", "FDR", "FDP_p95", "R/1588", "empty", "power", "diff_vs_res_gpr",
         "diff_lo", "diff_hi", "fdr_ok", "improves", "rad_norm", "rad_global"]
    print(s[s.primary][c].round(3).to_string(index=False))
    print()
    print(s[~s.primary & (s.A > 0)][c].round(3).to_string(index=False))
    print("A=0 max R/1588:", s[s.A == 0]["R/1588"].max(), " FDR max:", s.FDR.max().round(3))
    print("norm<global:", (s.rad_norm < s.rad_global).sum(), "/", len(s))
    # pre-registered claim rule
    for rk in ("colour", "xd", "xd_adapt"):
        for N in (100, 200):
            sub = s[s.primary & (s.ranker == rk) & (s.N == N)]
            print(rk, N, "improves in", int(sub.improves.sum()), "of", len(sub), "directions")


if __name__ == "__main__":
    main()
