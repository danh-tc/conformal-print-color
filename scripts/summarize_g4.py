"""Summarize G4 and evaluate C1-C4. Usage: summarize_g4.py TAG [TAG...]."""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

tags = sys.argv[1:] or ["finalA", "finalB"]
out = "proto" if tags == ["proto"] else "final"
TAU = json.load(open("results/g4_tau_star.json"))["tau_star"]
P, B8 = f"P_t{TAU}", f"B8_t{TAU}"
ORDER = ["F51→F52", "F52→F51", "PC10→PC11", "PC11→PC10", "CR5→CR6", "CR6→CR5"]
d = pd.concat([pd.read_csv(f) for t in tags for f in sorted(glob.glob(f"results/g4_{t}_*_*.csv.gz"))])
d["dir"] = d.src + "→" + d.tgt
d = d[d.stratum == "all"]
L = [f"# G4 summary ({out}, {d.seed.nunique()} splits, seeds {d.seed.min()}–{d.seed.max()}, τ* = {TAU})\n"]
MAIN = ["B0", "B2", "B3", "B4", "B6", "B7", B8, P]

s = d.groupby(["dir", "cons", "N", "method"])[["mean", "p95", "max", "gap", "le2", "le3", "kept", "worse", "dK"]].mean()
s.round(4).reset_index().to_csv(f"results/g4_{out}_summary.csv", index=False)


def table(cons, metric, methods=MAIN):
    t = s.xs(cons, level="cons")[metric].unstack("method")
    b0 = t["B0"].groupby(level=0).first()
    t = t.drop(index=0, level=1)
    t["B0"] = [b0[i[0]] for i in t.index]
    return t[methods].reindex(ORDER, level=0)


for cons in ["klock", "free"]:
    for metric in ["mean", "p95", "worse", "kept"]:
        L.append(f"\n## {cons}: {metric} (mean over splits)\n")
        L.append(table(cons, metric).round(3).to_markdown())

taus = sorted({m.split("_t")[1] for m in d.method.unique() if m.startswith("P_t")}, key=float)
for cons in ["klock"]:
    for metric in ["mean", "p95"]:
        L.append(f"\n## τ sensitivity, {cons}, {metric}: P_τ (B8_τ)\n")
        t = s.xs(cons, level="cons")[metric].unstack("method").drop(index=0, level=1)
        tt = pd.DataFrame({f"τ={x}": t[f"P_t{x}"].round(3).astype(str) + " (" + t[f"B8_t{x}"].round(3).astype(str) + ")" for x in taus})
        L.append(tt.reindex(ORDER, level=0).to_markdown())


def paired(a, b, cons, metric):
    x = d[d.cons == cons].pivot_table(index=["dir", "N", "seed"], columns="method", values=metric)
    rows = []
    for (dr, N), g in x.groupby(level=["dir", "N"]):
        if N == 0:
            continue
        diff = (g[a] - g[b]).dropna()
        ci = stats.t.ppf(0.975, len(diff) - 1) * diff.std(ddof=1) / np.sqrt(len(diff))
        p = stats.wilcoxon(diff).pvalue if (diff != 0).any() else 1.0
        rows.append(dict(dir=dr, N=N, diff=diff.mean(), ci_lo=diff.mean() - ci, ci_hi=diff.mean() + ci, p=p,
                         share_a_better=(diff < 0).mean()))
    return pd.DataFrame(rows).set_index(["dir", "N"]).reindex(ORDER, level=0)


PAIRS = {}
for a, b, cons, metric in [(P, "B6", "klock", "mean"), (P, "B6", "klock", "p95"), ("B7", "B6", "klock", "mean"),
                           ("B7", "B6", "klock", "p95"), (P, B8, "klock", "mean"), (P, B8, "klock", "p95"),
                           (P, "B6", "free", "mean"), (P, "B6", "free", "p95"), ("B7", "B6", "free", "mean")]:
    t = paired(a, b, cons, metric)
    PAIRS[(a, b, cons, metric)] = t
    t.to_csv(f"results/g4_{out}_paired_{a}_{b}_{cons}_{metric}.csv")
    L.append(f"\n## paired {a} − {b} ({cons}, {metric})\n")
    L.append(t.round(4).to_markdown())

# criteria (klock)
k = s.xs("klock", level="cons")
f = "F51→F52"
c1 = {}
for N in (25, 50):
    m = PAIRS[(P, "B6", "klock", "mean")].loc[(f, N)]
    q = PAIRS[(P, "B6", "klock", "p95")].loc[(f, N)]
    c1[N] = bool((m["diff"] <= -0.10 and m.ci_hi < 0) or (q["diff"] <= -0.30 and q.ci_hi < 0))
b0p95 = k.xs(0, level="N")["p95"].xs("B0", level="method")
c2rows = []
for dr in ORDER:
    for N in (25, 50):
        c2rows.append(dict(dir=dr, N=N, P95_P=k.loc[(dr, N, P), "p95"], P95_B0=b0p95[dr]))
c2 = pd.DataFrame(c2rows)
c2["ok"] = c2.P95_P <= c2.P95_B0
pm = PAIRS[(P, "B6", "klock", "mean")]
c3 = bool((pm["diff"] <= 0.05).all())
c4 = {N: bool(PAIRS[("B7", "B6", "klock", "mean")].loc[(f, N)].ci_hi < 0 and PAIRS[(P, B8, "klock", "mean")].loc[(f, N)].ci_hi < 0)
      for N in (25, 50)}
L.append("\n## Pre-registered criteria (klock, τ*)\n")
L.append(f"- C1 method gain (F51→F52): N=25 {c1[25]}, N=50 {c1[50]} → **{'PASS' if all(c1.values()) else 'FAIL'}**")
L.append(f"- C2 tail safety: {int(c2.ok.sum())}/{len(c2)} cells → **{'PASS' if c2.ok.all() else 'FAIL'}**")
L.append(f"- C3 no harm (max P−B6 = {pm['diff'].max():.4f}) → **{'PASS' if c3 else 'FAIL'}**")
L.append(f"- C4 attribution: N=25 {c4[25]}, N=50 {c4[50]} → **{'PASS' if all(c4.values()) else 'FAIL'}**")
L.append("\nC2 detail:\n")
L.append(c2.round(3).to_markdown(index=False))
w = d[(d.method == "B7") & (d.N > 0)].groupby(["dir", "N"])[["w6", "w7_free", "w7_klock"]].mean().reindex(ORDER, level=0)
L.append("\n## weights on direct (mean over splits)\n")
L.append(w.round(3).to_markdown())
Path(f"results/g4_{out}_summary.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
