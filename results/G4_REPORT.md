# G4 — Measurement–risk trade-off: report

Pre-registration `G4_PREREG.md` (commit 7be0060), committed before any run. 500 splits
(seeds 60000–60499), six directions, analysed per family. Summary script: `scripts/summarize_g4.py`.
Outputs: `g4_*_summary.csv`. Raw per-split files are committed as `.csv.gz`.
"Measured" = patches measured on the 1588-patch chart, not printing cost or time.

## Headline
**Pre-registered gate outcome: sparse better in 6/6 directions.** Per the owner's table, this means:
narrow the claim to reliability assessment, and consider a conference venue.

A plain sparse residual refit of the source lookup needs far fewer measured patches than any
cfBH configuration, at the same or lower false-acceptance rate:

| Family | Sparse refit needed for mean FDP ≤ 10% (τ = 2) | Best hybrid (M4) at FDR ≤ 10% | G3.4 pipeline (M3, N = 100) |
|---|---|---|---|
| APTEC | **25 patches** (ridge; FDP 3.1–3.2%, mean ΔE00 0.64) | 101 | 972–1009 |
| CRPC | **25 patches** (ridge; FDP 2.6–2.7%) | 101 | 614–730 |
| FOGRA | **100 patches** (RBF; FDP 6.2–8.3%) | 645–854 | 1588 (paper white alone is useless; empty 99.8%) |

Δ(0.10) = hybrid − sparse:

| Family | Δ (patches) | 95% CI |
|---|---:|---|
| APTEC / CRPC | +76 | 76 to 76 |
| F51→F52 | +754 | 740 to 767 |
| F52→F51 | +545 | 531 to 558 |

Sparse is also better at f = 0.05 and at τ = 1 and τ = 3 in every direction (`g4_envelope_summary.csv`).
At the equal initial budget (B = A + N), the sparse refit has FDP ≤ the hybrid's FDR on APTEC/CRPC,
and it accepts every other patch.

### Why
- **APTEC and CRPC:** the change of condition is a smooth shift. A degree-2 residual ridge on 25–50 random patches reduces the
  error of almost every other patch below 2 ΔE00. Little is left to select, so the hybrid's cost is
  dominated by its own A + N measurements.
- **FOGRA:** the shift is not captured by the degree-2 ridge, whose FDP saturates at 23–31% even with
  1200 patches. The nonlinear RBF residual reaches FDP 6–8% with 100 patches. The pre-registered hybrid
  uses the ridge refit, so it is compared with a much better sparse model.
- **Data caveat (applies in the sparse method's favour):** the registry characterization sets are averaged and smoothed. Real single press sheets carry more noise and would make a sparse refit less accurate. This is untested here.

## What the conformal layer still adds (M4 vs M5)
- cfBH (M3/M4) keeps FDR ≤ q + 2SE in **every** cell (0 failures; all τ, q, A, N).
- The plain calibrated threshold M5, using the same model and μ, fails in **276 of 1080** cells, all on FOGRA.
  - At A = 50, N = 100, q = 0.10, M5 has FDR 0.131–0.149 and P(FDP > q) 0.64–0.65.
  - cfBH has FDR 0.068–0.082, but needs 8–12% more measurements.
- On APTEC and CRPC both rules accept everything, with FDR ≈ 1%.
- So the guarantee matters exactly where the prediction model is misspecified. A sparse refit by itself
  gives no finite-sample statement about the unmeasured patches. Its low FDP above is a retrospective
  average that uses test labels.

## G4.2 — where measurement is still needed (descriptive, pooled over splits; `g4_groups_summary.csv`)

**Hybrid M4 (A = 50, N = 100, q = 0.10, τ = 2).** On APTEC and CRPC it accepts all test patches, and the errors concentrate in a few regions:

| Region | False-accept proportion | Mean ΔE00 of accepted patches |
|---|---:|---:|
| TAC ≥ 300% | 19–21% | 1.3 |
| Near-neutrals (C* < 10) | 4–5% | |
| Dark (L* < 40) | ≈ 4% | |
| Every other group | ≤ 1% | |

On FOGRA the hardest regions are the same:

| Region | Acceptance rate | False-accept proportion |
|---|---:|---:|
| TAC ≥ 300% | 0.6% | 97% |
| Dark (L* < 40) | 13% | 31% |
| TAC 200–300% | 11% | 35% |
| Light / mid tones | 27–36% | |
| Hue sectors 180°–360° | ≈ 37–41% | 7–10% |

**G3.4 pipeline M3 (paper white only).** On APTEC and CRPC:
- Light colours and TAC < 100% are accepted almost entirely (93–99%).
- Dark colours (L* < 40) and TAC ≥ 200% are almost never accepted (0–14%).

Consistent message for the two configurations analysed (M3, M4): **high-TAC and dark colours are where a new
condition must still be measured.** Caveats:
- Only M3 and M4 were analysed by colour region.
- On FOGRA very few high-TAC patches are accepted, so their false-accept proportion rests on few patches.
- Figures are pooled over splits of the same chart. They are not independent prints and not a per-region FDR guarantee.

## Corrections after the owner's review (04/12/2026)
- **Paper white:** M4 and M5 never use the paper white, yet they count it as measured. This biases the hybrid by at most 1 patch and changes no verdict. It is fixed in G4.3, where the white is placed in the hybrid test set.
- **Gate label:** the prereg called the third class "equivalent". It means no method won by > 16 patches with a CI excluding 0, so the summary now labels it **"inconclusive"**. No direction fell in this class.
- **`raw_files`** now reads `.csv.gz` when the plain CSV is absent, so the summaries can be reproduced from the repository.
- **`sparse_at`** reported the wrong variant name in some rows; fixed. The B values were unchanged.

## Pre-registered checks
Unit tests (55 pass) cover the following:
- Sparse and hybrid predictions and μ are unchanged when calibration and test labels are perturbed.
- Adaptation, calibration and test sets are disjoint and nested.
- Measured + R = 1588.

## Implications for the paper (for the owner's decision)
1. The measurement-reduction claim, "cfBH saves X% of measurements", **does not survive** comparison with a
   25–100-patch sparse refit on these data. It should be dropped.
2. What survives:
   - finite-sample FDR control for accept/measure decisions, robust where an uncalibrated threshold is not (276/1080 failures);
   - an honest benchmark that sparse refit is very strong on registry data;
   - the colour-region analysis (TAC and dark regions).
3. A natural, but **not pre-registered**, follow-up would be "nonlinear sparse refit + cfBH": certify a 100-patch RBF
   refit with an extra calibration sample. It would at best tie the sparse refit on measurement count while adding
   the guarantee. It must be labelled exploratory if run.
