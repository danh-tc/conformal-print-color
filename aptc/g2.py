"""G2 benchmark: discrete CMYK-to-CMYK conversion (see G2_PREREG.md).

Every model sees Lab_T only on the adaptation set (paper white + N-1 patches). The surrogate
floor (aptc/floor.py) is fitted on all target patches and is used ONLY to stratify the
analysis; it is never an input of any method.
"""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import PolynomialFeatures

from .color import delta_e00, paper_white_correct
from .convert import SMOOTHINGS, WGRID, _folds, rbf_fit

ALPHAS = (1e-3, 1e-2, 1e-1, 1.0, 10.0)
TAC = 300.0
KTOL = 10.0
POOL = 200  # paper white + 199
NQ = 256
NS = (25, 50, 100, 200)  # N = 10 dropped (G2 addendum 1)
METHODS = ("B0", "B1", "B2", "B3", "B4", "B5", "B6")

_poly = PolynomialFeatures(2)


def _quad(x):
    return _poly.fit_transform(x / 100.0)


def quad_fit(x, y, alpha):
    return Ridge(alpha=alpha).fit(_quad(x), y)


def fit_predict(x, ls, lt, adapt, cand, white, rng):
    """Predicted Lab_T on candidates for B1-B6. lt is read only at `adapt` (white ∈ adapt)."""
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
    p = {}
    p["B1"] = paper_white_correct(sc, ls[white], lt[white])
    p["B2"] = sc + quad_fit(xa, ya - sa, aq).predict(_quad(xc))
    p["B3"] = rbf_fit(xa, ya, sd)(xc / 100.0)
    p["B4"] = sc + rbf_fit(xa, ya - sa, st)(xc / 100.0)
    cvd, cvt = cv[("d", sd)], cv[("t", st)]
    p["B5"] = p["B3"] if cvd < cvt else p["B4"]
    od, ot = oof[("d", sd)], oof[("t", st)]
    wcv = [float(delta_e00(w * od + (1 - w) * ot, ya).mean()) for w in WGRID]
    w = float(WGRID[int(np.argmin(wcv))])
    p["B6"] = w * p["B3"] + (1 - w) * p["B4"]
    info = dict(cv_direct=cvd, cv_transfer=cvt, cv_quad=cv[("q", aq)], s_direct=sd,
                s_transfer=st, alpha_quad=aq, w_stack=w, chose_direct=float(cvd < cvt))
    return p, info


def choose(pred_de, feasible, dist):
    """argmin predicted ΔE00 over feasible candidates; exact ties -> smaller CMYK distance."""
    de = np.where(feasible, pred_de, np.inf)
    m = de.min(1, keepdims=True)
    tie = de <= m
    return np.where(tie, dist, np.inf).argmin(1)


def make_split(n_patches, white, seed):
    nonwhite = np.setdiff1d(np.arange(n_patches), [white])
    perm = np.random.default_rng(seed).permutation(nonwhite)
    pool = np.concatenate([[white], perm[:POOL - 1]])
    cand = perm[POOL - 1:]
    return perm, pool, cand


def run_split(pair, floor, seed, ns=NS):
    x, ls, lt, white = pair["cmyk"], pair["lab_src"], pair["lab_tgt"], pair["white_idx"]
    perm, pool, cand = make_split(len(x), white, seed)
    xc = x[cand]
    qpool = cand[xc.sum(1) <= TAC]
    q = np.random.default_rng([seed, 1]).choice(qpool, NQ, replace=False)
    aims = ls[q]
    tac_ok = xc.sum(1) <= TAC
    dk = np.abs(xc[None, :, 3] - x[q][:, None, 3])
    feas = {"free": np.broadcast_to(tac_ok, (NQ, len(cand))), "klock": tac_ok[None] & (dk <= KTOL)}
    dist = np.linalg.norm(xc[None] - x[q][:, None], axis=2)
    true_de = delta_e00(lt[cand][None], aims[:, None])
    cand_index = {c: i for i, c in enumerate(cand)}
    qi = np.array([cand_index[c] for c in q])
    oracle = {k: np.where(f, true_de, np.inf).min(1) for k, f in feas.items()}
    for k, f in feas.items():
        assert f[np.arange(NQ), qi].all(), "keep-CMYK must be feasible"
    fl = floor[q]
    out = []

    def record(N, method, cons, j, info):
        de = true_de[np.arange(NQ), j]
        tac = xc[j].sum(1)
        dK = np.abs(xc[j, 3] - x[q, 3])
        assert (tac <= TAC + 1e-9).all(), "TAC violated"
        if cons == "klock":
            assert (dK <= KTOL + 1e-9).all(), "K window violated"
        out.append(dict(seed=seed, N=N, method=method, cons=cons, q=q, de=de,
                        oracle=oracle[cons], floor=fl, tac=tac, dK=dK, **info))

    for cons in feas:  # B0 keep CMYK (independent of N)
        record(0, "B0", cons, qi, {})
    for N in ns:
        adapt = pool[:N]
        rng = np.random.default_rng([seed, 2, N])
        p, info = fit_predict(x, ls, lt, adapt, cand, white, rng)
        for m in ("B1", "B2", "B3", "B4", "B5", "B6"):
            if m == "B1" and N != ns[0]:
                continue  # B1 uses only the paper white: N_eff = 1
            pde = delta_e00(p[m][None], aims[:, None])
            for cons, f in feas.items():
                record(1 if m == "B1" else N, m, cons, choose(pde, f, dist), info)
    return out
