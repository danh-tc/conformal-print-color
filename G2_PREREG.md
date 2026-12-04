# G2: Discrete CMYK-to-CMYK benchmark (DRAFT pre-registration, not yet approved)

Date: 04/12/2026. Status: **draft for the project owner's approval.** Nothing below has been run
on G2 seeds. After approval this file is committed unchanged before the first G2 run; any later
change is logged in an addendum with its reason.

Framing: all results are on the 1588 registry patches of each condition. No printing, no
continuous conversion, no ICC DeviceLink is built or validated. "Measured patches" = patches of
the standardized characterization chart.

## Data
- F51, F52 (FOGRA), PC10, PC11 (APTEC), CR5, CR6 (ISO 15339 CRPC), loader and SHA-256 as in
  `aptc/data.py`. Six within-family directions. CRPC is a sanity family (see G1 finding 7).

## Splits
- Prototype: seeds 1000–1029 (code check only, nothing changed afterwards). Final: seeds
  1000–1499 (prototype is a prefix). G1 seeds 0–29 are not reused.
- Per split: permutation π of the 1587 non-white patches. Adaptation set for budget N =
  {paper white} ∪ π[:N−1] (paper white always measured and counted). N ∈ {10, 25, 50, 100, 200}.
- Candidates C = all patches not in {paper white} ∪ π[:199] (fixed across N, 1388 patches).
- Queries: 256 drawn (second RNG stream) from TAC-feasible C.

## Task
Aim a = Lab_S(q). Choose c ∈ C(q) minimizing predicted ΔE00(f̂_T(c), a), where C(q) is
- **free**: TAC(c) ≤ 300%;
- **klock**: TAC(c) ≤ 300% and |K(c) − K(q)| ≤ 10 (black-generation preserving).
Score with the reference Lab_T(c). Ties broken by smaller CMYK distance to q.

## Methods (all use only the N adaptation patches of T and the full source chart)
| ID | Method |
|---|---|
| B0 | Keep CMYK (c = q) |
| B1 | Paper-white media-relative correction of Lab_S (ICC / substrate correction) |
| B2 | Corrective quadratic ridge residual in CMYK (Littlewood & Subbarayan 2006 / Shaw 2003 class): Lab_S + ridge(degree 2, α by CV) |
| B3 | Direct TPS-RBF on target patches only |
| B4 | Transfer: Lab_S + TPS-RBF residual (Soler 2007-type warp) |
| B5 | CV-selection between B3 and B4 (5-fold CV ΔE00) |
| B6 | CV-stacking w·B3 + (1−w)·B4, w ∈ {0, 0.1, …, 1} by 5-fold CV ΔE00 |
| O1 | Discrete oracle: min over C(q) of reference ΔE00 |
| O2 | Surrogate continuous floor: TPS-RBF on all 1588 target patches, inverted under the same constraint (labelled as surrogate) |
RBF smoothing ∈ {1e-4, 1e-3, 1e-2, 1e-1} chosen by 5-fold CV on the adaptation set. 5-fold CV
folds from a third RNG stream.

## Metrics
Per split, over the 256 queries: mean ΔE00, P95 ΔE00, max ΔE00, oracle gap (method − O1),
share with ΔE00 ≤ 2 and ≤ 3, mean and max TAC of chosen CMYK, mean |ΔK|. Then mean and SD over
splits; paired differences between methods with Wilcoxon signed-rank over splits.

Gamut stratification (risk 1): query is **in-gamut** if O2 ≤ 1.0 ΔE00, else out-of-gamut. All
metrics also reported per stratum. Secondary out-of-gamut score: ΔE00 between the chosen
patch and the O2 surrogate reproduction (distance to the best reachable colour), labelled as
surrogate.

## Pre-specified hypotheses and decisions
- **H1 (positive transfer).** For F52→F51, PC10↔PC11 at N ∈ {10, 25, 50}: B4 < B3 in mean ΔE00
  by ≥ 0.10, Wilcoxon p < 0.01.
- **H2 (gamut-dependent negative transfer).** For F51→F52 at N ≥ 50: B4 − B3 > 0 overall, and
  (B4 − B3) out-of-gamut > (B4 − B3) in-gamut, both paired over splits, p < 0.01.
- **H3 (stacking baseline).** B6 ≤ min(B3, B4) + 0.05 ΔE00 in every direction and N.
- **H4 (discrete floor).** O1 − O2 ≥ 0.5 ΔE00 in at least 4 of 6 directions.

Decision at the end of G2:
- H2 holds → G3 studies gamut-dependent transfer (hue, lightness, chroma, K) and G4 proposes a
  region-aware rule that must beat B6 by ≥ 0.10 ΔE00 mean or ≥ 0.30 P95 in F51→F52 without
  losing > 0.05 elsewhere.
- H2 fails (out-of-gamut gap not larger) → the negative-transfer narrative is dropped; the
  paper is reframed as a sample-efficiency benchmark with the gamut floor analysis.
- H3 holds and no G4 rule beats B6 → B6 is reported as the recommended method and the paper is
  an analysis paper. This result is reported honestly, not hidden.

## Open decisions for the owner (defaults in bold)
1. TAC limit: **300% for all conditions**, or per-condition limits from the standards.
2. K tolerance in klock: **±10**.
3. Add the 24 cross-family directions in G3 as stress tests: **yes, G3, labelled artificial**.
4. N grid includes N = 10: **yes**.
