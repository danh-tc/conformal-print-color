"""Summarise G3.4 P3 (CRPC) per results/G3_4_P3_PREREG.md. Usage: python -I scripts/summarize_g34_p3.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from cpc.conformal import conformal_k  # noqa: E402
from cpc.matched import raw_files  # noqa: E402
import summarize_g34 as s34  # noqa: E402

Q = 0.10


def main():
    pd.set_option("display.width", 260, "display.max_columns", 50, "display.max_rows", 300)
    d = pd.concat([pd.read_csv(p) for p in raw_files(RES, "g34p3", "matched")])
    rows = []
    for (pair, A, N, rk), g in d.groupby(["pair", "A", "N", "ranker"], sort=False):
        c = g[(g.method == "cfbh") & np.isclose(g.param, Q)]
        nom = conformal_k(N, 0.10) / (N + 1)
        se = lambda x: x.std(ddof=1) / np.sqrt(len(x))  # noqa: E731
        rows.append({"pair": pair, "A": A, "N": N, "ranker": rk, "oracle": c.oracle_safe_frac.mean(),
                     "FDR": c.fdp.mean(), "FDR_se": se(c.fdp), "P95": np.percentile(c.fdp, 95),
                     "PgtQ": (c.fdp > Q).mean(), "R1588": c.reduction.mean(), "power": c.power.mean(),
                     "empty": c["empty"].mean(), "cov_global": c.cov_global.mean(), "cov_norm": c.cov_norm.mean(),
                     "cov_ok": bool(c.cov_global.mean() >= nom - 3 * se(c.cov_global)
                                    and c.cov_norm.mean() >= nom - 3 * se(c.cov_norm)),
                     "rad_global": c.rad_global.mean(), "rad_norm": c.rad_norm.mean()})
    cell = pd.DataFrame(rows)
    cell["fdr_ok"] = cell.FDR <= Q + 2 * cell.FDR_se
    # criterion 3: cmyk_ridge - res_gpr at A = 1
    diffs = []
    for (pair, A, N), g in d[(d.method == "cfbh") & np.isclose(d.param, Q)].groupby(["pair", "A", "N"], sort=False):
        w = g.pivot(index="split", columns="ranker", values="reduction")
        for rk in ("cmyk_ridge", "col_ridge", "res_rbf"):
            m, lo, hi = s34.ci(w[rk] - w["res_gpr"])
            diffs.append({"pair": pair, "A": A, "N": N, "ranker": rk, "minus_res_gpr": m, "lo": lo, "hi": hi})
    diffs = pd.DataFrame(diffs)
    prim = d[d.A == 1]
    nom = s34.nominal(prim)
    mat = s34.matched(prim, np.random.default_rng(0))
    dec = s34.decision(nom, mat)
    c1 = bool(cell.fdr_ok.all() and cell.cov_ok.all())
    c2 = bool((cell[(cell.A == 1) & (cell.ranker == "cmyk_ridge")].R1588 >= 0.20).all())
    c3 = bool((diffs[(diffs.A == 1) & (diffs.ranker == "cmyk_ridge")].lo > 0).all())
    crit = pd.DataFrame([{"C1_fdr_and_coverage_all_cells": c1, "C2_R>=20%_cmyk_ridge_A1": c2,
                          "C3_cmyk_ridge>res_gpr_A1": c3,
                          "verdict": "confirms" if (c1 and c2 and c3) else "partial / not confirming"}])
    for nm, df in (("cells", cell), ("diffs", diffs), ("nominal", nom), ("matched", mat), ("decision", dec),
                   ("criteria", crit)):
        df.to_csv(RES / f"g34p3_{nm}_summary.csv", index=False)
        print(f"== {nm}")
        print(df.round(3).to_string(index=False), "\n")


if __name__ == "__main__":
    main()
