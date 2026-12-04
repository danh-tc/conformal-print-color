# G4: Risk-aware CMYK conversion (pre-registration)

Date: 04/12/2026. Written after the owner's G2 review ("G2 PASS, Conditional Go for G4") and
committed before any G4 seed is run. Later changes go to an addendum with their reason.
Working title: *Risk-Aware CMYK Colour Conversion Across Printing Conditions Using Sparse
Characterization Data*.

Framing (unchanged from G2): discrete evaluation on the 1588 registry patches; no printing,
no DeviceLink. Negative transfer has been observed clearly in **one** of six directions
(F51→F52); no claim is made that it is common in printing. The surrogate floor is not a
physical limit.

## Data, splits, task
As G2 (`aptc/g2.py`): six within-family directions; paper white + N−1 adaptation patches,
N ∈ {25, 50, 100, 200}; 1388 fixed candidates; 256 TAC-feasible queries; TAC ≤ 300%.
- **Primary constraint: klock** (TAC ≤ 300%, |K(c) − K(q)| ≤ 10), because black-generation
  preservation is standard practice in CMYK→CMYK conversion (Cholewo 2000; Zeng 2001, 2003) and
  G2 showed it lowers tail error in F51→F52. **Secondary: free** (TAC only).
- Prototype seeds **2000–2029** (signal check and τ selection, see below).
  Final seeds **3000–3499** (new, disjoint). G1/G2 seeds are not reused.

## Methods
| ID | Method |
|---|---|
| B0 | Keep CMYK |
| B2 | Quadratic corrective residual (as G2) |
| B3 | Direct TPS-RBF (as G2) |
| B4 | Transfer TPS-RBF (as G2) |
| B6 | Forward-error stacking: w by 5-fold CV ΔE00 of forward Lab prediction (as G2) |
| B7 | **Conversion-aware stacking**: w chosen by conversion error on the adaptation bank (below) |
| B8 | B6 + keep-CMYK fallback (τ) |
| P | **Proposed**: B7 + keep-CMYK fallback (τ) |

### B7: conversion-aware weight (uses only the N adaptation patches and source data)
1. Out-of-fold Lab predictions of the N adaptation patches from direct and transfer RBF
   (same folds and smoothing as B6): od_k, ot_k. Stacked OOF prediction ŷ_w(k) = w·od_k +
   (1−w)·ot_k, w ∈ {0, 0.1, …, 1}.
2. Bank aims: Lab_S of every TAC-feasible chart patch (source characterization only).
3. For each aim, choose among the N adaptation patches (feasible under the same constraint as
   the run: TAC, plus K-window for klock) the one minimizing predicted ΔE00(ŷ_w(k), aim);
   score it with the **measured** Lab_T(k) of that adaptation patch. Aims with no feasible
   bank patch are skipped.
4. w = argmin of the mean bank conversion ΔE00 (ties → smallest w). Computed separately for
   free and klock.
This bank is a proxy for the real task (N candidates instead of 1388). Lab_T of test
candidates is never used to choose w or τ.

### Keep-CMYK fallback (B8, P)
After choosing c* by the method's prediction, keep the source CMYK q instead if
pred ΔE00(q) − pred ΔE00(c*) < τ (q is always a feasible candidate). τ grid:
{0.25, 0.5, 1, 1.5, 2, 3}. All τ are computed in every run (sensitivity curve).

### τ selection rule (prototype seeds 2000–2029, klock, applied once, then frozen)
τ* = the **smallest** τ in the grid such that mean P95(P_τ) ≤ mean P95(B0) for every direction
at N = 25 and N = 50. If no τ satisfies it: τ* = argmax over τ of min over (direction,
N ∈ {25, 50}) of [P95(B0) − P95(P_τ)]. B8 uses the same τ*. Limitation, reported: τ* is tuned
on prototype splits of the same six directions that are evaluated on the final seeds.

## Metrics
As G2: mean, P95, max ΔE00, oracle gap, share ≤ 2 and ≤ 3, TAC, |ΔK|; plus **share of
queries kept (fallback rate)** and **share of queries made worse than keep-CMYK by > 1 ΔE00**.
Paired differences with 95% CI over splits and Wilcoxon p.

## Pass criteria (final seeds 3000–3499, klock, τ = τ*)
- **C1 method gain.** F51→F52 at N ∈ {25, 50}: P − B6 ≤ −0.10 mean ΔE00 **or** ≤ −0.30 P95
  ΔE00, with the 95% CI upper bound < 0.
- **C2 tail safety.** Mean P95(P) ≤ mean P95(B0) in all six directions at N ∈ {25, 50}.
- **C3 no harm.** P − B6 ≤ +0.05 mean ΔE00 in every direction and N.
- **C4 attribution.** "Conversion-aware stacking contributes" is claimed only if, in F51→F52
  at N ∈ {25, 50}, both B7 − B6 < 0 and P − B8 < 0 with 95% CIs excluding 0.

Outcomes:
- C1–C4 pass → the method contribution is conversion-aware stacking + selective conversion.
- C1–C3 pass, C4 fails → the contribution is **selective conversion (fallback)**; B7 is
  reported as not adding value.
- C2 fails → tail risk not solved; reported as a negative result.
- C1 fails → no method gain over B6; the paper is an analysis paper with B6 (+ fallback if it
  helps tails) as the recommendation.
The free-K results are reported for every method with the same τ*, as secondary.

## τ* (frozen 04/12/2026 from prototype seeds 2000–2029, before any final seed)
Rule applied by `scripts/select_tau_g4.py` → `results/g4_tau_star.json`: **τ* = 0.25**
(smallest τ with mean P95(P) ≤ mean P95(B0) in all six directions at N = 25, 50 under klock;
minimum margin +0.066). Prototype ran clean (0 RBF fallbacks, all TAC/K assertions passed).
