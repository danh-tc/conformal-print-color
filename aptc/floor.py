"""Surrogate continuous oracle (risk 2): inverts an RBF fitted on all 1588 target
patches. It is a surrogate (model-based), not a measured result."""
import numpy as np

from .color import delta_e00
from .convert import rbf_fit


def _project(c, tac_max):
    c = np.clip(c, 0, 100)
    for _ in range(20):
        over = c.sum(1) - tac_max
        bad = over > 1e-9
        if not bad.any():
            break
        pos = (c > 0).sum(1).clip(min=1)
        c[bad] -= (over[bad] / pos[bad])[:, None] * (c[bad] > 0)
        c = np.clip(c, 0, 100)
    return c


def continuous_floor(cmyk, lab_tgt, aims, tac_max=300.0, iters=400, starts=3, k_fixed=None):
    """Batched projected finite-difference descent of ΔE00(f_T(c), aim).

    Starts from the `starts` best feasible chart patches (true Lab_T) per aim.
    If k_fixed (q,) is given, K is held fixed at that value (K-preserving variant).
    Returns (floor ΔE00 (q,), cmyk (q,4))."""
    f = rbf_fit(cmyk, lab_tgt, 1e-4)
    feas = cmyk.sum(1) <= tac_max
    de0 = delta_e00(lab_tgt[None, feas], aims[:, None])
    order = np.argsort(de0, 1)[:, :starts]
    cands = cmyk[feas]
    best_v = np.full(len(aims), np.inf)
    best_c = np.zeros((len(aims), 4))
    free = np.ones(4, bool) if k_fixed is None else np.array([1, 1, 1, 0], bool)
    for s in range(starts):
        c = cands[order[:, s]].copy()
        if k_fixed is not None:
            c[:, 3] = k_fixed
        c = _project(c, tac_max)
        lr = np.full(len(aims), 2.0)
        val = delta_e00(f(c / 100.0), aims)
        h = 0.05
        for _ in range(iters):
            g = np.zeros_like(c)
            for j in np.where(free)[0]:
                e = np.zeros(4); e[j] = h
                g[:, j] = (delta_e00(f((c + e) / 100.0), aims) - val) / h
            gn = np.linalg.norm(g, axis=1, keepdims=True) + 1e-12
            cn = _project(c - lr[:, None] * g / gn, tac_max)
            if k_fixed is not None:
                cn[:, 3] = c[:, 3]
            vn = delta_e00(f(cn / 100.0), aims)
            ok = vn < val
            c[ok], val[ok] = cn[ok], vn[ok]
            lr = np.where(ok, lr * 1.2, lr * 0.5).clip(1e-3, 10)
        better = val < best_v
        best_v[better], best_c[better] = val[better], c[better]
    return best_v, best_c
