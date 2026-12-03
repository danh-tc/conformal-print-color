# G3.2 — Pre-registration: ranking ablation (committed before any G3.2 run)

Date: 04/12/2026. Approved by the project owner ("GO G3.2").

## Goal

Hold the predicted Lab fixed and vary **only** the reliability ranking μ̂(x) used by cfBH.
Question: does a ranking adapted to printed colour, or learned from independent
cross-domain transfer residuals, accept more patches than the residual rankings of G2/G3.1
while keeping FDR ≤ q?

## Fixed prediction (identical for every ranker)

Source lookup on the shared chart:
- A = 0: ŷ(x) = Lab_src(x).
- A = 1: media-relative paper-white correction of Lab_src (as in G2).
- A = 50: Lab_src + ridge residual correction (degree-2 CMYK, α = 1) fitted on the 50 adaptation patches (as in G2).

Normalized CP and the r_CP baseline use u(x) from each ranker and are reported descriptively only.

## Rankers (all fixed now; none uses calibration or test labels of the evaluated target)

Every ranker outputs a predicted log error m(x) = E[log(ΔE00 + 0.1)] and a scale s(x);
μ̂(x) = expit((log(τ + 0.1) − m(x)) / (2 s(x))). For regressors without a predictive
standard deviation, s is the training residual SD (a constant), so μ̂ is monotone in m.

| Name | Training residuals | Regressor / inputs |
|---|---|---|
| `random` | none | μ̂ ~ U(0, 1) per patch, drawn per split from an independent stream |
| `res_poly` | A ≤ 1: source OOF ΔE00 of the degree-4 polynomial. A = 50: 5-fold cross-fitted ΔE00 on the 50 adaptation patches | GPR on CMYK (A ≤ 1, as G2); A = 50: ridge, degree-2 CMYK, α = 1 |
| `res_rbf` | as above, with the thin-plate RBF source OOF (A ≤ 1) | GPR on CMYK (A ≤ 1); A = 50: thin-plate RBF, smoothing 1.0 |
| `res_gpr` | as above, with the GPR source OOF (A ≤ 1) | GPR on CMYK (both). This is the G2/G3.1 default ranking |
| `colour` | A ≤ 1: cross-domain transfer residuals (below). A = 50: the 50 adaptation residuals | Ridge, degree 2, α = 1, on standardized colour features of the predicted Lab and the recipe: L*, C*, a*, b*, TAC/100 |
| `xd` | cross-domain transfer residuals (below) | GPR on CMYK |
| `xd_adapt` (A = 50 only) | cross-domain prior + 50 adaptation residuals | GPR on CMYK fitted to log(ΔE00 + 0.1) − m_xd(x); m = m_xd + GPR mean |

**Cross-domain transfer residuals.** For a target in one family, the training residuals
come only from the *other* family (Fogra ↔ APTEC): for each of its two directions, compute
the same prediction pipeline at the same A (A = 0: lookup; A = 1: white-corrected lookup;
A = 50: lookup + residual correction fitted on a fixed random set of 50 patches drawn with
seed 0, residuals on the remaining patches). Average log(ΔE00 + 0.1) over the two directions
per CMYK patch. No label from the evaluated source/target pair is used. Because all domains
share the ISO 12642-2 chart, these residuals are indexed by the same CMYK tuples.

## Protocol

- Directions: F51→F52, F52→F51, PC10→PC11, PC11→PC10.
- A ∈ {0, 1, 50}; N ∈ {100, 200}; q = 0.10; τ = 2; α = 0.10.
- 500 splits per direction, seeds 20000–20499 (new; disjoint from G2/G3.1 seeds). Same split
  for every ranker (paired comparison); random streams as in G2 v2.
- Hyperparameters fixed above. No ranker is tuned, selected or modified after seeing any
  G3.2 result. Any later change is reported as exploratory.

## Endpoints

- Primary: mean R/1588 of cfBH, and paired difference (95% CI, normal approximation over
  the 500 splits) of each ranker versus `res_gpr`, at A = 50 for the Fogra directions and
  A = 1 for the APTEC directions (the G3.1 pre-registered configurations), N = 100 and 200.
- FDR requirement: mean FDP ≤ q + 2 SE for every ranker reported as an improvement.
- Secondary: power, empty-selection rate, FDP P95, all other (A, N) cells, normalized-CP
  radius versus global, and the A = 0 cells (does any ranker make zero-shot usable).
- `random` is the floor: with an uninformative ranking cfBH must still control FDR.

## Interpretation rules (fixed now)

- A ranker "improves" on `res_gpr` in a direction if the paired CI of the R/1588
  difference excludes 0 and its FDR passes the requirement.
- A printing-specific contribution is claimed only if `colour`, `xd` or `xd_adapt` improves
  in at least three of the four directions at its primary cell, for both N.
- Otherwise the result is reported as negative or mixed, without changing the rankers.
