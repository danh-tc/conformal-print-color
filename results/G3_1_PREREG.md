# G3.1 — Pre-registration (committed before any G3.1 run)

Date: 03/12/2026. Approved by the project owner.

- Pairs (reverse direction): F52→F51, PC11→PC10.
- A ∈ {0, 1, 50}; N ∈ {100, 200}; base ∈ {lookup, poly, RBF, GPR, MLP}; q = 0.10; τ = 2; α = 0.10.
- Prototype: 30 splits (seeds 0–29), identical code and hyperparameters to G2 v2.
- Confirmatory, fixed now and not chosen from the 30-split results:
  - F52→F51, A = 50, all 5 base models, N = 100 and 200, 500 splits (seeds 10000–10499).
  - PC11→PC10, A = 1, all 5 base models, N = 100 and 200, 500 splits (seeds 10000–10499).
- Questions: (1) does cfBH performance depend on the transfer direction; (2) does the GPR
  ranking advantage at A = 1 replicate; (3) does cfBH keep its potential-measurement-reduction
  advantage over the r_CP(x) < τ baselines.
- Reverse pairs test stability across direction; they are not external validation on new data.
