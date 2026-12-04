# G4.3 — Nonlinear sparse refit + cfBH (EXPLORATORY addendum, committed before any G4.3 run)

Status: **exploratory**, proposed by the project owner *after* the G4 results were known
(G4: sparse better in 6/6 directions). It does not replace or modify the G4 pre-registered
verdict. Question: does cfBH add statistical risk control to a *good* nonlinear sparse
characterization at a small extra measurement cost?

## Design (fixed now)
- Directions: F51→F52, F52→F51 (FOGRA; ridge refit is misspecified there).
- Same seeds and permutation as G4 (60000 + s), so sparse sets are nested and shared.
- Methods, τ = 2:
  1. Sparse ridge (G4 M2r), B ∈ {25, 50, …, 1200}.
  2. Ridge + cfBH (G4 M4).
  3. Sparse RBF: thin-plate residual RBF (smoothing 1e-3, as G4 M2k), B ∈ {25, 50, …, 1200}.
  4. **RBF + cfBH**: RBF residual refit on π[:A], frozen; ranker = degree-2 ridge on 5-fold
     cross-fitted RBF adaptation residuals log(ΔE00 + 0.1); calibration π[A:A+N]; cfBH.
  5. RBF + `mucal` (same model and μ, no finite-sample correction) — contrast only.
- A ∈ {50, 100}, N ∈ {50, 100}; q ∈ {0.05, 0.10} primary, {0.02, 0.15, 0.20} only to trace the curve.
- Paper white (fix after the G4 review): it is never used by methods 1–5, so it is placed in the
  **test** set of the hybrids, as it is in the accepted set of the sparse methods. (In G4 the
  hybrids counted it as measured: a ≤ 1-patch bias against the hybrid, disclosed in the G4 report.)
- 30 splits first, then 500 if the prototype shows a signal (below).

## Endpoints (fixed now)
- E1, extra cost: for each RBF + cfBH cell, measured − B_RBF(f), where f is the cell's own mean
  FDR and B_RBF(f) is the smallest sparse-RBF B with mean FDP ≤ f (retrospective, uses test labels).
- E2: envelope Δ(f) = Meas(RBF + cfBH) − Meas(best sparse), f ∈ {0.05, 0.10}, split bootstrap CI.
- E3: FDR ≤ q + 2SE for RBF + cfBH in every cell; P(FDP > q), FDP P95 and empty rate also reported. The same quantities are reported for RBF + mucal.
- **Signal for 500 splits:** Δ(0.10) ≤ 200 patches in at least one direction at 30 splits.
- **Interpretation at 500 splits:**
  - "small overhead": Δ(0.10) ≤ 100 patches (≈ one calibration sample of N = 100) in both directions, with E3 holding;
  - "moderate": ≤ 200 in both;
  - otherwise "not useful".
- Whatever the outcome, the result is reported as exploratory.
