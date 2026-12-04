# G0 data audit: first pass (desk check, 04/12/2026)

Scope: public availability and provenance only. No file has been downloaded or parsed yet
(registry.color.org was blocked from the run environment earlier in this project; the owner
supplied registry files manually then). Status of each item: **[confirmed]** from the source
page, **[unclear]** = page does not say.

| Dataset | Channels | Provenance | Access | Counts as independent measured condition? |
|---|---|---|---|---|
| APTEC_CMYKOGVCoated (ICC registry, ref. APTEC_CTV_8) | 7 | Offset, premium coated [confirmed]; measured by APTEC [likely; verify in file header] | ICC registry [confirmed listed] | **Yes (1)** |
| FOGRA55 | 7 | Process-agnostic **exchange space / reference printing condition**; OGV solid aims set from experiments with several OGV inks [confirmed] | Fogra download: MediaWedge subset (104 aim values) + ICC profile FOGRA55_TAC300_CL; free use with attribution [confirmed] | **No** (exchange space, and only 104 patches public) |
| Idealliance / Printing United ECG 7-colour dataset | 7 | Described as a "standard 7 color space" [confirmed]; measured vs synthetic [unclear] | Profile link via a course page; free 7-colour test chart [confirmed]; data licence [unclear] | **Probably no** (reference space) |
| ChromaSpot | – (targets) | Built from measurements of printable samples, spectral, M1, D50/2° [confirmed] | "Without any fees" [confirmed]; Lab export format [unclear] | Target library only |
| CMYKOGV in Zafar & Green 2026 | 7 | APTEC CMYKOGV (3,534 patches, 3,302 unique) = same as registry entry [confirmed]; CMYKOGB 2,000 spectral from a commercial printer [confirmed] | CMYKOGB not stated public | – |
| FOGRA51/52 | 4 | Measured reference [confirmed, used in G1–G4 of the previous study] | Free | CMYK only |

## Preliminary verdict
**Gate 0 as written (≥ 2 independent measured CMYKOGV characterizations) is likely to FAIL
on public data.** Only APTEC CMYKOGV is clearly a measured 7-colour characterization;
FOGRA55 and the Idealliance ECG set are reference/exchange spaces.

## Ways to unblock (owner decision)
1. Ask for data: APTEC (other CMYKOGV substrates), Idealliance/Printing United (ECG dataset
   provenance and licence), the Zafar & Green group (CMYKOGB, newsprint), Fogra (full FOGRA55
   data and the measured data behind it).
2. Re-scope to **one measured CMYKOGV condition**: sparse characterization and Replace /
   Verify / Retain within APTEC CMYKOGV only (no cross-condition claim), with FOGRA55 / ECG as
   reference spaces. Weaker for Q2.
3. Re-scope to **CMYK cross-condition spot replacement** (FOGRA51/52, PC10/11, CRPC5/6,
   ChromaSpot targets): data and code exist, but this returns close to the previous study.

## Next G0 steps
- Obtain the APTEC CMYKOGV file (registry download, or from the owner) and parse header and
  patch layout.
- Confirm ChromaSpot Lab export and licence.
- Literature audit: spot-colour-to-ECG conversion (Esko Equinox, GMG OpenColor; academic work
  on ECG spot replacement and ECG gamut).
