"""Follow-up with 500 splits (seeds 10000-10499, disjoint from the 30 main splits).
Usage: python -I scripts/check_fdr_500.py SRC TGT A [bases...]"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402

from cpc.data import load_pair  # noqa: E402
from cpc.experiment import run_pair, source_stage  # noqa: E402

src, tgt, A = sys.argv[1], sys.argv[2], int(sys.argv[3])
bases = tuple(sys.argv[4:]) or ("poly", "lookup", "gpr")
assert "poly" in bases or "lookup" not in bases  # lookup's error model uses poly OOF residuals
pair = load_pair(src, tgt)
s = source_stage(pair, bases=bases, log=print)
rows = run_pair(pair, n_splits=500, As=(A,), Ns=(100, 200), bases=bases, src=s, seed0=10_000,
                log=lambda m: None)
pd.DataFrame(rows).to_csv(ROOT / "results" / f"g2_fdr500_{src}_{tgt}_A{A}.csv", index=False)
print("done")
