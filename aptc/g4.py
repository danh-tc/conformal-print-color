"""G4: conversion-aware stacking (B7) and keep-CMYK fallback (B8, P). See G4_PREREG.md.

Leakage guard: Lab_T is read only at the adaptation patches (`adapt`) inside `fit_predict`
and `bank_weight`; Lab_T of candidates is used only in `run_split` to score choices.
"""
import numpy as np

from .color import delta_e00
from .convert import SMOOTHINGS, WGRID, _folds, rbf_fit
from .g2 import ALPHAS, KTOL, NQ, NS, TAC, _quad, make_split, quad_fit

TAUS = (0.25, 0.5, 1.0, 1.5, 2.0, 3.0)


def bank_weight(xa, ya, od, ot, aims_cmyk, aims_lab, cons):
    """Conversion-aware w: mean measured ΔE00 of bank conversions (aims = source chart)."""
    feas = np.broadcast_to(xa.sum(1) <= TAC, (len(aims_lab), len(xa)))
    if cons == "klock":
        feas = feas & (np.abs(xa[None, :, 3] - aims_cmyk[:, None, 3]) <= KTOL)
    ok = feas.any(1)
    feas, aims_lab = feas[ok], aims_lab[ok]
    true = delta_e00(ya[None], aims_lab[:, None])
    errs = []
    for w in WGRID:
        yw = w * od + (1 - w) * ot
        pde = np.where(feas, delta_e00(yw[None], aims_lab[:, None]), np.inf)
        j = pde.argmin(1)
        errs.append(true[np.arange(len(j)), j].mean())
    errs = np.array(errs)
    return float(WGRID[int(np.flatnonzero(errs == errs.min())[0])]), errs


def fit_predict(x, ls, lt, adapt, cand, white, rng, bank_cmyk, bank_lab):
    assert white in adapt
    xa, ya, sa = x[adapt], lt[adapt], ls[adapt]
    n = len(adapt)
    folds = _folds(n, min(5, n), rng)
    oof = {}
    for s in SMOOTHINGS:
        d, t = np.zeros((n, 3)), np.zeros((n, 3))
        for f in folds:
            tr = np.setdiff1d(np.arange(n), f)
            d[f] = rbf_fit(xa[tr], ya[tr], s)(xa[f] / 100.0)
            t[f] = sa[f] + rbf_fit(xa[tr], ya[tr] - sa[tr], s)(xa[f] / 100.0)
        oof[("d", s)], oof[("t", s)] = d, t
    for a in ALPHAS:
        r = np.zeros((n, 3))
        for f in folds:
            tr = np.setdiff1d(np.arange(n), f)
            r[f] = sa[f] + quad_fit(xa[tr], ya[tr] - sa[tr], a).predict(_quad(xa[f]))
        oof[("q", a)] = r
    cv = {k: float(delta_e00(v, ya).mean()) for k, v in oof.items()}
    sd = min(SMOOTHINGS, key=lambda s: cv[("d", s)])
    st = min(SMOOTHINGS, key=lambda s: cv[("t", s)])
    aq = min(ALPHAS, key=lambda a: cv[("q", a)])
    xc, sc = x[cand], ls[cand]
    p = {"B2": sc + quad_fit(xa, ya - sa, aq).predict(_quad(xc)),
         "B3": rbf_fit(xa, ya, sd)(xc / 100.0),
         "B4": sc + rbf_fit(xa, ya - sa, st)(xc / 100.0)}
    od, ot = oof[("d", sd)], oof[("t", st)]
    wcv = [float(delta_e00(w * od + (1 - w) * ot, ya).mean()) for w in WGRID]
    w6 = float(WGRID[int(np.argmin(wcv))])
    p["B6"] = w6 * p["B3"] + (1 - w6) * p["B4"]
    info = {"w6": w6}
    for cons in ("free", "klock"):
        w7, _ = bank_weight(xa, ya, od, ot, bank_cmyk, bank_lab, cons)
        p[f"B7|{cons}"] = w7 * p["B3"] + (1 - w7) * p["B4"]
        info[f"w7_{cons}"] = w7
    return p, info


def run_split(pair, floor, seed, ns=NS):
    x, ls, lt, white = pair["cmyk"], pair["lab_src"], pair["lab_tgt"], pair["white_idx"]
    perm, pool, cand = make_split(len(x), white, seed)
    xc = x[cand]
    q = np.random.default_rng([seed, 1]).choice(cand[xc.sum(1) <= TAC], NQ, replace=False)
    aims = ls[q]
    ci = {c: i for i, c in enumerate(cand)}
    qi = np.array([ci[c] for c in q])
    tac_ok = xc.sum(1) <= TAC
    dk = np.abs(xc[None, :, 3] - x[q][:, None, 3])
    feas = {"free": np.broadcast_to(tac_ok, (NQ, len(cand))), "klock": tac_ok[None] & (dk <= KTOL)}
    dist = np.linalg.norm(xc[None] - x[q][:, None], axis=2)
    true_de = delta_e00(lt[cand][None], aims[:, None])
    oracle = {k: np.where(f, true_de, np.inf).min(1) for k, f in feas.items()}
    keep_de = true_de[np.arange(NQ), qi]
    bank = x.sum(1) <= TAC  # bank aims: source chart only
    bank_cmyk, bank_lab = x[bank], ls[bank]
    out = []

    def choose(pde, f):
        de = np.where(f, pde, np.inf)
        tie = de <= de.min(1, keepdims=True)
        return np.where(tie, dist, np.inf).argmin(1)

    def record(N, method, cons, j, extra):
        de = true_de[np.arange(NQ), j]
        tac, dK = xc[j].sum(1), np.abs(xc[j, 3] - x[q, 3])
        assert (tac <= TAC + 1e-9).all()
        if cons == "klock":
            assert (dK <= KTOL + 1e-9).all()
        out.append(dict(seed=seed, N=N, method=method, cons=cons, q=q, de=de, oracle=oracle[cons],
                        floor=floor[q], tac=tac, dK=dK, kept=(j == qi), worse=(de - keep_de > 1.0),
                        **extra))

    for cons in feas:
        record(0, "B0", cons, qi, {})
    for N in ns:
        adapt = pool[:N]
        p, info = fit_predict(x, ls, lt, adapt, cand, white, np.random.default_rng([seed, 2, N]),
                              bank_cmyk, bank_lab)
        pde = {m: delta_e00(p[m][None], aims[:, None]) for m in ("B2", "B3", "B4", "B6")}
        for cons, f in feas.items():
            pde["B7"] = delta_e00(p[f"B7|{cons}"][None], aims[:, None])
            for m in ("B2", "B3", "B4", "B6", "B7"):
                j = choose(pde[m], f)
                record(N, m, cons, j, info)
                if m in ("B6", "B7"):
                    gain = pde[m][np.arange(NQ), qi] - pde[m][np.arange(NQ), j]
                    for tau in TAUS:
                        jf = np.where(gain < tau, qi, j)
                        record(N, f"{'B8' if m == 'B6' else 'P'}_t{tau}", cons, jf, info)
    return out
