# G3.4 — Final validation: pre-registration for P0–P2 (committed before any G3.4 run)

Date: 04/12/2026. Approved by the project owner ("GO G3.4", priority P1). P3 (third independent
dataset) is pre-registered separately once its data files are available.

Common: four directions; primary cells A = 50 (Fogra), A = 1 (APTEC); fixed predicted Lab
(lookup pipeline of G3.2/G3.3); τ = 2, q = 0.10 unless stated. Prototype 30 splits
(seeds 40000–40029), final 500 splits (seeds 40000–40499); the prototype only checks that the
code runs and is not used to change anything below. Reported for every rule: FDR, FDP P95,
P(FDP > q), R/1588, power, empty rate. Paired 95% CIs over splits (normal approximation);
matched-FDR envelope CIs by split bootstrap (1000 resamples).

## P0 — reproducibility

- `summarize_g33.py` reads only raw files (`g33_{kind}_{SRC}_{TGT}.csv`), never `*_summary.csv`.
- Unit tests: file selection, the envelope function, and the new same-score baselines.

## P1 — value of conformal selection versus the ranking itself

Rankers: `res_gpr`, `res_rbf`, `col_ridge`, **`cmyk_ridge`** (added; the strongest ranker on
APTEC in G3.3). For every ranker the same score μ(x) is used by all same-score rules below.

New same-score rules (accept the patches with the largest μ):
- `mucal` (calibration threshold, no finite-sample correction): candidate thresholds are all
  calibration μ values plus a label-free grid of the 0.5%, 1%, …, 99.5% quantiles of μ over the
  chart (fine grid). Choose the smallest threshold c such that the calibration FDP of
  {i ∈ cal : μ_i ≥ c} is ≤ q (FDP of an empty set = 0); accept test patches with μ ≥ c.
  Evaluated at q in the cfBH grid {0.02, 0.05, 0.10, 0.15, 0.20, 0.30}.
- `mutopk` (fixed fraction): accept the top-k fraction of test patches by μ, k ∈
  {1%, 2%, …, 95%} (1-point steps). Its envelope at FDR level f (choosing k with test labels)
  is an upper reference for any fixed-fraction rule with that ranking; it is not a deployable rule.

Existing rules kept: `cfbh`, `naive`, `cpnorm`, `plugin` (G3.3 grids).

Endpoints:
- E1: at nominal q = 0.10, `cfbh` versus `mucal`: FDR, FDP P95, P(FDP > q), R/1588, paired
  difference in R/1588.
- E2: matched-FDR envelopes at f ∈ {0.05, 0.10}: `cfbh` minus `mucal`, and `cfbh` minus `mutopk`.
- Decision rule (from the project owner's plan, fixed now), applied per ranker at the primary cells:
  - "cfBH better at matched FDR": E2 `cfbh − mucal` > 0 with bootstrap CI above 0 at f = 0.10
    in ≥ 3 of 4 directions for both N.
  - "cfBH equal but better FDR control": otherwise, if at q = 0.10 `mucal` has FDR > q + 2 SE
    or P(FDP > q) at least 0.05 higher than `cfbh` in ≥ 2 directions.
  - "trade-off": otherwise.

Sensitivity (G3.3 part C) repeated with `cmyk_ridge` added: N ∈ {20, 50, 100, 200},
q ∈ {0.05, 0.10, 0.20}, τ ∈ {1, 2, 3}.

## P2a — uniform GPR preprocessing

Add `cmyk_gpr_std`: GPR on standardized CMYK, identical kernel and settings to `col_gpr`
(GPRScaled). Endpoint: paired `col_gpr − cmyk_gpr_std`. The G3.3 feature rule is re-applied
with `cmyk_gpr_std` in place of `cmyk_gpr`. N ∈ {100, 200}.

## P2b — stress tests (diagnostic; no guarantee is claimed under violation)

Rankers `res_gpr` and `cmyk_ridge`; N = 100; q = 0.10; primary cells; 500 splits.
- S0 (reference): standard random calibration.
- S1 wrong-condition calibration: calibration scores computed with the same predictor and
  ranker but against the **reverse direction's** target labels (for F51→F52, residuals of
  the F52→F51 pipeline at the same A and the same calibration indices); test on the true target.
- S2 non-random calibration: the N calibration patches are the N lowest-TAC patches not used
  for adaptation (deterministic, light colours); test = all remaining patches.
- S3a measurement noise, exchangeable: i.i.d. Gaussian noise added to target Lab of every
  patch (calibration and test), σ ∈ {0.3, 0.6} per channel, drawn per split; safety is judged
  on the noisy values.
- S3b production noise, non-exchangeable: calibration on clean reference values, test safety
  judged on noisy values (σ ∈ {0.3, 0.6}).
Expectation stated now: S0 and S3a keep FDR ≤ q; S1, S2 and S3b may not.

## Framing constraint (recorded)

Results are potential reductions in the number of patches to measure on standardized
characterization charts. They do not demonstrate savings in printing cost, material, labour
or characterization time.
