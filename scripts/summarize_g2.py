"""Summarize G2. Usage: summarize_g2.py TAG [TAG...] (e.g. finalA finalB, or proto)."""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

tags = sys.argv[1:] or ["finalA", "finalB"]
out = "proto" if tags == ["proto"] else "final"
d = pd.concat([pd.read_csv(f) for t in tags for f in sorted(glob.glob(f"results/g2_{t}_*_*.csv.gz"))])
d["dir"] = d.src + "→" + d.tgt
ORDER = ["F51→F52", "F52→F51", "PC10→PC11", "PC11→PC10", "CR5→CR6", "CR6→CR5"]
nseeds = d.seed.nunique()
lines = [f"# G2 summary ({out}, {nseeds} splits, seeds {d.seed.min()}–{d.seed.max()})\n"]
pd.set_option("display.width", 250)

# main table
s = d.groupby(["dir", "cons", "stratum", "N", "method"])[
    ["mean", "p95", "max", "oracle", "gap", "le2", "le3", "tac_mean", "tac_max", "dK"]].mean()
s.round(4).reset_index().to_csv(f"results/g2_{out}_summary.csv", index=False)
sd = d.groupby(["dir", "cons", "stratum", "N", "method"])["mean"].std()


def wide(cons, stratum, metric):
    t = s.xs((cons, stratum), level=("cons", "stratum"))[metric].unstack("method")
    return t.reindex(ORDER, level=0)


for cons in ["free", "klock"]:
    for metric in ["mean", "p95"]:
        t = wide(cons, "all", metric)
        b0 = t["B0"].groupby(level=0).first(); b1 = t["B1"].groupby(level=0).first()
        t = t.drop(columns=["B0", "B1"]).drop(index=[0, 1], level=1, errors="ignore")
        orc = s.xs((cons, "all"), level=("cons", "stratum"))["oracle"].groupby(level=["dir", "N"]).first()
        t["O1"] = orc.reindex(t.index) if metric == "mean" else np.nan
        t["B0"] = [b0[i[0]] for i in t.index]; t["B1"] = [b1[i[0]] for i in t.index]
        lines.append(f"\n## {cons}, all queries: {metric} ΔE00 (mean over splits)\n")
        lines.append(t[["B0", "B1", "B2", "B3", "B4", "B5", "B6", "O1"]].round(3).to_markdown())

# strata (free)
for st in ["floor_low", "floor_high"]:
    t = wide("free", st, "mean").drop(index=[0, 1], level=1, errors="ignore")
    share = d[(d.cons == "free") & (d.stratum == st) & (d.method == "B3")].groupby(["dir", "N"]).n.mean() / 256
    t["share"] = share.reindex(t.index)
    lines.append(f"\n## free, stratum {st}: mean ΔE00\n")
    lines.append(t[["share", "B2", "B3", "B4", "B5", "B6"]].round(3).to_markdown())

# paired differences
def paired(a, b, cons="free", stratum="all", metric="mean"):
    rows = []
    x = d[(d.cons == cons) & (d.stratum == stratum)].pivot_table(index=["dir", "N", "seed"], columns="method", values=metric)
    for (dr, N), g in x.groupby(level=["dir", "N"]):
        if N < 25 or a not in g or b not in g:
            continue
        diff = (g[a] - g[b]).dropna()
        if len(diff) < 2:
            continue
        ci = stats.t.ppf(0.975, len(diff) - 1) * diff.std(ddof=1) / np.sqrt(len(diff))
        p = stats.wilcoxon(diff).pvalue if (diff != 0).any() else 1.0
        rows.append(dict(dir=dr, N=N, diff=diff.mean(), ci_lo=diff.mean() - ci, ci_hi=diff.mean() + ci,
                         p=p, share_a_better=(diff < 0).mean()))
    t = pd.DataFrame(rows).set_index(["dir", "N"]).reindex(ORDER, level=0)
    return t


for a, b, cons, st, metric in [("B4", "B3", "free", "all", "mean"), ("B6", "B3", "free", "all", "mean"),
                               ("B6", "B4", "free", "all", "mean"), ("B6", "B2", "free", "all", "mean"),
                               ("B6", "B4", "free", "all", "p95"),
                               ("B4", "B3", "free", "floor_low", "mean"), ("B4", "B3", "free", "floor_high", "mean"),
                               ("B4", "B3", "klock", "all", "mean"), ("B6", "B3", "klock", "all", "mean")]:
    t = paired(a, b, cons, st, metric)
    t.to_csv(f"results/g2_{out}_paired_{a}_{b}_{cons}_{st}_{metric}.csv")
    lines.append(f"\n## paired {a} − {b} ({cons}, {st}, {metric}); 95% CI over splits, Wilcoxon p\n")
    lines.append(t.round(4).to_markdown())

# H2 interaction: (B4-B3) high minus low, paired over splits
x = d[(d.cons == "free") & (d.method.isin(["B3", "B4"])) & (d.stratum != "all")].pivot_table(
    index=["dir", "N", "seed"], columns=["stratum", "method"], values="mean")
rows = []
for (dr, N), g in x.groupby(level=["dir", "N"]):
    if ("floor_high", "B4") not in g:
        continue
    inter = ((g[("floor_high", "B4")] - g[("floor_high", "B3")]) - (g[("floor_low", "B4")] - g[("floor_low", "B3")])).dropna()
    if len(inter) < 2:
        continue
    ci = stats.t.ppf(0.975, len(inter) - 1) * inter.std(ddof=1) / np.sqrt(len(inter))
    rows.append(dict(dir=dr, N=N, interaction=inter.mean(), ci_lo=inter.mean() - ci, ci_hi=inter.mean() + ci,
                     p=stats.wilcoxon(inter).pvalue, n=len(inter)))
t = pd.DataFrame(rows).set_index(["dir", "N"]).reindex(ORDER, level=0)
lines.append("\n## H2 interaction: (B4−B3 | floor-high) − (B4−B3 | floor-low)\n")
lines.append(t.round(4).to_markdown())

# H4: O1 - mean O2 (free)
fl = {}
for f in glob.glob("results/floor_*.npz"):
    k = Path(f).stem.split("_", 1)[1].replace("_", "→")
    fl[k] = np.load(f)["floor"]
o1 = s.xs(("free", "all"), level=("cons", "stratum"))["oracle"].groupby(level="dir").first()
lines.append("\n## H4: discrete oracle O1 vs surrogate floor O2 (free; O2 = mean over all TAC-feasible chart aims)\n")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aptc.data import load_domain
feas = load_domain("F51")["cmyk"].sum(1) <= 300
o2 = pd.Series({k: v[feas].mean() for k, v in fl.items()})
h4 = pd.DataFrame({"O1": o1, "O2_mean": o2}).reindex(ORDER)
h4["O1-O2"] = h4.O1 - h4.O2_mean
lines.append(h4.round(3).to_markdown())

# selection diagnostics
info = d[(d.cons == "free") & (d.stratum == "all") & (d.method == "B6")].groupby(["dir", "N"])[
    ["w_stack", "chose_direct", "s_direct", "s_transfer", "alpha_quad"]].mean().reindex(ORDER, level=0)
lines.append("\n## selection diagnostics (mean over splits)\n")
lines.append(info.round(3).to_markdown())
fb = {Path(f).name: Path(f).read_text().strip() for t in tags for f in glob.glob(f"results/g2_{t}_*_fallbacks.txt")}
lines.append("\n## RBF constant-tail fallbacks\n")
lines += [f"- {k}: {v}" for k, v in sorted(fb.items())]
Path(f"results/g2_{out}_summary.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
