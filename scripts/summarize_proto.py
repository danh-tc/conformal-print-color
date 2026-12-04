import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import glob, numpy as np, pandas as pd
d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob("results/proto_*.csv.gz"))])
d["dir"] = d.src + "→" + d.tgt
d["ingamut"] = d.floor <= 1.0
# per split mean, then mean over splits (+ sd)
g = d.groupby(["dir", "cons", "N", "model", "seed"])
ps = g.agg(de=("de", "mean"), p95=("de", lambda x: np.percentile(x, 95)), oracle=("oracle", "mean"),
           ident=("ident", "mean"), floor=("floor", "mean"), tacmax=("tac", "max"),
           klk=("dK", lambda x: np.mean(np.abs(x))), chose_direct=("chose_direct", "first"),
           w=("w_stack", "first")).reset_index()
s = ps.groupby(["dir", "cons", "N", "model"]).agg(["mean", "std"]).round(3)
s.columns = ["_".join(c) for c in s.columns]
s.reset_index().to_csv("results/proto_summary.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
for cons in ["free", "klock"]:
    t = ps[ps.cons == cons].groupby(["dir", "N", "model"]).de.mean().unstack().round(2)
    o = ps[(ps.cons == cons) & (ps.model == "pw")].groupby(["dir", "N"])[["ident", "oracle", "floor"]].mean().round(2)
    print(f"== {cons}: mean ΔE00 (mean over 30 splits)"); print(pd.concat([o, t], axis=1))
    t = ps[ps.cons == cons].groupby(["dir", "N", "model"]).p95.mean().unstack().round(2)
    print(f"== {cons}: P95"); print(t)
# paired win rate transfer vs direct, stack vs best single, per dir/N (free)
f = ps[ps.cons == "free"].pivot_table(index=["dir", "N", "seed"], columns="model", values="de")
w = pd.DataFrame({"P(transfer<direct)": (f.transfer < f.direct), "Δ(transfer-direct)": f.transfer - f.direct,
                  "cvsel-best": f.cvsel - np.minimum(f.direct, f.transfer),
                  "stack-best": f["stack"] - np.minimum(f.direct, f.transfer)}).groupby(["dir", "N"]).mean().round(3)
print("== paired (free)"); print(w)
print("== CV chose direct (share of splits)"); print(ps[(ps.cons=="free")&(ps.model=="cvsel")].groupby(["dir","N"]).chose_direct_mean if False else ps[(ps.cons=="free")&(ps.model=="cvsel")].groupby(["dir","N"]).chose_direct.mean().unstack().round(2))
print("== stack w (direct weight)"); print(ps[(ps.cons=="free")&(ps.model=="stack")].groupby(["dir","N"]).w.mean().unstack().round(2))
# gamut split, free, N=100 and N=25
gm = d[d.cons == "free"].groupby(["dir", "N", "ingamut", "model"]).agg(de=("de", "mean"), oracle=("oracle", "mean"), floor=("floor","mean"), n=("de","size")).reset_index()
gm = gm[gm.N.isin([25, 100])].pivot_table(index=["dir", "N", "ingamut"], columns="model", values="de").round(2)
gm2 = d[(d.cons=="free")&(d.model=="pw")&(d.N.isin([25,100]))].groupby(["dir","N","ingamut"]).agg(share=("de","size"), oracle=("oracle","mean"), floor=("floor","mean"))
gm2["share"] = (gm2.share / gm2.groupby(["dir","N"]).share.transform("sum")).round(3)
print("== in-gamut (surrogate floor<=1) vs out"); print(pd.concat([gm2.round(2), gm], axis=1))
