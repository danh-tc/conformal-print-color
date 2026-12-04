# G1: Literature review and novelty positioning

Date: 04/12/2026. Working title: *Sample-Efficient CMYK-to-CMYK Colour Conversion Across
Printing Conditions Using Machine Learning*. Target: Color Research & Application (CR&A).

Status of each reference: **[read]** = abstract or full record checked in this G1 pass;
**[verify]** = cited from memory or a secondary listing, DOI and claim must be checked before
the manuscript.

## 1. Prior art that already covers parts of the idea

### 1.1 Updating a characterization from a reference condition + few target measurements
This is the closest prior art and it rules out "sparse residual / corrective learning" as the
main contribution.

| Reference | What it does | Consequence for us |
|---|---|---|
| Shaw, Sharma, Bala, Dalal (2003), *Color printer characterization adjustment for different substrates*, **CR&A 28(6):454–467**, doi:10.1002/col.10198 **[read]** | New-substrate characterization from a full reference characterization + few new measurements. Model-based (Beer, Kubelka–Munk, Neugebauer) vs empirical PCA; PCA is clearly better with **26 measurements**. | Same journal, same problem setting. Must be cited and used as a baseline family (linear/PCA-type corrective model). Related Xerox patent US6654143B1 (2003) **[read]**. |
| Littlewood & Subbarayan (2006), *Updating a CMYK printer model using a sparse data set*, JIST 50(6):556–566, doi:10.2352/J.ImagingSci.Technol.(2006)50:6(556) **[read]** | Corrective model (linear, quadratic, ANN) on sparse new data vs re-tuning the model; changes of paper stock or cyan toner; corrective approach removes 76–100% of systematic error. | Residual/corrective learning is not novel. |
| Soler, Arnabat, Morovič et al. (2007), *Inter-substrate warping to predict color from reduced sample sets*, Proc. SPIE **[read abstract; verify DOI]** | Warps colour space between substrates; warp fitted on 27–512 target samples and extended by **bi-harmonic spline** interpolation; 125 samples → mean 0.67 ΔE76. | A bi-harmonic spline residual is essentially our "Transfer RBF" (thin-plate). Our transfer baseline **is** this method, applied in CMYK→Lab residual form. |
| Balasubramanian & Maltz, US5739927 (filed 1995), *Refining an existing printer calibration using a small number of measurements* **[read]** | 40–200 patches, errors interpolated by Shepard weighting into a refinement table. | Industrial precedent for sparse refinement. |
| Gudzenchuk et al. (2022), *Printer spectral color characterization adjustment for change in substrates*, Electronic Imaging 34(15), COLOR-277 **[read abstract]** | Spectral adjustment for substrate change; ML gives good prediction. | Spectral extension exists; we stay colorimetric (registry data are Lab only). |
| Chen, Urban et al. (2023), *Multi-printer learning framework for efficient optical printer characterization*, Optics Express **[read abstract; verify DOI]**; Chen PhD thesis TU Darmstadt 2023 **[read]** | Deep model reuses data from other printers (transfer); ~10% of samples for same accuracy (3D printing). | Multi-source transfer for printer models exists; we differ in task (CMYK→CMYK conversion), domain (2D offset reference conditions) and the negative-transfer question. |
| Substrate correction / media-relative colorimetry: ICC substrate-correction page; ISO 13655:2017 Annex A (SCCA) **[verify standard clause]** | Tristimulus scaling by paper white. | Zero-learning baseline (our `pw`), 1 measurement. |

### 1.2 CMYK-to-CMYK conversion (DeviceLink, black preservation)
| Reference | Content |
|---|---|
| Cholewo (2000), *Conversion between CMYK spaces preserving black separation*, CIC 8 **[read abstract]** | CMYK→CMYK via constrained-optimization printer inversion: error function encodes gamut mapping and black behaviour; constraints for gamut and **maximum TAC**; packaged as DeviceLink. |
| Zeng (2001), *CMYK transformation with black preservation in color management system*, Proc. SPIE **[read abstract]** | K′ derived from input K via lightness/density mapping, then gamut mapping and inversion. |
| Zeng (2003), *A fast linking approach for CMYK to CMYK conversion preserving black separation in ICC CMS*, Proc. SPIE **[read abstract]** | K-indexed 3-D LUTs so K is preserved inside the standard profile–PCS–profile model. |
| Zhou (2012), dynamic DeviceLink (Alwan Dynamic K) vs Max GCR vs ICC PCS conversion **[read abstract]** | Industrial practice comparison (accuracy, ink amount). |

Consequence: constrained CMYK→CMYK inversion with TAC and K control is established. We must
not claim a new DeviceLink construction. Our evaluation is discrete (registry patches only) and
says so.

### 1.3 Forward CMYK→Lab models (RBF, ensembles, ML)
RBF is the standard strong forward model on FOGRA-type data: Velasteguí et al. (2021, LIM;
FOGRA53, RBF best for AToB) **[read abstract]**; Artusi & Wilkie (2003, JEI) **[read
abstract]**; Zhan et al. (2025, CR&A) *stacking ensemble (tetrahedral, RBF, KAN) for
CMYK→Lab* **[read abstract]**; Zhou et al. (2026, CR&A) *perceptually gated RBF + residual
network*, FOGRA39 **[read abstract]**. All use the full chart for one condition. None addresses
few target samples across conditions or the conversion task. Zhan et al. (2025) shows that
stacking is already a known tool in CR&A, so stacking is a baseline, not a contribution.

### 1.4 Negative transfer and deciding when to transfer
- Zhang, Deng, Zhang, Wu, *A survey on negative transfer*, IEEE/CAA J. Autom. Sinica (2023),
  arXiv:2009.00909 **[read listing; verify volume]**.
- Wang, Dai, Póczos, Carbonell (2019), *Characterizing and avoiding negative transfer*, CVPR,
  arXiv:1811.09751 **[verify]**.
- Obst et al. (2021), *Transfer learning for linear regression: a statistical test of gain*,
  arXiv:2102.09504 **[read]**: per-input test of whether fine-tuning helps.
- Cherkaoui, Halconruy, Petetin (2025), *When to transfer: adaptive source selection for
  positive transfer in linear models*, arXiv:2510.16986 **[read]**: accept/reject rule from an
  estimated transfer gain on target data.
- Stacking / model selection by CV: Wolpert (1992), Breiman (1996) **[verify]**.

None of these is applied to printing conditions, colour conversion or gamut-limited targets.

### 1.5 Gamut mapping (needed to interpret out-of-gamut errors)
Morovič (2008), *Color Gamut Mapping*, Wiley; CIE 156:2004 guidelines **[verify]**. Needed
because ΔE00 to the source aim is not the right target for out-of-gamut colours.

## 2. Gap, stated so it survives the above

What is **not** new: sparse corrective/residual models (Shaw 2003, Littlewood 2006, Soler
2007), RBF forward models, stacking, constrained CMYK→CMYK inversion with TAC/K (Cholewo 2000).

Candidate gap (to be confirmed by G2/G3 data, not assumed):

> When a target printing condition is characterized with only N patches, reusing the source
> characterization helps for compatible conditions but can hurt for others. In our prototype
> the harm is concentrated in colours outside the target gamut, where the transfer residual
> must extrapolate. No prior work (a) measures *when* source reuse hurts end-to-end CMYK
> conversion accuracy across standardized printing conditions, (b) separates in-gamut from
> out-of-gamut effects, or (c) gives a label-free rule, using only the N adaptation patches and
> the source characterization, that decides per condition *and per colour region* whether to
> transfer, and that beats CV-stacking.

The contribution is therefore an **analysis + decision rule**, evaluated against strong simple
baselines, on public reference data (FOGRA51/52, APTEC PC10/11, ISO 15339 CRPC5/6).

## 3. Risks to novelty (honest)
1. Stacking already beats both single models in the prototype (F51→F52: −0.2 to −0.5 ΔE00 vs
   best single model, N = 25–200). If a gamut-aware rule does not beat stacking by a
   pre-specified margin, the paper becomes a benchmark/analysis paper. That is still
   publishable in CR&A only if the analysis is strong (gamut, hue, lightness, K, TAC).
2. With only three families (six directions) the "when to transfer" claim rests on one
   negative case (F51→F52). Cross-family directions (all 30 ordered pairs share the same 1588
   CMYK) should be added in G3 to get more mixed cases. They are artificial pairings (e.g.
   newsprint-back board → premium coated) and must be reported as stress tests.
3. Everything is on discrete registry patches; no printing, no DeviceLink is built.

## 4. Searches still to run before the manuscript
- Fogra/Ugra technical reports on characterization-data adaptation (e.g. PSD, "Fogra
  characterization data for substrate correction").
- IS&T CIC / Printing for Fabrication 2015–2026: "printing condition adaptation", "profile
  update few patches", "DeviceLink machine learning".
- CR&A 2020–2026 full-text search for "CMYK to CMYK" and "transfer learning".
- Check that no paper uses FOGRA51/52 + PC10/11 + CRPC5/6 jointly for transfer.

## Sources
- Shaw et al. 2003: https://consensus.app/papers/details/w:a5143960-acbd-4f23-a892-c790edfbf4f1/
- Littlewood & Subbarayan 2006: https://library.imaging.org/jist/articles/50/6/art00009
- Soler et al. 2007: https://consensus.app/papers/details/w:7e404a88-395f-4ec3-8db5-f27367051324/
- US6654143B1: https://patents.google.com/patent/US6654143
- US5739927A: https://patents.google.com/patent/US5739927
- Gudzenchuk et al. 2022: https://library.imaging.org/ei/articles/34/15/COLOR-277
- Chen et al. 2023 (MPDL): https://consensus.app/papers/details/w:59bcda55-93bc-4d61-b517-12cae362b17a/ ; thesis https://tuprints.ulb.tu-darmstadt.de/26378
- Cholewo 2000: https://consensus.app/papers/details/w:21155fca-f05d-4edb-9e4d-cf92d9ae0027/
- Zeng 2001: https://consensus.app/papers/details/w:bf02ac8a-6a84-4f13-84af-277fca185b59/
- Zeng 2003: https://consensus.app/papers/details/w:47108524-5a0e-47cd-8a75-0214ad240e8a/
- Zhou 2012: https://consensus.app/papers/details/w:a2397e0f-d52b-4e91-a273-7d899d1e197b/
- Velasteguí et al. 2021: https://consensus.app/papers/details/w:820e4e47-2202-448f-9184-00e404c5d20f/
- Zhan et al. 2025: https://consensus.app/papers/details/w:fb75f406-0e92-43b0-b474-410d0c4b6264/
- Zhou et al. 2026: https://consensus.app/papers/details/w:318a619c-514f-4e37-9ff5-cae452c7eeed/
- Artusi 2003: https://consensus.app/papers/details/w:4d8ed977-71e8-4e67-b677-9c9550442938/
- ICC substrate correction: https://www.color.org/substratecorrection/
- Negative transfer survey: https://arxiv.org/abs/2009.00909
- Obst et al.: https://arxiv.org/pdf/2102.09504
- Cherkaoui et al.: https://arxiv.org/abs/2510.16986
