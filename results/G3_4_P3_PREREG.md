# G3.4 P3 — Third data family: ISO 15339-2 CRPC5 / CRPC6 (committed before any CRPC run)

Date: 04/12/2026. Dataset chosen by the project owner (decision card: "CRPC5 + CRPC6").

## Data audit (done before pre-registration; no model fitted)

| File | SHA-256 | Rows | Unique CMYK | Dup groups | L* range | Condition |
|---|---|---:|---:|---:|---|---|
| ISO15339-CRPC5.txt (Typical Pub Coated) | 9eaba6bc…1df12 | 1617 | 1588 | 29 | 8.13–92.00 | M1, D50, white backing |
| ISO15339-CRPC6.txt (Typical Premium Coated) | dc0634ee…af0c3 | 1617 | 1588 | 29 | 7.91–95.00 | M1, D50, white backing |

Same CMYK set as FOGRA51/52 and APTEC PC10/11 (ISO 12642-2 layout). Duplicated CMYK carry
identical Lab. Label-free descriptive check of the transfer itself (no split, no model):
lookup ΔE00 < 2 for 72.5% of non-white patches at A = 0, and 74.2% / 77.8% after paper-white
correction. Caveat recorded now: CRPC are *characterized reference printing conditions*
derived for ISO/PAS 15339 from a common data-reduction process, not raw press measurements;
they are a separate family from Fogra and APTEC but may be smoother and more mutually
similar than real press conditions.

## Protocol

- Directions: CR5→CR6 and CR6→CR5. A ∈ {0, 1, 50}; N ∈ {100, 200}; q = 0.10; τ = 2; α = 0.10.
- 500 splits, seeds 50000–50499 (no prototype is needed: identical code path to G3.4 P1).
- Fixed predicted Lab (lookup pipeline). Rankers, all without target labels except the A = 50
  adaptation set:
  - `res_gpr`, `res_rbf`: GPR on source OOF residuals of the GPR / RBF base models (A ≤ 1);
    GPR / RBF on the 50 adaptation residuals (A = 50).
  - `cmyk_ridge`, `col_ridge`: degree-2 ridge on CMYK / colour features. A ≤ 1: trained on
    cross-domain transfer residuals of **all four Fogra and APTEC directions** at the same A
    (no CRPC label). A = 50: trained on the 50 adaptation residuals.
- Rules: `cfbh`, `mucal`, `mutopk`, `naive`, `cpnorm`, `plugin` with the G3.4 grids; global
  and normalized CP coverage at α = 0.10.
- Primary cell, fixed now: **A = 1** (paper white only, as on APTEC). A = 0 and A = 50 are secondary.
- Primary ranker for the cross-material claim, fixed now: `cmyk_ridge` (best in G3.3).

## Confirmation criteria ("the third dataset confirms the results")

All of the following, at the primary cell, both directions, both N:
1. cfBH FDR ≤ q + 2 SE in every cell (all A, all rankers), and coverage within 3 SE of nominal.
2. cfBH with `cmyk_ridge`: mean R/1588 ≥ 20%.
3. `cmyk_ridge` − `res_gpr` in R/1588 (paired, cfBH, q = 0.10) has a 95% CI above 0
   (cross-material ranking replicates).
4. The P1 decision rule of G3.4 is evaluated on CRPC and reported as is.
If 1–3 hold the dataset is reported as confirming; otherwise as partial or not confirming,
without changing rankers, grids or criteria.
