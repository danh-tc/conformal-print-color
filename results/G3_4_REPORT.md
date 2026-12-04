# G3.4 Final Validation — report

Branch `g2-proof-of-concept`. Pre-registrations: `G3_4_PREREG.md` (P0–P2, commit d37d30c) and
`G3_4_P3_PREREG.md` (P3, commit f63bb9a), both committed before any run. 500 splits per cell,
q = 0.10, τ = 2 ΔE00, predicted Lab fixed within each comparison. Summaries:
`g34_*_summary.csv`, `g34p3_*_summary.csv` (scripts `summarize_g34.py`, `summarize_g34_p3.py`).
Raw per-split CSVs are committed as `.csv.gz` (GitHub size limit); `gunzip -k` before re-running summaries.
Framing: "reduction" = potential reduction in patches measured on a standardized characterization
chart (R/1588). It is not a saving in printing cost, material, labour or characterization time.

## P0 — fixes
- The summary glob no longer reads `*_summary.csv` (`cpc/matched.raw_files`), and `summarize_g2` no longer hits the KeyError.
- 51 unit tests pass. New tests cover `mucal` validity (the c = ∞ fallback), `mutopk`, the envelope, the raw_files filter, and the CRPC loader audit.

## P1 — same-score baseline (Fogra 51↔52, APTEC PC10↔PC11; primary A as in G3.3)
`mucal` accepts the patches with μ ≥ c, where c is the smallest threshold whose calibration FDP is ≤ q. It uses the same μ as cfBH.

**Nominal q = 0.10:**
- **mucal does not control FDR.** Mean FDR is 0.105–0.162, every cell exceeds q + 2SE, and P(FDP > q) is 0.56–0.98. It accepts 1.4–11.3 more points of R/1588 than cfBH.
- **cfBH controls FDR.** Mean FDR is 0.066–0.096 and P(FDP > q) is 0.35–0.57.

**Matched FDR (envelope, split bootstrap):**
- The pre-registered decision rule returns **"cfBH better at matched FDR"** for all four rankers (`g34_decision_summary.csv`).
- Caveat 1: part of mucal's envelope penalty comes from its FDR overshoot, which pushes its grid points out of the envelope.
- Caveat 2: `mutopk` (the best fixed fraction under the same μ, chosen with test labels, so not deployable) is ≈ cfBH for strong rankers (−1 to +2 points). For res_gpr F52→F51 at f = 0.10, cfBH is 2.1 points below it.
- Reading: the gain over the same-score baseline comes from **calibration**, not from a better ranking. cfBH reaches what the best fixed fraction would give, without knowing that fraction in advance.

## P2a — GPR standardization and colour features
- `cmyk_gpr_std` ≈ `cmyk_gpr`. The undisclosed-standardization concern from G3.3 has no effect.
- `col_gpr − cmyk_gpr_std`:

  | Direction | Difference (points) |
  |---|---:|
  | Fogra | −3.0 to −4.4 |
  | PC10→PC11 | +2.0 / +2.3 |
  | PC11→PC10 | +0.5 |

- `col_ridge − cmyk_ridge`: APTEC −1.2 to −1.4; Fogra +0.8 to +2.2.
- The pre-registered rule gives colour_contributes = **False everywhere**. Colour features are not a claim.

## P2b — stress tests (diagnostic; no guarantee is claimed under violation)

| Scenario | FDR result |
|---|---|
| S0 (as designed) | ≤ q everywhere |
| S3a (noise on both sides) | ≤ q, with lower power |
| S1 (wrong-condition calibration) | F51→F52 0.124–0.126; PC11→PC10 0.101–0.103; conservative in the other two directions |
| S2 (lowest-TAC non-random calibration) | Fogra 0.128–0.152; APTEC 0.35–0.39 (accepts almost everything) |
| S3b (noise on test only) | σ = 0.3: 0.079–0.126; σ = 0.6: 0.115–0.218 |

Conclusion: the guarantee depends on exchangeability between calibration and test patches. Calibration must come from a random sample of the target condition.

## P2c — sensitivity (432 cells)
- 0 cells have FDR > q (max 0.199 at q = 0.2).
- cmyk_ridge R/1588 by N:

  | Direction | N=20 | N=50 | N=100 | N=200 |
  |---|---:|---:|---:|---:|
  | F51→F52 | 12.6% | 20.6% | 20.0% | 19.2% |
  | F52→F51 | 24.9% | 32.9% | 33.3% | 32.3% |
  | PC10→PC11 | 18.2% | 36.9% | 38.2% | 36.8% |
  | PC11→PC10 | 13.7% | 34.4% | 36.0% | 34.4% |

- Empty rate at N = 50 is about 2% for APTEC and 35–50% for Fogra. N ≥ 50 is the practical minimum.

## P3 — third dataset: ISO 15339 CRPC5 ↔ CRPC6
- Audit passed: 1617 rows, 1588 unique CMYK, 29 duplicate groups, M1. Lookup safe fraction: 72.5% at A = 0; 74.2% / 77.8% at A = 1.
- **Caveat:** this is external *reference-data* validation, not independent real-press validation. The CRPC are synthetic, smoothed characterized reference conditions, not measurements of a single press run.

**Pre-registered criteria (`g34p3_criteria_summary.csv`): C1, C2 and C3 all hold, so the dataset confirms.**
- **C1 holds.** cfBH FDR ≤ q + 2SE in all 48 cells (A ∈ {0, 1, 50}, 4 rankers, N ∈ {100, 200}). Coverage: the pre-registered code checks only the lower side (mean ≥ nominal − 3 SE). A two-sided check, added after review, also holds: max |mean − nominal| / SE = 1.49 over 96 cell × radius values.
- **C2 holds.** cmyk_ridge at A = 1 gives:

  | Direction | R/1588 | FDR |
  |---|---:|---:|
  | CR5→CR6 | 53.4% / 51.9% | 0.092 / 0.098 |
  | CR6→CR5 | 61.1% / 58.4% | 0.095 / 0.099 |

  Empty rate is 0.
- **C3 holds.** cmyk_ridge − res_gpr at A = 1 is +49 to +52 points, with CI > 0 in all 4 cells.

**P1 decision rule on CRPC (A = 1): "cfBH equal but better FDR control" for all 4 rankers.**
- mucal has FDR 0.103–0.216 and P(FDP > q) 0.51–0.84.
- On matched FDR, cfBH beats mucal in most cells but not all of them (`matched_better_all_N` = False).
- cfBH is 0.5–3 points below mutopk for cmyk_ridge, and up to 8 points below it for col_ridge CR6→CR5 N = 100.
- Some bootstrap CIs at the envelope boundary are unstable (a wide lower bound when the envelope jumps between grid points). They are reported as computed.

**Review note (after results; does not change the pre-registered verdict).** The decision rule in
`summarize_g34.decision` requires `lo_mucal > 0` in ≥ 3 directions per N. It was written for the 4 Fogra/APTEC
directions. CRPC has only 2, so `matched_better_all_N` is False by construction there. Reported per direction
instead (A = 1, f = 0.10, cfBH − mucal envelope, 95% bootstrap CI):
- 12 of 16 cells have CI > 0.
- CR6→CR5 res_gpr at N = 100 is −1.1 points (CI −1.8 to −0.3): cfBH is worse here.
- Three N = 200 cells have a positive point estimate (+13 to +21 points) but a lower bound below 0: cmyk_ridge in both directions, and col_ridge CR6→CR5. This is the envelope-boundary instability noted above.
- Even with a "both directions" rule, N = 200 would not pass for cmyk_ridge, so the CRPC classification stays "equal but better FDR control".

**Also reported:**
- A = 0 (no target information): R ≈ 0–2%. No useful selection without adaptation.
- A = 50 (ridge correction): R ≈ 84–91% with power 1.0, close to the oracle (99% safe). The smooth synthetic conditions make adaptation almost perfect, so this cell is not representative of real presses.

## Verdict under the owner's decision rules
1. Real data (Fogra, APTEC): **cfBH beats the same-score baseline at the same FDR.** Direction: "Risk-controlled and measurement-efficient selection".
2. CRPC: **cfBH equal but better FDR control.**
3. The third dataset **confirms** (C1–C3), so **continue targeting Q2**.

Recommended framing combines 1 and 2: cfBH's advantage is **finite-sample FDR control with power comparable to the best (non-deployable) fixed fraction**, not a better ranking. The ranker (cmyk_ridge cross-domain residual) drives the reduction size. Limitations to state: dependence on exchangeability (P2b), N ≥ 50, synthetic CRPC, and FDR as an average over charts, not a per-chart guarantee.
