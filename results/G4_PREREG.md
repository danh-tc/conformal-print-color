# G4 — Measurement–risk trade-off and colour-dependent analysis (committed before any G4 run)

Date: 04/12/2026. Plan approved by the project owner (G4.1 methods M1–M5, budget accounting,
four pre-run conditions, decision gate; G4.2 colour groups). G4 is the last experimental gate.
Framing: "measured patches" = patches measured on the standardized 1588-patch characterization
chart. No claim about printing cost, material, labour or characterization time.

## Data and splits
- Six directions, analysed per family: F51↔F52 (FOGRA), PC10↔PC11 (APTEC), CR5↔CR6 (CRPC,
  external *reference-data* validation, not real-press validation). T = 1588 unique CMYK.
- Seeds 60000 + s. Prototype s = 0–29, final s = 0–499 (the prototype is a prefix; it is only
  used to check that the code runs and is not used to change anything below).
- Per split one random permutation π of the 1587 non-white patches (one stream). **Every method
  uses the same π**:
  - sparse / adaptation set = π[:B] or π[:A] (nested across budgets);
  - hybrid calibration = π[A:A+N], test = π[A+N:];
  - M3 (paper white, A = 1): adaptation = the paper-white patch, calibration = π[:N], test = π[N:].
- Per-patch tie-break jitter ε from a second stream of the same seed.
- The colour prediction starts from the source lookup (as G3.2–G3.4). Every target measurement
  is counted, including the paper white.

## Methods (G4.1)
| ID | Method | Measured | Accepted |
|---|---|---|---|
| M1a | Source lookup | 0 | all 1588 |
| M1b | Lookup + paper-white correction | 1 | 1587 |
| M2r | Sparse refit, ridge: residual correction (degree-2 CMYK ridge, α = 1, `Residual`) fitted on π[:B] | B | the other 1588 − B |
| M2k | Sparse refit, nonlinear: residual thin-plate RBF (smoothing 1e-3) on π[:B] | B | 1588 − B |
| M3 | G3.4 cfBH: A = 1 paper white, cross-domain `cmyk_ridge` ranker (other families, no target label) | 1 + N + (m − R) = T − R | R |
| M4 | Sparse refit (M2r on π[:A]) + cfBH | A + N + (m − R) = T − R | R |
| M5 | Same model and μ as M4, `mucal` threshold (same score, calibration FDP ≤ q, no finite-sample correction) | T − R | R |

- M4/M5 ranker μ: `cmyk_ridge` = degree-2 ridge on the **out-of-fold** adaptation residuals
  log(ΔE00 + 0.1) (5-fold cross-fit, as the G3.4 A = 50 ranker). Prediction model and ranker
  are fitted on π[:A] only and **frozen** before the calibration labels are read. Calibration
  labels enter only cfBH / mucal; test labels only the evaluation.
- Grids: B ∈ {25, 50, …, 1200} (step 25) for M2r; B ∈ {50, 100, 200, 400, 800, 1200} for M2k.
  A ∈ {50, 100, 200, 400} (M4/M5), N ∈ {50, 100, 200} (M3/M4/M5).
  τ ∈ {1, 2, 3} ΔE00 (2 primary); q ∈ {0.02, 0.05, 0.10, 0.15, 0.20} (0.10 primary, 0.05 sensitivity;
  the rest only trace the risk–measurement curve).
- No hyperparameter is chosen on any target label; all are the values above, fixed now.

## Metrics (every method, cell and split)
Total measured patches, R and R/1588, FDP of the accepted set (= fraction of accepted patches
with ΔE00 ≥ τ; for M1/M2 the accepted set is every unmeasured patch), mean and P95 ΔE00 of the
accepted patches, power, empty rate (R = 0). Across splits: mean, SE, FDP P95, P(FDP > q),
95% Monte Carlo CIs (split bootstrap, 1000 resamples, seed 0).

## Comparisons
1. **Equal initial budget** (descriptive): M2 at B = A + N vs M4 at (A, N): FDP and total measured.
2. **Equal final risk** (primary, retrospective): for f ∈ {0.05, 0.10},
   - Meas_sparse(f) = smallest B on the M2r or M2k grid whose mean FDP ≤ f (1588 if none), the
     better of the two sparse variants;
   - Meas_hybrid(f) = smallest mean total measured over M4 cells (A, N, q grid) with mean FDR ≤ f;
   - Δ(f) = Meas_hybrid − Meas_sparse, CI from the split bootstrap (both envelopes recomputed).
   Both envelopes use test labels, so this is a retrospective benchmark, **not** a deployable rule
   for choosing a budget. Report also, for the fixed hybrid configuration A = 50, N = 100,
   q = 0.10, the sparse B needed to match its realized FDR.
3. **Value of cfBH over a plain threshold** (M4 vs M5, nominal q = 0.10 and 0.05, every A, N):
   FDR vs q + 2 SE, P(FDP > q), FDP P95, total measured.
4. M3 vs M4 at the same N: what a sparse refit adds to the G3.4 pipeline.

## Decision gate (owner's table, operationalised now), primary τ = 2, f = 0.10
Per direction: **hybrid better** if the CI of Δ(0.10) is below 0 and |Δ| > 16 patches (1% of the
chart); **sparse better** if the CI is above 0 and |Δ| > 16; otherwise **equivalent**.
| Outcome over the 6 directions | Paper direction |
|---|---|
| Hybrid better in ≥ 4 and sparse better in none | Risk-controlled sparse printer characterization |
| Sparse better in none, hybrid better in < 4 | Equal measurement, statistical reliability as the contribution |
| Sparse better in all 6 | Narrow claim to reliability assessment; consider conference |
| Anything else | Analyse when conformal selection helps (by family) |
Results are reported per family whatever the outcome. Wording fixed now: "conventional sparse
characterization does not, by itself, provide finite-sample control of the false acceptance
rate at the patch-selection stage."

## G4.2 — colour-dependent analysis (descriptive; no per-group guarantee)
Configurations: M4 (A = 50, N = 100) and M3 (N = 100), q = 0.10, τ = 2, 500 splits, test patches.
Groups from the **predicted** Lab of that method (not from measurements) and from CMYK:
- L*: dark < 40, mid 40–70, light ≥ 70.
- C*: neutral < 10, medium 10–40, saturated ≥ 40.
- Hue: six 60° sectors starting at h = 0°, only for C* ≥ 10 (near-neutrals reported separately).
- TAC = C + M + Y + K (%): [0, 100), [100, 200), [200, 300), ≥ 300.
Per group, pooled over splits: test patches, acceptance rate, mean and P95 ΔE00 of accepted
patches, false acceptance proportion (Σ unsafe accepted / Σ accepted), oracle safe fraction.

## Pre-run checks (unit tests, before the prototype)
- No leakage: M4 prediction, μ and the M2 prediction do not change when calibration or test
  labels are perturbed; adaptation, calibration and test sets are disjoint and nested as stated.
- Budget accounting: total measured + R = 1588 for every selection method.
