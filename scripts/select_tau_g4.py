"""Apply the pre-registered τ rule (G4_PREREG.md) to the prototype seeds 2000–2029, klock."""
import glob, json
import numpy as np, pandas as pd
d = pd.concat([pd.read_csv(f) for f in glob.glob("results/g4_proto_*_*.csv.gz")])
d = d[(d.cons == "klock") & (d.stratum == "all")]
assert set(d.seed) == set(range(2000, 2030))
d["dir"] = d.src + "→" + d.tgt
b0 = d[d.method == "B0"].groupby("dir").p95.mean()
taus = (0.25, 0.5, 1.0, 1.5, 2.0, 3.0)
margin = {}
for t in taus:
    p = d[(d.method == f"P_t{t}") & d.N.isin([25, 50])].groupby(["dir", "N"]).p95.mean()
    m = b0.reindex(p.index.get_level_values(0)).values - p.values
    margin[t] = m.min()
    print(f"tau={t}: min_(dir,N) [P95(B0)-P95(P)] = {m.min():.3f}")
ok = [t for t in taus if margin[t] >= 0]
tau = min(ok) if ok else max(taus, key=lambda t: margin[t])
rule = "smallest tau with P95(P) <= P95(B0) everywhere" if ok else "fallback: argmax of min margin"
print("tau* =", tau, "|", rule)
json.dump({"tau_star": tau, "rule": rule, "margins": margin}, open("results/g4_tau_star.json", "w"), indent=1)
