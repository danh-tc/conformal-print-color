"""Summarise G4 per results/G4_PREREG.md. Usage: python -I scripts/summarize_g4.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
sys.path.insert(0, str(ROOT))
from cpc.matched import raw_files  # noqa: E402

CHART, MARGIN, NBOOT = 1588, 16, 1000
FAMILY = {"F51->F52": "FOGRA", "F52->F51": "FOGRA", "PC10->PC11": "APTEC", "PC11->PC10": "APTEC",
          "CR5->CR6": "CRPC", "CR6->CR5": "CRPC"}


def se(x):
    return x.std(ddof=1) / np.sqrt(len(x))


def nominal(d):
    keys = ["pair", "method", "A", "N", "B", "tau", "q"]
    g = d.groupby(keys, dropna=False, sort=False)
    out = g.agg(measured=("measured", "mean"), R1588=("reduction", "mean"), FDR=("fdp", "mean"),
                FDR_se=("fdp", se), P95=("fdp", lambda x: np.percentile(x, 95)),
                de_mean=("de_mean", "mean"), de_p95=("de_p95", "mean"), power=("power", "mean"),
                empty=("empty", "mean")).reset_index()
    gt = d.assign(gt=np.where(d.q.notna(), d.fdp > d.q, np.nan)).groupby(keys, dropna=False, sort=False).gt.mean()
    out["PgtQ"] = gt.values
    out["fdr_ok"] = np.where(out.q.notna(), out.FDR <= out.q + 2 * out.FDR_se, np.nan)
    return out


def envelopes(g, levels, rng):
    """Δ(f) = Meas_hybrid(f) - Meas_sparse(f), split bootstrap."""
    sp = pd.concat([g[g.method == "M2r"].assign(c="r" + g.B.astype(str)),
                    g[g.method == "M2k"].assign(c="k" + g.B.astype(str))])
    sp_f = sp.pivot(index="split", columns="c", values="fdp")
    sp_b = sp.drop_duplicates("c").set_index("c").B.reindex(sp_f.columns).values
    hy = g[g.method == "M4"].assign(c=lambda x: x.A.astype(str) + "_" + x.N.astype(str) + "_" + x.q.astype(str))
    hy_f = hy.pivot(index="split", columns="c", values="fdp")
    hy_m = hy.pivot(index="split", columns="c", values="measured").reindex(columns=hy_f.columns)
    F, M, S = hy_f.values, hy_m.values, sp_f.values

    def env(idx, f):
        sf, hf, hm = S[idx].mean(0), F[idx].mean(0), M[idx].mean(0)
        ms = sp_b[sf <= f].min() if (sf <= f).any() else CHART
        mh = hm[hf <= f].min() if (hf <= f).any() else CHART
        return mh, ms

    n = S.shape[0]
    rows = []
    for f in levels:
        mh, ms = env(np.arange(n), f)
        boot = np.array([np.subtract(*env(rng.integers(0, n, n), f)) for _ in range(NBOOT)])
        lo, hi = np.percentile(boot, [2.5, 97.5])
        d = mh - ms
        verdict = ("hybrid better" if hi < 0 and abs(d) > MARGIN else
                   "sparse better" if lo > 0 and abs(d) > MARGIN else "inconclusive")
        best_s = sp_f.columns[(S.mean(0) <= f)][np.argmin(sp_b[S.mean(0) <= f])] if (S.mean(0) <= f).any() else "none"
        ok = F.mean(0) <= f
        best_h = hy_f.columns[ok][np.argmin(M.mean(0)[ok])] if ok.any() else "none"
        rows.append({"level": f, "meas_hybrid": mh, "best_hybrid(A_N_q)": best_h, "meas_sparse": ms,
                     "best_sparse": best_s, "delta": d, "lo": lo, "hi": hi, "verdict": verdict})
    return rows


def sparse_at(g, fdr):
    """Smallest sparse B (either variant) whose mean FDP <= fdr."""
    c = g[g.method.isin(["M2r", "M2k"])].groupby(["method", "B"]).fdp.mean()
    ok = c[c <= fdr].reset_index().sort_values(["B", "method"])
    return (int(ok.B.iloc[0]), ok.method.iloc[0]) if len(ok) else (CHART, "none")


def main():
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 400)
    d = pd.concat([pd.read_csv(p) for p in raw_files(RES, "g4", "main")])
    rng = np.random.default_rng(0)
    nom = nominal(d)
    env, fixed = [], []
    for (pair, tau), g in d.groupby(["pair", "tau"], sort=False):
        for r in envelopes(g, (0.05, 0.10), rng):
            env.append({"pair": pair, "family": FAMILY[pair], "tau": tau, **r})
        h = g[(g.method == "M4") & (g.A == 50) & (g.N == 100) & np.isclose(g.q, 0.10)]
        B, which = sparse_at(g, h.fdp.mean())
        fixed.append({"pair": pair, "tau": tau, "hybrid_measured": h.measured.mean(), "hybrid_FDR": h.fdp.mean(),
                      "sparse_B_same_FDR": B, "sparse_variant": which})
    env, fixed = pd.DataFrame(env), pd.DataFrame(fixed)
    prim = env[(env.tau == 2) & np.isclose(env.level, 0.10)]
    nh, ns = (prim.verdict == "hybrid better").sum(), (prim.verdict == "sparse better").sum()
    outcome = ("Risk-controlled sparse printer characterization" if nh >= 4 and ns == 0 else
               "Equal measurement; statistical reliability as the contribution" if ns == 0 else
               "Narrow claim to reliability assessment; consider conference" if ns == 6 else
               "Analyse when conformal selection helps (by family)")
    gate = pd.DataFrame([{"hybrid_better": nh, "sparse_better": ns, "inconclusive": 6 - nh - ns, "outcome": outcome}])
    # M4 vs M5 at nominal q
    mm = nom[nom.method.isin(["M4", "M5"]) & nom.q.isin([0.05, 0.10]) & (nom.tau == 2)]
    m45 = mm.pivot_table(index=["pair", "A", "N", "q"], columns="method",
                         values=["FDR", "FDR_se", "PgtQ", "P95", "measured"]).reset_index()
    m45.columns = ["_".join(str(c) for c in col if c != "") for col in m45.columns]
    # equal initial budget: M2r at B = A + N vs M4 (q = 0.10)
    eq = []
    for _, r in nom[(nom.method == "M4") & np.isclose(nom.q, 0.10)].iterrows():
        s = nom[(nom.pair == r.pair) & (nom.tau == r.tau) & (nom.method == "M2r") & (nom.B == r.A + r.N)]
        if len(s):
            eq.append({"pair": r.pair, "tau": r.tau, "A": r.A, "N": r.N, "B": r.A + r.N,
                       "sparse_FDP": s.FDR.iloc[0], "sparse_measured": s.measured.iloc[0],
                       "hybrid_FDR": r.FDR, "hybrid_measured": r.measured})
    eq = pd.DataFrame(eq)
    curve = nom[nom.method.isin(["M1a", "M1b", "M2r", "M2k"])][["pair", "method", "B", "tau", "measured", "FDR",
                                                                "FDR_se", "P95", "de_mean", "de_p95"]]
    grp = pd.concat([pd.read_csv(p) for p in raw_files(RES, "g4", "groups")])
    for nm, df in (("nominal", nom), ("curve", curve), ("envelope", env), ("fixed", fixed), ("gate", gate),
                   ("m4m5", m45), ("equal_budget", eq), ("groups", grp)):
        df.to_csv(RES / f"g4_{nm}_summary.csv", index=False)
    print("== envelope (tau=2)\n", env[env.tau == 2].round(3).to_string(index=False))
    print("== envelope (tau=1,3)\n", env[env.tau != 2].round(3).to_string(index=False))
    print("== gate\n", gate.to_string(index=False))
    print("== fixed hybrid A=50 N=100 q=0.10\n", fixed.round(3).to_string(index=False))
    sel = nom[(nom.tau == 2) & nom.method.isin(["M3", "M4", "M5"]) & np.isclose(nom.q, 0.10) & (nom.N == 100)]
    print("== M3/M4/M5 N=100 q=.10 tau=2\n", sel[["pair", "method", "A", "measured", "FDR", "FDR_se", "PgtQ", "P95",
                                                  "de_mean", "empty", "fdr_ok"]].round(3).to_string(index=False))
    c2 = curve[(curve.tau == 2) & (curve.B.isin([0, 1, 25, 50, 100, 200, 400, 800, 1200]))]
    print("== sparse curve tau=2\n", c2.round(3).to_string(index=False))
    print("== fdr_ok fails (cfBH methods)\n",
          nom[nom.method.isin(["M3", "M4"]) & (nom.fdr_ok == 0)][["pair", "method", "A", "N", "tau", "q", "FDR", "FDR_se"]]
          .round(3).to_string(index=False))
    print("== M5 fdr fails count", int((nom[nom.method == "M5"].fdr_ok == 0).sum()), "of", int((nom.method == "M5").sum()))


if __name__ == "__main__":
    main()
