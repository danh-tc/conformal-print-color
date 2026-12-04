# G1 prototype: discrete CMYK-to-CMYK conversion (exploratory, 30 splits)

Date: 04/12/2026. **Exploratory.** These runs were not pre-registered; they are used only to
design the G2 protocol (`G2_PREREG.md`). Seeds 0–29 are burned and are not reused in G2.

Code: `aptc/convert.py`, `aptc/floor.py`, `scripts/run_floor.py`, `scripts/run_proto.py`,
`scripts/summarize_proto.py`. Full tables: `results/proto_summary.txt`,
`results/proto_summary.csv`. Raw per-colour outputs (`results/proto_*.csv.gz`, ~11 MB each) are
not committed; they are regenerated in ~3 min on 4 CPU cores.

## Setup
- Six directions: F51↔F52, PC10↔PC11, CR5↔CR6. 1588 unique CMYK per condition, joined on
  CMYK (data loader and SHA-256 identical to conformal-print-color).
- Per split: permutation of 1588; measurement pool = first 200 (nested: N ∈ {25, 50, 100,
  200} = first N); candidates = remaining 1388, **fixed across N**; 256 query colours drawn from
  TAC-feasible candidates, so "keep CMYK" is always a candidate and oracle ≤ identity.
- Aim = Lab_S(query). Choice = argmin over candidates of predicted ΔE00(Lab_T, aim).
  Score = reference ΔE00(Lab_T(choice), aim). Lab_T of candidates is never seen by a model.
- Constraints: `free` = TAC ≤ 300%; `klock` = TAC ≤ 300% and |K_t − K_s| ≤ 10.
- Models: `pw` (paper-white media-relative correction of Lab_S); `direct` (TPS-RBF on N target
  patches); `transfer` (Lab_S + TPS-RBF residual, Soler 2007-type warp); `cvsel` (pick direct
  or transfer by 5-fold CV ΔE00); `stack` (w·direct + (1−w)·transfer, w ∈ {0, 0.1, …, 1} by
  5-fold CV ΔE00). RBF smoothing ∈ {1e-4, 1e-3, 1e-2, 1e-1} chosen by the same CV.
- Surrogate continuous floor: TPS-RBF fitted on all 1588 target patches, inverted by projected
  descent (TAC ≤ 300%, 3 starts). **Model-based**, used only to label a query in-gamut
  (floor ≤ 1 ΔE00) or out-of-gamut, and to show how much of the oracle error is due to the
  discrete candidate set.

## Results (free, mean ΔE00, mean over 30 splits)

| Direction | Keep CMYK | pw | Direct N=25 / 100 | Transfer N=25 / 100 | Stack N=25 / 100 | Oracle (discrete) | Floor (surrogate) | Out-of-gamut share |
|---|---|---|---|---|---|---|---|---|
| F51→F52 | 6.42 | 6.34 | 6.11 / 4.91 | 5.96 / 5.19 | 5.31 / 4.68 | 4.51 | 3.25 | 53% |
| F52→F51 | 6.42 | 6.48 | 3.83 / 2.87 | 3.24 / 2.79 | 3.25 / 2.79 | 2.73 | 0.04 | 1% |
| PC10→PC11 | 2.74 | 2.57 | 3.42 / 2.31 | 2.25 / 2.19 | 2.23 / 2.18 | 2.17 | 0.46 | 16% |
| PC11→PC10 | 2.74 | 2.53 | 3.66 / 2.26 | 2.14 / 2.08 | 2.14 / 2.08 | 2.07 | 0.06 | 0% |
| CR5→CR6 | 1.63 | 1.84 | 2.87 / 1.66 | 1.53 / 1.51 | 1.53 / 1.51 | 1.50 | 0.01 | 0% |
| CR6→CR5 | 1.63 | 1.79 | 2.77 / 1.66 | 1.55 / 1.52 | 1.53 / 1.51 | 1.51 | 0.39 | 17% |

Paired over splits (free): transfer < direct in 100% of splits at every N for PC and CR, in
93–97% for F52→F51 at N ≤ 100. F51→F52: transfer < direct in 67% of splits at N = 25, then only
13%, 10%, 7% at N = 50, 100, 200 (mean transfer − direct = +0.39, +0.29, +0.20).

### F51→F52 split by gamut (free)
| N | In-gamut: direct / transfer / stack | Out-of-gamut: direct / transfer / stack |
|---|---|---|
| 25 | 3.48 / 2.80 / 2.77 | 8.42 / 8.74 / 7.56 |
| 50 | 2.63 / 2.44 / 2.42 | 7.58 / 8.47 / 7.09 |
| 100 | 2.37 / 2.31 / 2.30 | 7.14 / 7.73 / 6.78 |
| 200 | 2.25 / 2.25 / 2.23 | 6.86 / 7.25 / 6.65 |

In-gamut oracle 2.21, out-of-gamut oracle 6.54.

## Findings
1. Stephen's prototype pattern replicates, and CRPC5/6 adds a third positive-transfer family.
2. **The F51→F52 loss of transfer is an out-of-gamut effect.** In gamut, transfer is equal or
   better than direct at every N. Out of gamut (53% of FOGRA51 aims), transfer is worse by
   0.3–0.9 ΔE00. "Negative transfer" must be stated as *gamut-dependent*.
3. **The discrete candidate set is a real floor.** F51→F52 oracle 4.51 vs surrogate continuous
   floor 3.25; in the other directions the surrogate floor is ≤ 0.5 while the discrete oracle is
   1.5–2.7. Most of the remaining error everywhere except F51→F52 is chart sampling density, not
   modelling.
4. **CV-stacking is a strong baseline.** Stack ≤ best single model everywhere (≤ +0.01 ΔE00),
   and better by 0.12–0.50 at F51→F52. CV-selection fails at F51→F52 (+0.43 vs best at N = 50),
   because the CV error on measured patches does not see the out-of-gamut problem. The stacking
   weight on direct rises with N only at F51→F52 (0.21 → 0.54); elsewhere it stays ≤ 0.14.
5. Paper-white correction alone is useless or harmful for FOGRA (6.34–6.48 vs 6.42 keep-CMYK)
   and only slightly helpful for PC.
6. K-lock (±10) raises the discrete oracle by 0.02–0.03 ΔE00 in CRPC and by about 0.5–0.7 in FOGRA (see `results/proto_summary.txt`); in F51→F52 it also narrows the direct–transfer gap.
7. In CRPC5↔CRPC6 every learning method reaches the discrete oracle within 0.03 ΔE00 at
   N ≥ 25: this family cannot discriminate methods and is a sanity check only.

## Protocol issues found and fixed during G1
- First run drew queries from all 1588 patches: "keep CMYK" could then be unavailable
  (measured patch or TAC > 300%), and identity beat the oracle in CRPC. Fixed: queries are
  drawn from TAC-feasible candidates. Numbers above are from the fixed run only.
