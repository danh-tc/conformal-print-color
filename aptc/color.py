"""Colour maths: CIEDE2000 (Sharma, Wu & Dalal 2005), CIELAB <-> XYZ (D50),
and ICC-style media-relative (paper white) correction."""
import numpy as np

# ICC PCS illuminant D50 (ICC.1, used for media-relative colorimetry).
D50 = np.array([0.9642, 1.0, 0.8249])


def delta_e00(lab1, lab2, kL=1.0, kC=1.0, kH=1.0):
    """Vectorised CIEDE2000. lab1, lab2: (..., 3). Follows Sharma et al. (2005) eqs. 1-17."""
    lab1 = np.asarray(lab1, float)
    lab2 = np.asarray(lab2, float)
    L1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    L2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]
    C1 = np.hypot(a1, b1)
    C2 = np.hypot(a2, b2)
    Cbar = 0.5 * (C1 + C2)
    G = 0.5 * (1 - np.sqrt(Cbar**7 / (Cbar**7 + 25.0**7)))
    a1p = (1 + G) * a1
    a2p = (1 + G) * a2
    C1p = np.hypot(a1p, b1)
    C2p = np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0
    h1p = np.where((a1p == 0) & (b1 == 0), 0.0, h1p)
    h2p = np.where((a2p == 0) & (b2 == 0), 0.0, h2p)

    dLp = L2 - L1
    dCp = C2p - C1p
    dh = h2p - h1p
    prod0 = (C1p * C2p) == 0
    dhp = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dhp = np.where(prod0, 0.0, dhp)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dhp / 2))

    Lbp = 0.5 * (L1 + L2)
    Cbp = 0.5 * (C1p + C2p)
    hsum = h1p + h2p
    habs = np.abs(h1p - h2p)
    hbp = np.where(habs <= 180, hsum / 2,
                   np.where(hsum < 360, (hsum + 360) / 2, (hsum - 360) / 2))
    hbp = np.where(prod0, hsum, hbp)

    T = (1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp))
         + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63)))
    dtheta = 30 * np.exp(-(((hbp - 275) / 25) ** 2))
    RC = 2 * np.sqrt(Cbp**7 / (Cbp**7 + 25.0**7))
    SL = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2)
    SC = 1 + 0.045 * Cbp
    SH = 1 + 0.015 * Cbp * T
    RT = -np.sin(np.radians(2 * dtheta)) * RC
    tL = dLp / (kL * SL)
    tC = dCp / (kC * SC)
    tH = dHp / (kH * SH)
    return np.sqrt(tL**2 + tC**2 + tH**2 + RT * tC * tH)


_EPS = 216 / 24389
_KAPPA = 24389 / 27


def lab_to_xyz(lab, white=D50):
    lab = np.asarray(lab, float)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    fy = (L + 16) / 116
    fx = fy + a / 500
    fz = fy - b / 200

    def finv(f):
        f3 = f**3
        return np.where(f3 > _EPS, f3, (116 * f - 16) / _KAPPA)

    return np.stack([finv(fx), finv(fy), finv(fz)], -1) * white


def xyz_to_lab(xyz, white=D50):
    r = np.asarray(xyz, float) / white

    def f(t):
        return np.where(t > _EPS, np.cbrt(t), (_KAPPA * t + 16) / 116)

    fx, fy, fz = f(r[..., 0]), f(r[..., 1]), f(r[..., 2])
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def paper_white_correct(lab_pred_src, white_src, white_tgt):
    """Media-relative correction in XYZ (ICC.1 media-relative colorimetry):
    XYZ_tgt = XYZ_src * (XYZ_white_tgt / XYZ_white_src), channel-wise.
    `white_src` / `white_tgt` are the Lab of the paper white (CMYK 0,0,0,0)."""
    ws = lab_to_xyz(white_src)
    wt = lab_to_xyz(white_tgt)
    return xyz_to_lab(lab_to_xyz(lab_pred_src) * (wt / ws))
