"""Run the G2 prototype. Usage: python -I scripts/run_g2.py SRC TGT [n_splits]"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from cpc.data import load_pair  # noqa: E402
from cpc.experiment import run_pair, source_stage  # noqa: E402


def main():
    src, tgt = sys.argv[1], sys.argv[2]
    n_splits = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    t0 = time.time()
    pair = load_pair(src, tgt)
    log = lambda m: print(f"[{time.time() - t0:7.1f}s] {src}->{tgt} {m}", flush=True)  # noqa: E731
    s = source_stage(pair, log=log)
    rows = run_pair(pair, n_splits=n_splits, src=s, log=log)
    df = pd.DataFrame(rows)
    df.to_csv(out / f"g2_runs_{src}_{tgt}.csv", index=False)
    meta = {"pair": f"{src}->{tgt}", "n_splits": n_splits, "q": 0.10, "tau": 2.0, "As": [0, 1, 50],
            "Ns": [100, 200], "sha256": pair["sha256"],
            "src_oof_mean_de00": {b: v["src_oof_mean"] for b, v in s.items()},
            "seconds": round(time.time() - t0, 1)}
    (out / f"g2_meta_{src}_{tgt}.json").write_text(json.dumps(meta, indent=2))
    log("finished")


if __name__ == "__main__":
    main()
