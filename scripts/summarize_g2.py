"""Summarise G2 runs and evaluate the Gate 2 criteria. Usage: python -I scripts/summarize_g2.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cpc.conformal import conformal_k  # noqa: E402
from cpc.experiment import finite_cov_band  # noqa: E402

Q, ALPHA = 0.10, 0.10


def se(x):
    x = np.asarray(x, float)
    return x.std(ddof=1) / np.sqrt(len(x))


def summarise(df):
    out = []
    for (pair, A, N, base), g in df.groupby(["pair", "A", "N", "base"], sort=False):
        lo, mean_c, hi = finite_cov_band(A, N, ALPHA)
        r = {
            "pair": pair, "A": A, "N": N, "base": base, "budget": A + N, "splits": len(g),
            "mean_dE00": g.z_mean.mean(), "p95_dE00": g.z_p95.mean(),
            "oracle_safe_frac": g.oracle_safe_frac.mean(), "oracle_safe_R/1588": g.oracle_safe_reduction.mean(),
            "cov_nominal": conformal_k(N, ALPHA) / (N + 1), "cov_band90": f"[{lo:.3f}, {hi:.3f}]",
            "cov_global": g[f"cov_global_{ALPHA}"].mean(), "cov_global_se": se(g[f"cov_global_{ALPHA}"]),
            "cov_norm": g[f"cov_norm_{ALPHA}"].mean(), "cov_norm_se": se(g[f"cov_norm_{ALPHA}"]),
            "rad_global": g[f"rad_mean_global_{ALPHA}"].mean(), "rad_norm_mean": g[f"rad_mean_norm_{ALPHA}"].mean(),
            "rad_norm_p95": g[f"rad_p95_norm_{ALPHA}"].mean(),
            "cfbh_FDR": g.cfbh_fdp.mean(), "cfbh_FDR_se": se(g.cfbh_fdp),
            "cfbh_FDP_p95": np.percentile(g.cfbh_fdp, 95),
            "cfbh_FDP_givenR>0": g.cfbh_fdp[g.cfbh_R > 0].mean() if (g.cfbh_R > 0).any() else np.nan,
            "cfbh_R": g.cfbh_R.mean(), "cfbh_R/1588": g.cfbh_reduction.mean(), "cfbh_R/1588_sd": g.cfbh_reduction.std(ddof=1),
            "cfbh_power": g.cfbh_power.mean(), "cfbh_empty_rate": g.cfbh_empty.mean(), "R_min": int(g.cfbh_rmin.iloc[0]),
            "naive_FDR": g.naive_fdp.mean(), "naive_R/1588": g.naive_reduction.mean(),
            "cpnorm_FDR": g.cpnorm_fdp.mean(), "cpnorm_R/1588": g.cpnorm_reduction.mean(),
            "cpnorm_empty_rate": g.cpnorm_empty.mean(),
            "cpglobal_FDR": g.cpglobal_fdp.mean(), "cpglobal_R/1588": g.cpglobal_reduction.mean(),
            "mu_n_sat": g.mu_n_sat.mean(), "mu_n_ties": g.mu_n_ties.mean(),
            "mu_n_gaps_below_1e-8": g.mu_n_gaps_below_eps.mean(),
        }
        r["gate_cov"] = (r["cov_global"] >= r["cov_nominal"] - 3 * r["cov_global_se"]) and \
                        (r["cov_norm"] >= r["cov_nominal"] - 3 * r["cov_norm_se"])
        r["gate_fdr"] = r["cfbh_FDR"] <= Q + 2 * r["cfbh_FDR_se"]
        r["gate_reduction"] = r["cfbh_R/1588"] >= 0.20
        r["gate_all"] = r["gate_cov"] and r["gate_fdr"] and r["gate_reduction"]
        out.append(r)
    return pd.DataFrame(out)


def main():
    res = ROOT / "results"
    df = pd.concat([pd.read_csv(p) for p in sorted(res.glob("g2_runs_*.csv"))])
    s = summarise(df)
    s.to_csv(res / "g2_summary.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 50, "display.max_rows", 200)
    cols = ["pair", "A", "N", "base", "mean_dE00", "oracle_safe_frac", "oracle_safe_R/1588", "cov_nominal",
            "cov_global", "cov_norm", "rad_norm_mean", "cfbh_FDR", "cfbh_FDP_p95", "cfbh_R/1588",
            "cfbh_power", "cfbh_empty_rate", "naive_FDR", "naive_R/1588", "cpnorm_FDR", "cpnorm_R/1588",
            "cpglobal_FDR", "cpglobal_R/1588", "mu_n_sat", "mu_n_gaps_below_1e-8", "gate_all"]
    print(s[cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
