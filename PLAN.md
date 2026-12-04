# Plan: printing-condition-aware spot colour replacement in ECG printing

Date: 04/12/2026. Plan proposed by the project owner; amendments from the review of the same
day are marked **[R]**. Only G0–G3 are in scope until G3 confirms a gap. No proposed method is
written before that.

## Problem statement
| Item | Content |
|---|---|
| Input | Lab of a target spot colour, full source characterization, N measured patches of the target condition, colour tolerance |
| Output | CMYKOGV recipe for the target condition and a decision Replace / Verify / Retain |
| Data (candidates) | APTEC CMYKOGV, FOGRA55, Idealliance ECG, ChromaSpot (targets), FOGRA51/52 (CMYK reference) |
| Gap (hypothesis) | Reliability of spot-colour replacement when the printing condition changes and target characterization is sparse |
| Method | Not fixed; chosen after benchmark and failure analysis |
| Expected benefit | Fewer measurements and fewer wrong replacement decisions |
The gap and novelty are hypotheses to test, not confirmed contributions. The printing
condition (substrate, ink set, press, process) is the central variable; if several change at
once only their combined effect can be assessed.

## Gates
- **G0 Data audit.** Metadata per dataset: process, substrate, ink set and channel order,
  M0/M1/M2, illuminant/observer, TAC, unique patches, provenance (measured vs synthetic aim
  data), ICC profile, independence. **Pass: ≥ 2 independent measured CMYKOGV
  characterizations** (≥ 3 ideal for Q2). FOGRA55 is an exchange space and does not count as
  an independent press condition.
- **G1 Problem verification.** Spot-colour reproduction coverage (ΔE00 ≤ 1, 2, 3; mean,
  median, P95; by L, C, h; TAC effect; share passing on A but failing on B).
  **Pass:** a material difference in replaceability between conditions after accounting for
  chart density and ink constraints.
- **G2 Baseline benchmark.** Budgets N ∈ {50, 100, 250, 500, 1000}; 30-split prototype, then
  100–500 splits; primary tolerance ΔE00 ≤ 2 (sensitivity 1, 3). Baselines B0 nearest
  measured patch, B1 source without adaptation, B2 polynomial, B3 RBF, B4 GPR, B5 transfer
  residual RBF, B6 stacking (B5/B6 only if ink sets are compatible), B7 sparse ICC workflow if
  feasible, R1 full target profile (reference only), O1 discrete oracle. Adaptation /
  validation (both inside budget N) / held-out test candidates fixed across methods and N.
- **G3 Failure analysis.** False replacement, missed replacement, negative transfer, high
  chroma, gamut boundary, ink constraint, sparse data. Primary metric **False Replacement
  Rate** reported together with **Replacement Coverage**. Decision table: high FRR →
  uncertainty-aware decision; negative transfer → condition-aware adaptation; sparse regions →
  active learning; boundary → gamut-aware learning; **baseline near oracle → STOP**.
- **G4 Method** (only if G3 confirms) and **G5 final evaluation** with pre-locked thresholds
  (FRR −30% relative at matched coverage or risk; −30% measurements at equal decision quality;
  benefit on several conditions; paired 95% CI).

## [R] Amendments from the review
1. **G0 must be finished before anything else, and it may fail.** First-pass desk audit
   (`G0_AUDIT.md`) found only one measured CMYKOGV characterization in the ICC registry.
2. **Ground truth for "Replace" is the core methodological risk.** With ~3,300 patches in a
   7-ink space, the nearest chart patch to an arbitrary spot colour is usually far away, so a
   discrete chart oracle cannot say whether a continuous recipe would pass ΔE00 ≤ 2. Two
   acceptable designs, to be fixed in G1:
   - (a) *Chart-internal targets*: target colours = Lab of held-out chart patches (a passing
     recipe is known to exist). Gives true labels, but is biased toward in-gamut colours.
   - (b) *Library targets* (ChromaSpot) scored with a full-chart surrogate model, labelled as
     surrogate. Gives realistic targets but model-on-model evaluation.
   Main claims should rest on (a); (b) is descriptive only.
3. **Replace / Verify / Retain is selective classification.** It is close to the conformal
   project (cfBH) and to commercial tolerance tools; the novelty must come from the
   cross-condition, sparse-data setting, not from the decision rule.
4. **Commercial prior art to cite and, where possible, use as a baseline:** spot-to-ECG
   conversion in Esko Equinox, GMG OpenColor and similar tools (to verify in the literature
   audit).
5. Transfer baselines (B5, B6) need the same chart layout and ink order in source and target;
   check in G0.
