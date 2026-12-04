"""G4.3 exploratory (results/G4_3_ADDENDUM.md). Usage: OMP_NUM_THREADS=1 python -I scripts/run_g43.py SRC TGT [n_splits]"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cpc.color import delta_e00  # noqa: E402
from cpc.data import load_pair  # noqa: E402
from cpc.matched import mucal  # noqa: E402
from cpc.ranking import to_r_u_mu  # noqa: E402
from cpc.selection import bh, cf_pvalues  # noqa: E402
from cpc.sparse import CHART, accepted_metrics, hybrid_stage, sparse_predict, split_order  # noqa: E402

SEED0, TAU = 60_000, 2.0
QS = (0.02, 0.05, 0.10, 0.15, 0.20)
BS = tuple(range(25, 1201, 25))
AS, NS = (50, 100), (50, 100)


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    t0 = time.time()
    pair = load_pair(src, tgt)
    lab, white = pair["lab_tgt"], pair["white_idx"]
    rows, pr = [], f"{src}->{tgt}"
    for s in range(n):
        perm, eps = split_order(pair, SEED0 + s)
        for kind, name in (("ridge", "sparse_ridge"), ("rbf", "sparse_rbf")):
            for B in BS:
                rest = np.setdiff1d(np.arange(CHART), perm[:B])
                z = delta_e00(lab[rest], sparse_predict(pair, perm[:B], kind)[rest])
                rows.append(dict(pair=pr, split=s, method=name, A=0, N=0, B=B, q=np.nan,
                                 **accepted_metrics(np.ones(len(rest), bool), z, TAU)))
        for kind in ("ridge", "rbf"):
            for A in AS:
                pred, ms = hybrid_stage(pair, np.sort(perm[:A]), kind=kind)
                z, mu = delta_e00(lab, pred), to_r_u_mu(*ms, TAU)[2]
                for N in NS:
                    cal, test = perm[A:A + N], np.append(perm[A + N:], white)
                    zc, zt = z[cal], z[test]
                    p = cf_pvalues(zc, mu[cal], eps[cal], mu[test], eps[test], TAU)
                    for q in QS:
                        rows.append(dict(pair=pr, split=s, method=f"{kind}_cfbh", A=A, N=N, B=np.nan, q=q,
                                         **accepted_metrics(bh(p, q), zt, TAU)))
                        rows.append(dict(pair=pr, split=s, method=f"{kind}_mucal", A=A, N=N, B=np.nan, q=q,
                                         **accepted_metrics(mucal(mu[cal], zc < TAU, mu[test], q, mu)[0], zt, TAU)))
        if (s + 1) % 50 == 0:
            print(f"[{time.time() - t0:6.1f}s] {pr} split {s + 1}", flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "results" / f"g43_main_{src}_{tgt}_{n}.csv", index=False)
    print(f"[{time.time() - t0:6.1f}s] {pr} finished", flush=True)


if __name__ == "__main__":
    main()
