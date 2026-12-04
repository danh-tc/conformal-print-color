"""G4 runner. Usage: run_g2.py SRC TGT SEED0 NSEEDS. Writes per-split aggregates (csv.gz) and
per-query ΔE00 (npz, not committed)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd

from aptc.data import load_pair
from aptc.g4 import run_split
from aptc.convert import FALLBACKS

STRATA = {"all": lambda f: np.ones_like(f, bool), "floor_low": lambda f: f <= 1.0,
          "floor_high": lambda f: f > 1.0}


def aggregate(r):
    rows = []
    for name, sel in STRATA.items():
        if r["cons"] == "klock" and name != "all":
            continue  # surrogate floor is free-K only (prereg)
        m = sel(r["floor"])
        if not m.any():
            continue
        de, orc = r["de"][m], r["oracle"][m]
        row = {k: v for k, v in r.items() if np.ndim(v) == 0}
        row.update(stratum=name, n=int(m.sum()), mean=de.mean(), p95=np.percentile(de, 95),
                   max=de.max(), oracle=orc.mean(), gap=(de - orc).mean(),
                   le2=(de <= 2).mean(), le3=(de <= 3).mean(),
                   tac_mean=r["tac"][m].mean(), tac_max=r["tac"][m].max(), dK=r["dK"][m].mean(),
                   kept=r["kept"][m].mean(), worse=r["worse"][m].mean())
        rows.append(row)
    return rows


if __name__ == "__main__":
    src, tgt, s0, ns = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    tag = sys.argv[5] if len(sys.argv) > 5 else "final"
    pair = load_pair(src, tgt)
    floor = np.load(Path(__file__).resolve().parent.parent / f"results/floor_{src}_{tgt}.npz")["floor"]
    rows, raw = [], {}
    for seed in range(s0, s0 + ns):
        for r in run_split(pair, floor, seed):
            rows += aggregate(r)
            raw[f"{seed}|{r['N']}|{r['method']}|{r['cons']}"] = r["de"].astype(np.float32)
            raw[f"{seed}|q"] = r["q"]
    pd.DataFrame(rows).assign(src=src, tgt=tgt).to_csv(f"results/g4_{tag}_{src}_{tgt}.csv.gz", index=False)
    np.savez_compressed(f"results/g4_{tag}_{src}_{tgt}_perquery.npz", **raw)
    Path(f"results/g4_{tag}_{src}_{tgt}_fallbacks.txt").write_text(f"{FALLBACKS[0]}\n")
    print(src, tgt, tag, "done", len(rows), "rbf_fallbacks", FALLBACKS[0])
