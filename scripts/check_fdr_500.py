"""Follow-up: 500 splits for PC10->PC11, A = 1 (the configuration whose 30-split FDR exceeded q)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402

from cpc.data import load_pair  # noqa: E402
from cpc.experiment import run_pair, source_stage  # noqa: E402

pair = load_pair("PC10", "PC11")
bases = ("poly", "lookup", "gpr")
s = source_stage(pair, bases=bases, log=print)
rows = run_pair(pair, n_splits=500, As=(1,), Ns=(100, 200), bases=bases, src=s, seed0=10_000,
                log=lambda m: None)
pd.DataFrame(rows).to_csv(ROOT / "results" / "g2_fdr500_PC10_PC11_A1.csv", index=False)
print("done")
