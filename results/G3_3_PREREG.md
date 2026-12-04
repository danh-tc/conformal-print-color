# G3.3 — Pre-registration (committed before any G3.3 run)

Date: 04/12/2026. Approved by the project owner ("GO G3.3": feature ablation, matched-FDR
comparison without tuning on test labels, sensitivity in N, q and τ).

Common to all parts:
- Directions F51→F52, F52→F51, PC10→PC11, PC11→PC10.
- Primary cells as in G3.1/G3.2: A = 50 for Fogra, A = 1 for APTEC.
- Fixed predicted Lab (lookup pipeline of G3.2). 500 splits per direction, seeds 30000–30499
  (new). Same split for every method (paired). Random streams as in G2 v2.
- Paired 95% CIs: normal approximation over splits (part A, C); split bootstrap with 1000
  resamples (part B).
- No method, grid or hyperparameter is changed after seeing G3.3 results; anything added
  later is labelled exploratory.

## Part A — feature ablation (2 × 2)

Same training residuals within a cell; only inputs and regressor vary.
- Training residuals: A = 1 → the cross-domain rows of G3.2 (both directions of the other
  family, stacked, one row per patch and direction, white excluded); A = 50 → the 50
  cross-fitted adaptation residuals of the split.
- Inputs: `cmyk` = CMYK/100; `col` = L*, C*, a*, b* of the predicted Lab and TAC/100.
  Both standardized.
- Regressors: `ridge` = degree-2 polynomial ridge, α = 1 (scale = training residual SD);
  `gpr` = GPR, ARD RBF + white noise, normalize_y (scale = predictive SD).
- Rankers: `cmyk_ridge`, `cmyk_gpr`, `col_ridge`, `col_gpr`. At A = 1, `col_ridge` equals the
  G3.2 `colour` ranker. At A = 50, `cmyk_ridge` and `cmyk_gpr` equal G3.2 `res_poly` and `res_gpr`.
- Endpoint: cfBH R/1588 at q = 0.10, τ = 2, N ∈ {100, 200}; paired differences
  `col_ridge − cmyk_ridge` and `col_gpr − cmyk_gpr`.
- Rule: colour features "contribute" in a cell if both differences have CIs above 0 and
  FDR ≤ q + 2 SE. The feature claim is made for a family only if it holds in both directions
  of that family and both N.

## Part B — matched-FDR comparison

Rankers: `res_gpr`, `res_rbf`, `col_ridge`. Methods and fixed grids:
- `cfbh`: q ∈ {0.02, 0.05, 0.10, 0.15, 0.20, 0.30}.
- `naive`: accept r̂(x) < t, t ∈ {0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0}.
- `cpnorm`: accept u(x)·s_(k) < τ (normalized CP radius), α ∈ {0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50}.
- `plugin`: per split, choose the largest t in the `naive` grid whose **calibration-set** FDP of
  {r̂ < t} is ≤ q (empirical calibration without a finite-sample correction), q in the `cfbh` grid;
  accept test patches with r̂ < t.
Each grid point gives (mean empirical FDR, mean R/1588) over splits. For each method, the
achievable reduction at FDR level f is the upper envelope: max mean R/1588 over grid points
with mean FDR ≤ f. Levels f ∈ {0.05, 0.10}. Test labels enter only this evaluation, never the
choice of a deployed parameter (`cfbh`, `plugin` choose from q and calibration data only).
- Endpoint: envelope R(f) of `cfbh` minus the best baseline envelope, per ranker, with
  bootstrap CI over splits (the envelope is recomputed in every resample).
- Also reported: `plugin` and `cfbh` at nominal q = 0.10 (FDR, R/1588, FDP P95), since
  `plugin` is the natural rule with the same information as cfBH but no guarantee.

## Part C — sensitivity

cfBH with rankers `res_gpr` and `col_ridge`; N ∈ {20, 50, 100, 200}; q ∈ {0.05, 0.10, 0.20};
τ ∈ {1, 2, 3}. Report FDR, FDP P95, R/1588, empty rate, power, oracle safe fraction, and
coverage of global and normalized CP at α ∈ {0.10, 0.05}. Descriptive; the guarantee does not
cover choosing (q, τ) after the fact. Expected from G1: N = 20 at q = 0.05 can only select
almost all or nothing (R_min/m ≈ 95%).
