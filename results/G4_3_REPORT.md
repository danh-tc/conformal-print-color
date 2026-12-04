# G4.3 — Nonlinear sparse refit + cfBH: report (EXPLORATORY)

Addendum `G4_3_ADDENDUM.md` (commit ef28dac), committed before any G4.3 run, *after* the G4 results
were known. This does not change the G4 pre-registered verdict (sparse better in 6/6). FOGRA51↔52,
τ = 2, same permutations as G4. Prototype of 30 splits: signal (Δ(0.10) ≤ 200), so 500 splits were run.
Summaries: `g43_*_500_summary.csv`.

## Verdict per the addendum: **small overhead**
- Both directions have Δ(0.10) ≤ 100 patches.
- RBF + cfBH keeps FDR ≤ q + 2SE in every cell.

| | F51→F52 | F52→F51 |
|---|---:|---:|
| Best sparse (retrospective, test labels): patches for mean FDP ≤ 10% | 100 (RBF) | 75 (RBF) |
| RBF + cfBH envelope at FDR ≤ 10% | 150 | 150 |
| Δ(0.10), 95% CI | **+50** (50–51) | **+75** (75–75) |
| Δ(0.05), 95% CI | +101 (90–114) | +76 (67–102) |
| Ridge + cfBH (G4 hybrid) envelope at FDR ≤ 10% | 941 | 698 |

## Fixed deployable configuration A = 100, N = 50, q = 0.10 (RBF + cfBH)

| | F51→F52 | F52→F51 |
|---|---:|---:|
| Measured patches | 173 | 158 |
| FDR | 0.072 | 0.058 |
| FDP P95 | 0.102 | 0.081 |
| P(FDP > q) | 0.066 | 0.002 |
| Empty rate | 0 | 0 |
| Mean ΔE00 of accepted patches | 0.80 | 0.69 |
| Extra measurements vs. the sparse RBF B that reaches the same FDR | +48 | +33 |

That sparse B is chosen retrospectively, using test labels.

## Value of the finite-sample correction
- RBF + `mucal` (same model and μ) exceeds q + 2SE in **7 of 16** cells. The failures are mostly at A = 50, with FDR up to 0.110 at q = 0.10 and P(FDP > q) up to 0.67.
- At A = 100, mucal and cfBH are close.
- With the ridge refit, mucal fails in 16 of 16 cells.

## Reading
- With a good nonlinear refit, cfBH turns a sparse characterization into a risk-controlled
  accept/measure decision. The cost is about the calibration sample: roughly 35–75 extra patches, or 2–5% of the chart, at FDR ≤ 10%.
- The sparse refit alone has no label-free way to know that its unmeasured patches meet the risk level.
- A = 50 is too small for the RBF refit. cfBH then rejects many patches (+194 to +311 extra at q = 0.10), so the refit budget matters.
- Limitations:
  - exploratory and post hoc;
  - FOGRA only;
  - registry data are smoothed;
  - the "extra cost" baseline is retrospective, chosen with test labels, so it flatters the sparse method.
