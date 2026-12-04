# G0 desk audit: MSDIRPP early warning of register errors

Date: 2026-12-04. Scope: what can be verified without the raw data.

## 1. Dataset facts (verified)

Sources: repository item page (publicdata.fdm.uni-wuppertal.de, item 38bed131…) and
the documentation paper (Enk & Urban 2022, *Advances in Printing and Media Technology* 48,
jpmtr.org/Advances_48_2022_21.pdf).

| Item | Verified value |
|---|---|
| DOI / licence | 10.57899/4yjq-h434, CC BY 4.0, issued 2022-05-31, author T. Enk |
| Files | README.txt + `Signal_Files.7z.001…004` (4.38 GB each, ~17.5 GB) + others (15 files in total, 10 not shown on page 1) |
| Layout | `metadata.csv` (one row per roll) + one CSV per roll (`10001.csv`), missing = `nan` / `-1` |
| Rolls / length | 7,608 rolls, 43,181 km; 37,718 km steady state (~87%) |
| Materials | GC1 3,879 · GZ1 3,151 · C02 135 · GC2 44 · C03 29 · C01 12 · unknown 358 |
| Raw sampling | 100 Hz, gaps forward-filled, then resampled to 0.1 m (10 m⁻¹) |
| Register channels | `Reg_PU2..PU12_{CD,MD}`, `Reg_EU1/EU2_{CD,MD}`, mm; first printed colour is the reference |
| Register sampling | **once per print length (one cylinder turn)** from triangle marks, then put on the 0.1 m grid |
| Metadata fields | Roll_ID, SignalFile, TimeStamp, Date, Start_Time, End_Time, Roll_Nr, Roll_CD_Position, Batch_Nr, Material, Web_Width, Grammage, Factory, Supplier, Converting, Order_Nr, WebGuiding_Ref_Edge, Unwinding_Shaft, Cylinder_Circumference, Roll_UW_Core_Diameter, Caliper, Steady_State_Data_[m], Real_Run_Length_[m] |

Sensor positions (m from unwinder, Table 4): tension UW 2, IPU 19, PU7 78, PU12 137, EU 154,
CC 178; web edge UW 2, WGS 18, PU2 20, PU7 88, PU10 112, PU11 135; register PU2 23, PU3 35,
PU4 46, PU5 59, PU6 70, PU7 81, PU8 93, PU9 105, PU10 117, PU11 129, PU12 141, EU1/EU2 157.

## 2. Alignment: what it means for causality

The documentation states each sensor series was shifted by `τ_i = l_i / v`
(`t̂_i = t_i − τ_i`) and that web stretch is ignored. So row *s* of a roll file holds,
for every sensor, the reading taken when material point *s* passed **that** sensor.
Those readings were taken at different wall-clock times.

**Causal availability rule (proposed, to be frozen in G1).** At the decision instant
when material point *s* reaches the target unit *k* (position `l_k`), sensor *i* has
already measured all material up to

    s + (l_k − l_i)    if l_i < l_k (upstream: information on material not yet at k)
    s − (l_i − l_k)    if l_i > l_k (downstream: only material already past k)

Upstream sensors therefore give a genuine, physically grounded look-ahead. Downstream
sensors (EU register, EU/CC tension) at row *s* are future information and must be
lagged. Mixing rows naively is the leak Stephen identified. Approximations to state in
the paper: constant-speed alignment, no web stretch, and alignment error during
acceleration (so the primary analysis is restricted to causally defined steady state).

## 3. Leakage inventory

| # | Field / step | Why it leaks | Fix |
|---|---|---|---|
| L1 | Downstream sensors at the same row | Measured after the decision instant | Availability mask from §2 |
| L2 | `state_machine` | Centred 200 m window, needs 100 m of future | Recompute with trailing window; use only as an *evaluation* filter, never a feature |
| L3 | `state_roll_inner_part` (inside `state_machine`) | Drops last 200 m, needs the roll end | Trailing version only; report the last-200 m segment separately |
| L4 | `state_register` | Std-threshold window, centring unknown | Verify window; recompute trailing |
| L5 | `End_Time`, `Real_Run_Length`, `Steady_State_Data` | Known only after the roll | Exclude from features |
| L6 | Register upsampling (one value per cylinder turn → 0.1 m) | If interpolated, row *s* carries the next mark's value | G0-data: check for step-hold vs ramps; use one value per print repeat as the label grid |
| L7 | Forward-filled gaps | Causal, but stale plateaus look like stable register | Flag fill runs; exclude long runs from labels |
| L8 | `state_waste` | Operator label, may be set after inspection | Outcome only, not a feature |
| L9 | Normalisation / thresholds / quantiles | Fitted on all data | Fit on train partition only |
| L10 | Rows from one roll in train and test | Strong autocorrelation | Whole-roll (and whole-order / whole-batch) partitions |

## 4. Prior-art check

| Work | Verified? | Overlap with this paper |
|---|---|---|
| Enk & Urban 2022 (dataset paper) | Read | Describes data and labels only; no forecasting benchmark |
| Enk et al. 2020, JPMTR 9(2) (13 paper grades, 3 register strategies) | Abstract-level | Material/roll position → web movement and register. Material features alone are not novel |
| Nanomaterials 2023, 13(6) 1008 (LSTM, R² 0.77) | Read | **Lab-scale two-unit R2R gravure** (SKKU), 90 mm/s, MD only, lead time and split not stated. Differentiation is clear: industrial press, explicit horizon, grouped splits |
| Measurement 2026 (S0263224126002484), register mitigation 32.4% | **Not readable here** (site blocks bots) | Predictive compensation of roll eccentricity from tension. Need full text to check the data source and horizon |
| Feedforward register control 2016, decoupled control 2020, ILC 2025 | Titles / abstracts | Upstream-unit information used **for control**. RQ2 must be framed as data-driven early warning evaluated on industrial data, not "using upstream units" |
| Enk PhD 2024 (Wuppertal, elekpub 7781924) | **Not readable here** (browser check) | Highest-risk prior art: >7,000 rolls, propagation and spatial-frequency root-cause analysis. **Must be read before G1 freezes the novelty claim** |
| Other users of MSDIRPP | Search found none | No public forecasting benchmark on MSDIRPP found (web search, 2026-12-04). Absence of evidence, not proof |

## 5. Feasibility

- Host reachability: `doi.org` and `publicdata.fdm.uni-wuppertal.de` return **proxy 403**
  from this cloud environment. The raw data cannot be downloaded here as configured.
- Disk: ~60 GB free here. 17.5 GB compressed fits; the extracted size is unknown
  (432 M rows × ~60 columns as CSV may be 100+ GB). Plan: extract per file, convert each
  roll to Parquet, delete the CSV.
- CPU: LightGBM on a stride of 0.5–2 m (or one row per print repeat) is fine on 8–16 cores.

## 6. G0 verdict

**Desk part: PASS with conditions.** Licence, size, fields and the alignment rule are
verified, and the leak is fixable with an explicit availability mask.

**Data part: BLOCKED.** Cannot run until either
(a) the environment's network policy allows `publicdata.fdm.uni-wuppertal.de`, or
(b) Stephen downloads the four parts locally and uploads `metadata.csv`, the
documentation/README and ~200 roll CSVs (stratified by material).

**Literature part: BLOCKED** on the full text of Enk 2024 and the Measurement 2026 paper.

## 7. G0-data checklist (to run once data is available)

1. SHA-256 of all parts; file count = 7,608 + metadata.
2. Columns per roll file match the documentation; units; `nan` rates per channel.
3. Register series: step-hold per print repeat or interpolated (L6). Repeat length vs `Cylinder_Circumference`.
4. Which PUs are active per order (`state_register`); fraction of rolls with ≥ 1 active PU per direction.
5. Distribution of |Reg CD| and |Reg MD| per PU in steady state. Is 0.10 mm a meaningful threshold, or is the prevalence ~0% or ~50%?
6. **Onset events**: count of new exceedances (|e| > δ after ≥ R m below δ), per PU, per km, per material, per order.
7. Persistence ceiling: share of onsets preceded by |e| > 0.7δ in the previous 5 m (how much B0/B1 already gets for free).
8. Order/batch/date coverage for grouped and chronological splits.
9. `state_waste` rate and its overlap with register onsets.
