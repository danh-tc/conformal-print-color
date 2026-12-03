# Data

The ICC registry characterization tables are **not redistributed** in this repository
(redistribution licence not verified). Download them into `data/raw/`:

| Domain | File | Source |
|---|---|---|
| F51 | `FOGRA51.txt` | https://registry.color.org/cmyk-registry/chardata/FOGRA51.txt |
| F52 | `FOGRA52.txt` | https://registry.color.org/cmyk-registry/chardata/FOGRA52.txt |
| PC10 | `APTEC_PC10_CardBoard_2023_v1.txt` | https://registry.color.org/cmyk-registry/chardata/APTEC_PC10_CardBoard_2023_v1.txt |
| PC11 | `APTEC_PC11_CCNB_2023_v1.txt` | https://registry.color.org/cmyk-registry/chardata/APTEC_PC11_CCNB_2023_v1.txt |

SHA-256 of the files used for G2 (asserted by `cpc/data.py`):

```
ad472a1c0bdafd558597ff93eeda5175805086565af814cb6346e910e2f25aa5  FOGRA51.txt
be4f0732328ed62ade63ec7f317d3b9e9dad6bbe2430fefddaf0f901d5ba13d6  FOGRA52.txt
7471baa432683520d15d471a81d05876f1d0dc7fd9aad98025e43f41a0249956  APTEC_PC10_CardBoard_2023_v1.txt
45b3f8ba9d24588a2f91ffbc24b4f821969dd0de2db5a4f87ad9f55e9ce8617d  APTEC_PC11_CCNB_2023_v1.txt
```

**Provenance caveat.** registry.color.org was blocked from the G2 run environment.
PC10/PC11 are the registry files supplied by the project owner. FOGRA51/52 came from a
public GitHub mirror (`storytold/vectorcraft`, `crates/color/data/`). Their content was
checked against the G1 audit (1617 rows, 1588 unique CMYK, 29 duplicate groups with
identical Lab, L* range 11.43–95 and 26.36–93.50) and rows 1–45 of FOGRA51 against the
registry. Byte-level identity with the registry files (line endings, header) is **not**
verified; a different SHA-256 for a registry download does not by itself mean different data.
Re-run `python -I -m pytest tests/test_data.py` after downloading, and update the checksums
if the parsed content is unchanged.

Validation performed at load (`cpc/data.py`): NUMBER_OF_SETS = 1617, M1, CMYK and L* in
[0, 100], exactly 1588 unique CMYK tuples and 29 duplicate groups, identical Lab within each
duplicate group, identical CMYK sets across domains. Domains are joined on the canonical CMYK
tuple, never on SAMPLE_ID.
