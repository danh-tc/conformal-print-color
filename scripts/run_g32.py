"""G3.2 ranking ablation (results/G3_2_PREREG.md). Usage: python -I scripts/run_g32.py SRC TGT [n_splits]"""
import functools
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cpc.color import delta_e00  # noqa: E402
from cpc.data import load_pair  # noqa: E402
from cpc.experiment import draw_adaptation, evaluate, make_split, split_streams  # noqa: E402
from cpc.ranking import predict_fixed, ranker_r_u_mu, split_rankers, static_stage  # noqa: E402

TAU, Q, ALPHAS, NS, AS, SEED0 = 2.0, 0.10, (0.10,), (100, 200), (0, 1, 50), 20_000


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n_splits = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    t0 = time.time()
    log = lambda m: print(f"[{time.time() - t0:7.1f}s] {src}->{tgt} {m}", flush=True)  # noqa: E731
    lp = functools.lru_cache(None)(load_pair)
    pair = lp(src, tgt)
    static, xd_models = static_stage(pair, lp, TAU, AS, log=log)
    pred_fixed = {A: predict_fixed(pair, A, None)[0] for A in (0, 1)}
    rows = []
    for s in range(n_splits):
        seed = SEED0 + s
        rng_jit, rng_ada, cal_seeds = split_streams(seed)
        rng_random = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(7,)))
        eps = rng_jit.uniform(0, 1, 1588)
        adapt50 = draw_adaptation(pair, 50, rng_ada)
        for A in AS:
            adapt = {0: np.array([], int), 1: np.array([pair["white_idx"]]), 50: adapt50}[A]
            state = cal_seeds[A].bit_generator.state
            splits = {}
            for N in NS:
                g = np.random.default_rng()
                g.bit_generator.state = state
                splits[N] = make_split(pair, A, N, g, adapt=adapt)
            if A == 50:
                pred, oof = predict_fixed(pair, A, adapt)
            else:
                pred, oof = pred_fixed[A], None
            z = delta_e00(pair["lab_tgt"], pred)
            rk = split_rankers(pair, A, adapt, static, xd_models, rng_random, pred, oof)
            for name, ms in rk.items():
                r, u, mu = ranker_r_u_mu(name, ms, TAU)
                for N in NS:
                    a_, cal, test = splits[N]
                    res = evaluate(z, r, u, mu, eps, cal, test, TAU, Q, ALPHAS)
                    res.update(pair=f"{src}->{tgt}", split=s, A=A, N=N, ranker=name,
                               m=len(test), budget=len(a_) + N)
                    rows.append(res)
        if (s + 1) % 50 == 0:
            log(f"split {s + 1}/{n_splits}")
    out = ROOT / "results" / f"g32_runs_{src}_{tgt}.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    log(f"finished -> {out.name}")


if __name__ == "__main__":
    main()
