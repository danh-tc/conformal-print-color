# G4 report: risk-aware CMYK conversion (500 splits)

Date: 04/12/2026. Protocol `G4_PREREG.md` (committed before any G4 seed; τ* = 0.25 frozen from
prototype seeds 2000–2029 before the final run). Final seeds 3000–3499, run as 60 chunks of 50
seeds after a machine restart interrupted the first attempt (no partial results from the first
attempt were used). 0 RBF fallbacks; all TAC and K-window assertions passed.
Tables: `results/g4_final_summary.md`, `results/g4_final_summary.csv`,
`results/g4_final_paired_*.csv`.

## Verdict (primary constraint klock, τ* = 0.25)
| Criterion | Result | Numbers |
|---|---|---|
| C1 method gain vs B6, F51→F52, N = 25, 50 | **FAIL** | P − B6 mean +0.007 (CI −0.002, +0.015), +0.006 (+0.002, +0.011); P95 −0.03 (−0.06, +0.002), −0.01 (−0.03, +0.006) |
| C2 P95(P) ≤ P95(keep CMYK), all directions, N = 25, 50 | **FAIL (11/12)** | F51→F52 N = 25: 11.717 vs 11.707 (+0.01). B6 also fails there (11.746) |
| C3 no harm vs B6 (≤ +0.05) | **PASS** | max +0.022 (F52→F51, N = 25) |
| C4 conversion-aware weighting contributes | **FAIL** | B7 − B6, F51→F52: +0.003 (N = 25), −0.004 (N = 50), CIs include 0 |

Outcome by the pre-registered rules: **no method gain over B6 under the primary constraint.**
The paper becomes an analysis paper with B6 under K-lock as the recommended configuration; the
proposed method is reported as a negative result.

## Primary (klock), F51→F52, mean / P95 ΔE00
| N | B0 keep | B2 | B3 | B4 | B6 | B7 | B8 (B6 + fb) | P (B7 + fb) |
|---|---|---|---|---|---|---|---|---|
| 25 | 6.43 / 11.71 | 5.77 / 12.84 | 5.82 / 12.08 | 5.58 / 12.21 | **5.46** / 11.75 | 5.46 / 11.72 | 5.46 / 11.73 | 5.47 / 11.72 |
| 50 | 6.43 / 11.71 | 5.59 / 12.34 | 5.29 / 11.48 | 5.32 / 11.90 | **5.19** / 11.42 | 5.18 / 11.41 | 5.20 / 11.43 | 5.19 / 11.41 |

Under K-lock every stacking variant lands within 0.01 mean and 0.04 P95 of each other. The
fallback (τ = 0.25) keeps the source CMYK for ~7 percentage points more queries (F51→F52: 33%
vs 26%) and lowers the share of queries made > 1 ΔE00 worse than keep-CMYK from 5.7% to 5.0%
(N = 25), but this does not move mean or P95 measurably.

## Secondary (free K, same τ*), F51→F52
| N | B0 | B6 mean / P95 | B7 mean / P95 | P mean / P95 |
|---|---|---|---|---|
| 25 | 6.43 / 11.71 | 5.38 / 13.41 | 5.29 / 12.66 | **5.28 / 12.63** |
| 50 | 6.43 / 11.71 | 4.90 / 11.78 | 4.86 / 11.59 | **4.87 / 11.58** |

- B7 − B6 (free, mean): −0.096 (CI −0.122, −0.070) at N = 25; −0.035 (−0.049, −0.022) at N = 50.
- P − B6 (free, P95): **−0.78 (CI −1.00, −0.56)** at N = 25; −0.20 (−0.31, −0.10) at N = 50.
- In the other five directions B7 and B6 differ by ≤ 0.02 (free) in mean.
This is a **secondary, non-confirmatory** result: free-K was pre-registered as secondary, so
it cannot be used to declare G4 passed. Even with this gain, free-K P95 at N = 25 (12.63) is
still worse than keep-CMYK (11.71); K-lock B6 (11.75) is better.

## What G4 shows
1. **The K constraint, not the weighting scheme, controls tail risk.** Under K-lock the tail at
   N = 25 is already at the keep-CMYK level (11.75 vs 11.71); free-K methods are 0.9–1.7 worse.
   This is the main practical result of G4.
2. **Conversion-aware weighting matters only when K is free** (secondary): it lowers P95 by
   ~0.8 ΔE00 at N = 25 in F51→F52, consistent with forward-error CV choosing too little direct
   weight for hard colours (mean w on direct: B6 0.19, B7 0.25 at N = 25). With K locked the
   two weightings choose almost the same w and the same CMYK.
3. **The keep-CMYK fallback at τ = 0.25 is nearly inert** for mean and P95, though it does lower
   the share of "made clearly worse" colours slightly. Larger τ (prototype: τ ≥ 1.5) made P95
   worse than keep-CMYK, so a stronger fallback is not a fix.
4. **No method makes the tail strictly safe at N = 25 in F51→F52**; the best is 0.01–0.04 ΔE00
   above keep-CMYK P95. At N = 50 all stacking variants under K-lock beat keep-CMYK P95.

## Implications for the paper (for discussion with the owner)
- Claimable from confirmatory results (G2 + G4): benchmark; transfer helps compatible
  conditions; negative transfer in F51→F52 associated with hard colours; stacking (B6) is a
  strong, safe default; K-lock is what removes the tail risk.
- Not claimable: a new method beating B6 under the primary constraint.
- A follow-up with free-K as the primary constraint would have to be a new pre-registered gate
  on new seeds, stating that its motivation came from this secondary result.
