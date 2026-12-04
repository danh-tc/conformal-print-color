# Plan: Transport-Aware Early Warning of Register Errors (MSDIRPP)

Stephen's plan (2026-12-04), with review amendments marked **[R]**.
Rule carried over from the colour papers: pre-register each gate, prototype on a
subset, freeze, then run final on held-out data; report negative results honestly.

## Research questions

- RQ1: How far ahead (metres of web) can a newly arising out-of-tolerance register event be warned?
- RQ2: Does information from upstream sensors (available earlier by transport) extend the warning distance?
- RQ3: Does performance hold for unseen orders, batches and the other main material (GC1 ↔ GZ1)?

**[R1] Framing.** The claim is about *early warning evaluated under a causal
availability protocol on an industrial press*, not about "using upstream units" or
"AI for register" (both have prior art in control and in lab R2R).

## Task

- Label: `y = 1[max_{u∈(s, s+H]} |e_k(u)| > δ]`; H = 25 m (5, 10, 50 m secondary); δ = 0.10 mm (0.05, 0.15).
- CD primary, MD secondary. Count only newly arising events.
- **[R2] Onset definition (freeze in G1):** an onset at u when |e_k(u)| > δ and |e_k| ≤ δ for the previous R m (R = 10 m proposed). Decision points inside an active event are excluded from scoring.
- **[R3] Label grid:** one sample per print repeat (one register mark), not per 0.1 m, unless G0-data shows the 0.1 m register signal is genuinely denser.
- **[R4] δ check:** if the onset rate at 0.10 mm is outside ~0.05–5 per km, use a per-PU, train-fitted quantile threshold as the primary and keep 0.10 mm as sensitivity.

## Causal protocol [R5]

Decision instant = when material point *s* reaches target unit *k*. Sensor *i* may
contribute rows up to `s + (l_k − l_i)` (upstream) or `s − (l_i − l_k)` (downstream).
No centred windows, no end-of-roll metadata, no `state_*` labels as features.
Steady-state filter recomputed with a trailing window. See G0_AUDIT §2–3.

## Baselines

B0 persistence · B1 threshold/trend alarm · B2 AR on register history · B3 logistic ·
B4 RF · B5 LightGBM (register history) · B6 LightGBM (all causal features, no
transport look-ahead) · B7 transport-aware logistic · Proposed: transport-aware LightGBM.

**[R6]** The key contrast for RQ2 is **B6 vs Proposed with identical model and
hyperparameter budget**: same features except the upstream look-ahead rows. Without
this, a gain cannot be attributed to transport awareness.

## Splits

Chronological 60/20/20 by roll start time (primary); unseen order; unseen batch;
GC1 → GZ1 and back. Whole rolls stay in one partition.
**[R7]** Uncertainty: block bootstrap by order (not by roll) for the primary test.

## Metrics

Primary: event recall at a fixed false alarms per km (FA/km fixed on validation).
Secondary: median lead distance, PR-AUC, Brier, CPU latency.
**[R8]** Fix two operating points in advance (e.g. 0.5 and 2 FA/km) so the operating point is not chosen on test.

## Gates

| Gate | Work | PASS |
|---|---|---|
| G0 | Desk + data audit | Data obtained; L1–L10 resolved; Enk 2024 read |
| G1 | Problem verification on ~300 rolls | ≥ 500 onsets in the train partition for the primary PU set and direction |
| G2 | Baseline benchmark (B0–B6) | **[R9] STOP rule:** if B5 recall at 2 FA/km ≥ 0.85, or B6 − B5 < 3 pp, the paper becomes a benchmark/analysis paper and no new method is built |
| G3 | Failure analysis | Onsets missed by B6 are associated with upstream signals in time |
| G4 | Proposed (30-roll-set prototype, then freeze) | Proposed − B6 ≥ +10 pp recall at equal FA/km, or +30% lead distance, CI excludes 0 |
| G5 | Final on held-out time block | Holds on chronological split and on at least one of unseen-order / cross-material |

## Limits to state in the paper

One press, one plant. Register controller actions and operator interventions are not
logged, so errors are closed-loop residuals. δ is a research threshold, not the
plant's acceptance criterion. No claim of waste reduction without an intervention study.
