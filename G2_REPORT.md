# G2 report: discrete CMYK-to-CMYK benchmark (500 splits)

Date: 04/12/2026. Protocol: `G2_PREREG.md` (revision 2 + addendum 1), committed before any
G2 seed. Final seeds 1000–1499 (prototype 1000–1029 is a prefix and ran clean). 0 RBF
constant-tail fallbacks in all 12 runs. All TAC and K-window assertions passed.
Full tables: `results/g2_final_summary.md`, `results/g2_final_summary.csv`, paired tests
`results/g2_final_paired_*.csv`; per-split aggregates `results/g2_final{A,B}_*.csv.gz`.

Reminder: 500 splits re-sample one chart per condition. CIs below measure split-to-split
variability within a direction, not generalization to new printing conditions (n = 6
directions, 3 families).

## Verdict
| Hypothesis | Result |
|---|---|
| H1 positive transfer (F52→F51, PC10↔PC11, N = 25, 50) | **Pass.** B4 − B3 = −0.57, −0.20 (F52→F51); −1.11, −0.38 (PC10→PC11); −1.40, −0.54 (PC11→PC10); all p < 0.001 |
| H2 negative transfer in F51→F52 at N ≥ 50, larger in floor-high | **Pass, with caveats below.** B4 − B3 = +0.42, +0.39, +0.23 (N = 50, 100, 200; CIs exclude 0); interaction (floor-high − floor-low) = +1.07, +0.78, +0.43, p < 0.001 |
| H3 stacking within 0.05 of best single model | **Pass.** max(B6 − min(B3, B4)) = +0.020 (F52→F51, N = 25) |
| H4 discrete floor ≥ 0.5 in ≥ 4/6 directions | **Pass, 6/6.** O1 − O2 = 1.12 to 2.69 |

Per the pre-registered decision rules, the negative-transfer narrative stays, and G4 proceeds
with conversion-aware stacking, which must beat B6 and B2.

## Main results (free, mean ΔE00, mean over 500 splits)
| Direction | B0 keep | B1 white | N | B2 quad | B3 direct | B4 transfer | B5 CV-sel | B6 stack | O1 oracle |
|---|---|---|---|---|---|---|---|---|---|
| F51→F52 | 6.45 | 6.39 | 25 | 6.25 | 6.01 | 5.99 | 5.99 | **5.37** | 4.51 |
| | | | 50 | 6.02 | 5.25 | 5.67 | 5.67 | **4.91** | |
| | | | 100 | 5.75 | 4.89 | 5.28 | 5.22 | **4.67** | |
| F52→F51 | 6.45 | 6.51 | 25 | 3.34 | 3.75 | **3.18** | 3.18 | 3.20 | 2.73 |
| | | | 50 | 3.15 | 3.09 | **2.89** | 2.89 | 2.90 | |
| PC10→PC11 | 2.73 | 2.58 | 25 | 2.25 | 3.36 | 2.24 | 2.24 | **2.23** | 2.17 |
| | | | 50 | 2.21 | 2.59 | 2.21 | 2.21 | **2.20** | |
| PC11→PC10 | 2.73 | 2.55 | 25 | 2.16 | 3.55 | **2.15** | 2.15 | **2.15** | 2.08 |
| | | | 50 | 2.13 | 2.66 | **2.12** | 2.12 | **2.12** | |
| CR5→CR6 | 1.62 | 1.83 | 25 | 1.54 | 2.78 | **1.53** | 1.53 | **1.53** | 1.49 |
| CR6→CR5 | 1.62 | 1.79 | 25 | 1.55 | 2.72 | 1.54 | 1.54 | **1.52** | 1.50 |

### P95 ΔE00 (free), F51→F52
| N | B0 keep | B2 | B3 | B4 | B6 |
|---|---|---|---|---|---|
| 25 | **11.71** | 18.86 | 13.96 | 17.87 | 13.18 |
| 50 | **11.71** | 18.06 | 12.90 | 17.45 | 11.91 |
| 100 | 11.71 | 16.34 | 12.03 | 14.87 | **11.16** |
| 200 | 11.71 | 14.88 | 11.45 | 12.50 | **10.99** |

## Findings
1. **Transfer helps compatible conditions strongly at small N.** At N = 25, transfer cuts mean
   ΔE00 by 1.1 to 1.4 vs direct RBF in PC and CRPC, and transfer is within 0.03 to 0.07 of the
   discrete oracle there. Direct RBF at N = 25 is worse than keeping the CMYK in PC and CRPC.
2. **F51→F52 is the only harmful-transfer case.** Transfer is worse than direct from N = 50
   (+0.42 ΔE00, direct better in 88% of splits). At N = 25 there is no difference (−0.03, CI
   includes 0).
3. **The harm is concentrated in colours hard to reproduce in FOGRA52 (floor-high, 53.5% of
   aims).** F51→F52, N = 50, floor-low: transfer is *better* than direct (2.45 vs 2.61);
   floor-high: transfer is worse (8.47 vs 7.55). Caveat (association, not cause): the
   interaction is positive in 4 other directions too (floor-high colours benefit less from
   transfer in general), and negative in PC11→PC10 (only 0.7% floor-high aims). What is
   specific to F51→F52 is that floor-high colours are the majority, which flips the overall sign.
4. **The K constraint changes the picture.** Under klock (|ΔK| ≤ 10), F51→F52 transfer − direct
   is only +0.03 (N = 50) and +0.08 (N = 100), and transfer is better at N = 25 (−0.25). Much of
   the free-K harm comes from transfer choosing a different K in hard colours.
5. **Stacking (B6) is a very strong baseline.** It is best or tied in every direction and N
   (largest loss +0.02). In F51→F52 it beats direct by 0.64 (N = 25) and 0.34 (N = 50).
   CV-selection (B5) gives almost nothing over transfer, because forward CV error on measured
   patches nearly always prefers transfer (direct chosen in 0.2% of F51→F52 splits at N = 25,
   4% at N = 50).
6. **The quadratic corrective model (B2, Littlewood/Shaw class)** is close to transfer in
   compatible pairs (within 0.02) but clearly worse in FOGRA (by 0.15 to 1.1 vs B6)
   and has the worst P95 in F51→F52.
7. **Paper-white correction alone (B1) is not a useful conversion.** It is worse than keeping
   CMYK in F52→F51 and CRPC, and better only in PC (2.55–2.58 vs 2.73).
8. **Tail risk at small N.** In F51→F52, every learning method has a worse P95 than simply
   keeping the CMYK at N ≤ 50 (B6 13.18 and 11.91 vs 11.71). A conversion that makes the worst
   colours worse is a practical problem for colour management, and a target for G4.
9. **Remaining headroom is small except in F51→F52 at small N.** Gap B6 − O1: F51→F52 0.86
   (N = 25), 0.41 (N = 50), 0.16 (N = 100); all other directions ≤ 0.47 at N = 25 and ≤ 0.17
   at N = 50. The discrete oracle itself sits 1.1 to 2.7 ΔE00 above the surrogate continuous
   floor everywhere (H4), so chart density, not modelling, limits accuracy in five of six
   directions.

## Implications for G4 (to be pre-registered separately)
- Target: F51→F52 at N = 25 and 50, both mean and P95, plus "do no harm" elsewhere (lose
  ≤ 0.05 mean ΔE00 vs B6 in any direction).
- Conversion-aware stacking: choose weights by the end-task error that can be computed from the
  N adaptation patches alone, e.g. leave-fold-out conversion error of adaptation patches used
  as aims, rather than forward Lab error.
- Two things G2 suggests should be in the comparison: (a) a keep-CMYK fallback when the
  predicted improvement is small (finding 8), and (b) the effect of K-lock (finding 4), since
  part of the gain may come from controlling K, not from the stacking weights.
- B2 and B6 are the baselines to beat. Report a negative result if G4 does not beat B6.

## Addendum (04/12/2026, owner review of G2)
- Finding 9 is reworded: the gap between the discrete oracle and the surrogate floor may come
  from candidate density, surrogate interpolation error and continuous-optimization error. It
  is **not** attributed to chart density alone, and the floor is not a physical limit.
- Negative transfer was observed clearly in one of six directions (F51→F52). No claim is made
  that it is common across printing conditions.
- Owner-noted K effect on tails (F51→F52, B6 P95): free 13.18 / 11.91 vs klock 11.76 / 11.43 at
  N = 25 / 50. G4 uses klock as the primary constraint.
