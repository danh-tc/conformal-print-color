# G2: Discrete CMYK-to-CMYK benchmark (pre-registration)

Date: 04/12/2026. Revision 2, after the owner's G1 review ("G1 Conditional Pass", 04/12/2026).
This file is committed before any G2 seed (1000–1499) is run. Later changes go to an addendum
with their reason.

Framing: all results are on the 1588 registry patches of each condition. No printing, no
continuous conversion, no ICC DeviceLink is built or validated. "Measured patches" = patches of
the standardized characterization chart. The 500 splits re-sample one chart per condition:
they measure split-to-split variability, **not** 500 independent printing conditions. The unit
of generalization is the direction (six, in three families).

## Changes from revision 1 (owner review)
1. Surrogate floor is computed and used for **free-K only**; klock is analysed against the
   discrete oracle only.
2. The discrete oracle O1 is the primary reference. The surrogate floor O2 is a model-based
   difficulty score (TPS-RBF fitted on all 1588 target patches). Strata are named
   **floor-low (O2 ≤ 1)** and **floor-high (O2 > 1)**, not in-gamut / out-of-gamut.
3. O2 is fitted on all target data and is **never an input of any method** (leakage guard).
   It is used only to stratify the analysis.
4. Claims about the floor-high stratum are associational ("negative transfer is associated
   with colours that are hard to reproduce in the target"), not causal.
5. Code asserts TAC ≤ 300% for every output CMYK and |ΔK| ≤ 10 for every klock output, and that
   keep-CMYK is always feasible.
6. Tie-break as specified (exact predicted-ΔE00 ties → smaller Euclidean CMYK distance to q).
7. Paper white is in every adaptation set and counts in N for every learning method. B1 uses
   only the paper white (N = 1). B0 uses nothing.
8. N = 10 stability check (seeds 900–904, throwaway, not G2 seeds): no NaN or divergence; B3
   (direct) at N = 10 is poor (F51→F52 8.2, PC10→PC11 5.6 mean ΔE00, worse than keep-CMYK) but
   finite. **N = 10 is kept**, and B3 at N = 10 is reported as a degenerate case.
9. Paired differences reported with 95% CIs over splits (plus Wilcoxon).
10. B2 (quadratic corrective) added; the N = 10 check showed it is a strong baseline
    (PC10→PC11 N = 10: 2.37 vs transfer RBF 2.43).
11. Main analysis focus: N = 25 and 50. 24 cross-family directions are **not** run in G2/G3.

## Data
F51, F52 (FOGRA), PC10, PC11 (APTEC), CR5, CR6 (ISO 15339 CRPC); loader and SHA-256 in
`aptc/data.py`. Six within-family directions. CRPC is a sanity family (G1: every learning
method within 0.03 ΔE00 of the oracle).

## Splits
- Prototype: seeds 1000–1029, code check only. Final: seeds 1000–1499 (prototype is a prefix;
  nothing in this file is changed after the prototype unless logged in an addendum).
- Per split (`aptc/g2.py: make_split`): permutation π of the 1587 non-white patches.
  Adaptation set for N = {paper white} ∪ π[:N−1], N ∈ {10, 25, 50, 100, 200}.
  Candidates C = π[199:] (1388 patches, fixed across N).
- Queries: 256 drawn without replacement (RNG [seed, 1]) from TAC-feasible C, so keep-CMYK is
  always a feasible candidate. CV folds: RNG [seed, 2, N].

## Task
Aim a = Lab_S(q). Choose c ∈ C(q) minimizing predicted ΔE00(f̂_T(c), a):
- **free**: TAC(c) ≤ 300%;
- **klock**: TAC(c) ≤ 300% and |K(c) − K(q)| ≤ 10.
Score with the reference Lab_T(c).

## Methods
| ID | Method | Target patches used |
|---|---|---|
| B0 | Keep CMYK (c = q) | 0 |
| B1 | Paper-white media-relative correction of Lab_S | 1 |
| B2 | Corrective quadratic ridge residual (Littlewood & Subbarayan 2006 / Shaw 2003 class): Lab_S + ridge(degree-2 CMYK), α ∈ {1e-3, 1e-2, 1e-1, 1, 10} by 5-fold CV ΔE00 | N |
| B3 | Direct TPS-RBF on target patches | N |
| B4 | Transfer: Lab_S + TPS-RBF residual (Soler 2007-type warp) | N |
| B5 | CV-selection B3 vs B4 (5-fold CV ΔE00 of forward prediction) | N |
| B6 | CV-stacking w·B3 + (1−w)·B4, w ∈ {0, 0.1, …, 1} by 5-fold CV ΔE00 of forward prediction | N |
| O1 | Discrete oracle: min over C(q) of reference ΔE00 | all (reference only) |
| O2 | Surrogate floor, free-K only (stratification only) | all (reference only) |
RBF smoothing ∈ {1e-4, 1e-3, 1e-2, 1e-1} by the same 5-fold CV.

## Metrics
Per split over the 256 queries: mean, P95 and max ΔE00; oracle gap (method − O1); share
≤ 2 and ≤ 3 ΔE00; mean and max TAC; mean |ΔK|. Strata (free only): all, floor-low, floor-high.
Across splits: mean and SD. Paired method differences: mean, 95% CI (t over splits),
Wilcoxon signed-rank p, share of splits where the first method is better.

## Hypotheses (evaluated on seeds 1000–1499, free unless stated)
- **H1 (positive transfer).** F52→F51, PC10→PC11, PC11→PC10 at N ∈ {25, 50} (Addendum 1): B4 < B3 in
  mean ΔE00 by ≥ 0.10, Wilcoxon p < 0.01.
- **H2 (negative transfer associated with hard-to-reproduce colours).** F51→F52 at N ≥ 50:
  B4 − B3 > 0 overall (p < 0.01), and (B4 − B3) in floor-high > (B4 − B3) in floor-low
  (paired over splits, p < 0.01).
- **H3 (stacking baseline).** B6 ≤ min(B3, B4) + 0.05 ΔE00 in every direction and N ≥ 25.
- **H4 (discrete floor).** O1 − mean O2 ≥ 0.5 ΔE00 in at least 4 of 6 directions.

## Decisions after G2
- The proposed method (G4, pre-registered separately before it is run) is
  **conversion-aware stacking**: combination weights chosen by the end-task conversion error
  computed only from the N adaptation patches, not by forward Lab error. It must beat B6
  (and B2) by ≥ 0.10 mean ΔE00 or ≥ 0.30 P95 ΔE00 at N ∈ {25, 50} in F51→F52, without losing
  > 0.05 mean ΔE00 in any other direction.
- H2 fails → the negative-transfer narrative is dropped; the paper becomes a sample-efficiency
  benchmark with the floor analysis.
- H3 holds and no G4 method beats B6 → B6 is reported as the recommended method; negative
  results are reported, not hidden.
- Fixed settings: TAC 300% for all conditions; K tolerance ±10.

## Addendum 1 (04/12/2026, after the prototype seeds 1000–1029, before any final result)
The prototype crashed at N = 10: inside 5-fold CV a training fold of 8 patches can fail to span
CMYK space affinely, so the TPS linear tail is rank-deficient (`LinAlgError`). The 5-seed check
(seeds 900–904) had not hit this case. Changes, made before any final result was seen:
1. **N = 10 is dropped**; N ∈ {25, 50, 100, 200}. H1 is evaluated at N ∈ {25, 50}.
2. Any rank-deficient TPS fit (any N, any fold) is refitted with a constant tail (degree 0)
   instead of crashing; the number of such refits is logged per direction
   (`results/g2_*_fallbacks.txt`) and reported.
No other change. Prototype seeds are re-run with this code.
