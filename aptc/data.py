"""Loading and validating the ICC registry characterization tables (CGATS / ISO 28178)."""
import collections
import hashlib
from pathlib import Path

import numpy as np

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"  # same files and SHA-256 as conformal-print-color

FILES = {
    "F51": "FOGRA51.txt",
    "F52": "FOGRA52.txt",
    "PC10": "APTEC_PC10_CardBoard_2023_v1.txt",
    "PC11": "APTEC_PC11_CCNB_2023_v1.txt",
    "CR5": "ISO15339-CRPC5.txt",
    "CR6": "ISO15339-CRPC6.txt",
}

# SHA-256 of the files actually used. FOGRA51/52 were obtained from a public
# GitHub mirror (registry.color.org was unreachable from the run environment);
# their content was checked against the G1 audit (rows, duplicates, L* range) and
# rows 1-45 against registry.color.org. See data/README.md.
SHA256 = {
    "FOGRA51.txt": "ad472a1c0bdafd558597ff93eeda5175805086565af814cb6346e910e2f25aa5",
    "FOGRA52.txt": "be4f0732328ed62ade63ec7f317d3b9e9dad6bbe2430fefddaf0f901d5ba13d6",
    # PC10/PC11: original registry files supplied by the project owner (03/12/2026).
    "APTEC_PC10_CardBoard_2023_v1.txt": "7471baa432683520d15d471a81d05876f1d0dc7fd9aad98025e43f41a0249956",
    "APTEC_PC11_CCNB_2023_v1.txt": "45b3f8ba9d24588a2f91ffbc24b4f821969dd0de2db5a4f87ad9f55e9ce8617d",
    # ISO 15339-2 CRPC5/6 (standards.iso.org), supplied by the project owner (04/12/2026).
    "ISO15339-CRPC5.txt": "9eaba6bcc2551f1542aabbf9ae6e9d48dbe4e86960eb83c9fd6ee2259cc1df12",
    "ISO15339-CRPC6.txt": "dc0634ee55b097b9d0f0a6d53f53303c1a75e7f19ed1bc3b7e9b633c2f2af0c3",
}

N_ROWS = 1617
N_UNIQUE = 1588
N_DUP_GROUPS = 29
PAPER_WHITE = (0.0, 0.0, 0.0, 0.0)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_cgats(path):
    """Return header dict and an (n, 8) float array SAMPLE_ID, C, M, Y, K, L, a, b."""
    lines = [ln.strip() for ln in Path(path).read_text(encoding="latin-1").splitlines()]
    fmt_start = lines.index("BEGIN_DATA_FORMAT")
    fields = lines[fmt_start + 1].split()
    i, j = lines.index("BEGIN_DATA"), lines.index("END_DATA")
    header = {}
    for ln in lines[:i]:
        parts = ln.strip().split(None, 1)
        if len(parts) == 2 and not ln.startswith("#"):
            header.setdefault(parts[0], parts[1].strip().strip('"'))
    want = ["SAMPLE_ID", "CMYK_C", "CMYK_M", "CMYK_Y", "CMYK_K", "LAB_L", "LAB_A", "LAB_B"]
    idx = [fields.index(w) for w in want]
    rows = np.array([[float(r.split()[k]) for k in idx] for r in lines[i + 1:j] if r.strip()])
    return header, rows


def load_domain(name, raw_dir=RAW, check_sha=True):
    """Load one domain, validate it and deduplicate to the 1588 unique CMYK tuples.

    Returns dict(cmyk (1588,4) sorted lexicographically, lab (1588,3), header, sha256).
    """
    path = Path(raw_dir) / FILES[name]
    if not path.exists():
        raise FileNotFoundError(f"{path} missing; see data/README.md for the download URL")
    digest = sha256(path)
    if check_sha and FILES[name] in SHA256:
        assert digest == SHA256[FILES[name]], f"checksum mismatch for {path.name}: {digest}"
    header, rows = read_cgats(path)
    assert header.get("NUMBER_OF_SETS") == str(N_ROWS), header.get("NUMBER_OF_SETS")
    assert len(rows) == N_ROWS, len(rows)
    assert ("M1" in header.get("INSTRUMENTATION", "") or header.get("FILTER") == "M1"
            or header.get("MEASUREMENT_GEOMETRY", "").endswith("M1"))
    cmyk, lab = rows[:, 1:5], rows[:, 5:8]
    assert cmyk.min() >= 0 and cmyk.max() <= 100
    assert lab[:, 0].min() >= 0 and lab[:, 0].max() <= 100

    groups = collections.defaultdict(list)
    for r in range(N_ROWS):
        groups[tuple(cmyk[r])].append(r)
    dups = [g for g in groups.values() if len(g) > 1]
    assert len(groups) == N_UNIQUE, len(groups)
    assert len(dups) == N_DUP_GROUPS, len(dups)
    for g in dups:  # duplicated CMYK must carry identical Lab within a domain
        assert np.all(lab[g] == lab[g[0]]), f"{name}: duplicate CMYK with differing Lab"

    keys = sorted(groups)
    first = [groups[k][0] for k in keys]
    return {
        "name": name,
        "cmyk": np.array(keys, float),
        "lab": lab[first],
        "header": header,
        "sha256": digest,
        "dup_groups": len(dups),
    }


def load_pair(src, tgt, raw_dir=RAW, check_sha=True):
    """Join source and target on the canonical CMYK tuple (never on SAMPLE_ID)."""
    s = load_domain(src, raw_dir, check_sha)
    t = load_domain(tgt, raw_dir, check_sha)
    assert np.array_equal(s["cmyk"], t["cmyk"]), "CMYK sets differ between domains"
    white = np.where((t["cmyk"] == PAPER_WHITE).all(1))[0]
    assert len(white) == 1
    return {
        "src": src, "tgt": tgt,
        "cmyk": s["cmyk"],
        "lab_src": s["lab"],
        "lab_tgt": t["lab"],
        "white_idx": int(white[0]),
        "sha256": {src: s["sha256"], tgt: t["sha256"]},
    }
