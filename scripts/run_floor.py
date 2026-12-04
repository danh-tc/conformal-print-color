"""Precompute surrogate continuous floor for all 1588 source aims, per directed pair."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from aptc.data import load_pair
from aptc.floor import continuous_floor
src, tgt = sys.argv[1], sys.argv[2]
p = load_pair(src, tgt)
v, c = continuous_floor(p["cmyk"], p["lab_tgt"], p["lab_src"])
np.savez(f"results/floor_{src}_{tgt}.npz", floor=v, cmyk=c)
print(src, tgt, np.percentile(v, [50, 90]).round(2), (v <= 1).mean().round(3))
