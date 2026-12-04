"""G1 prototype: discrete CMYK-to-CMYK conversion, 30 splits, N in {25,50,100,200}.

Per split (seed): permutation of the 1588 chart patches; measurement pool = first 200
(nested across N); candidates = remaining 1388 (fixed across N); 256 query colours drawn
from the TAC-feasible candidates (separate RNG stream). Lab_T of candidates/queries is used only to score.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd

from aptc.color import delta_e00
from aptc.convert import fit_predict, choose
from aptc.data import load_pair

NS = (25, 50, 100, 200)
POOL = 200
NQ = 256
TAC = 300.0
KTOL = 10.0
MODELS = ("pw", "direct", "transfer", "cvsel", "stack")


def run(src, tgt, n_splits=30):
    p = load_pair(src, tgt)
    x, ls, lt = p["cmyk"], p["lab_src"], p["lab_tgt"]
    fl = np.load(f"results/floor_{src}_{tgt}.npz")["floor"]
    rows = []
    for seed in range(n_splits):
        perm = np.random.default_rng(seed).permutation(len(x))
        pool, cand = perm[:POOL], perm[POOL:]
        # queries: source colours whose own CMYK is an unmeasured, TAC-feasible candidate,
        # so "keep CMYK" is always available and oracle <= identity holds by construction
        qpool = cand[x[cand].sum(1) <= TAC]
        q = np.random.default_rng(10_000 + seed).choice(qpool, NQ, replace=False)
        aims = ls[q]
        tac_ok = x[cand].sum(1) <= TAC
        feas = {"free": np.broadcast_to(tac_ok, (NQ, len(cand))),
                "klock": tac_ok[None, :] & (np.abs(x[cand][None, :, 3] - x[q][:, None, 3]) <= KTOL)}
        true_de = delta_e00(lt[cand][None], aims[:, None])
        oracle = {k: np.where(f, true_de, np.inf).min(1) for k, f in feas.items()}
        ident = delta_e00(lt[q], aims)
        for N in NS:
            adapt = pool[:N]
            rng = np.random.default_rng(20_000 + 100 * seed + N)
            pred, info = fit_predict(x, ls, adapt, cand, lt, p["white_idx"], rng)
            for cons, f in feas.items():
                for m in MODELS:
                    j = choose(pred[m], aims, f)
                    de = true_de[np.arange(NQ), j]
                    tac = x[cand][j].sum(1)
                    rows.append(dict(src=src, tgt=tgt, seed=seed, N=N, cons=cons, model=m,
                                     q=q, de=de, tac=tac, oracle=oracle[cons], ident=ident,
                                     floor=fl[q], dK=x[cand][j, 3] - x[q, 3], **info))
    return rows


def explode(rows):
    out = []
    for r in rows:
        n = len(r["q"])
        d = {k: (v if np.ndim(v) else np.repeat(v, n)) for k, v in r.items()}
        out.append(pd.DataFrame(d))
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    src, tgt = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    df = explode(run(src, tgt, n))
    df.to_parquet(f"results/proto_{src}_{tgt}.parquet") if False else \
        df.to_csv(f"results/proto_{src}_{tgt}.csv.gz", index=False)
    print(src, tgt, "done", len(df))
