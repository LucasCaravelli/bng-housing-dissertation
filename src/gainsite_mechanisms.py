"""Where should an amenity effect show up? Splits of the repeat-sales DiD around gain sites.

Run from the Pipeline folder, after gainsite_repeat.py's inputs exist:
    python src/gainsite_mechanisms.py

S1 site size (>= 20 ha vs smaller); S2 valued created habitat (woodland, heath, wetland, trees
vs grassland and urban); S5 distance bands (0-250, 250-500, 500-750, 750-1000 m vs 2-4 km).
S3 (creation vs enhancement) and S4 (public access) wait for data; see notes.
Specification and reading rules: notes/gainsite_mechanisms.md.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gainsite_repeat as G  # noqa: E402

VALUED = {"Woodland and forest", "Heathland and shrub", "Wetland", "Individual trees"}
BANDS = [(0, 250), (250, 500), (500, 750), (750, 1000)]
M_HOLM = 4                    # four planned difference tests (S1-S4), whether or not all run
TOST = 0.03


def site_groups(sites):
    g = sites[["ref", "site_ha", "main_habitat"]].copy()
    g["S1"] = np.where(g.site_ha >= 20, "large", "small")
    g["S2"] = np.where(g.main_habitat.isin(VALUED), "valued", "grassland")
    return g


def with_groups(x, groups, split, levels):
    """Inner x Straddle split by a site-level group: one treatment column per level."""
    x = x.merge(groups[["ref", split]], on="ref", how="left", validate="many_to_one")
    assert x[split].notna().all()
    cols = []
    for lv in levels:
        c = f"treat_{lv}"
        x[c] = x.treat * (x[split] == lv)
        cols.append(c)
    return x, cols


def with_bands(x_all, fake_shift=0, drift=False):
    """Distance bands within 1 km, each against the 2-4 km ring; 1-2 km dropped."""
    x = G.prepare(x_all, inner_max=1000.0, fake_shift=fake_shift, drift=drift)
    band = np.full(len(x), "outer", dtype=object)
    for lo, hi in BANDS:
        band[(x.dist >= lo) & (x.dist < hi)] = f"b{lo}"
    x["band"] = band
    x["site_ring"] = x.ref + "_" + x.band        # ring FE per band
    cols = []
    for lo, _ in BANDS:
        c = f"treat_b{lo}"
        x[c] = x.straddle * (x.band == f"b{lo}")
        cols.append(c)
    return x, cols


def fit_cols(x, cols, drift=False, cluster="ref"):
    rhs = " + ".join(cols + (["inner_years"] if drift else []))
    m = pf.feols(f"dU ~ {rhs} | {G.FE}", data=x, vcov={"CRV1": cluster})
    out = {}
    for c in cols:
        b, s = float(m.coef()[c]), float(m.se()[c])
        out[c] = {"beta": b, "se": s, "p": 2 * (1 - norm.cdf(abs(b / s))), "mde": 2.8 * s,
                  "ci95_lo": b - 1.96 * s, "ci95_hi": b + 1.96 * s,
                  "tost_3pct": bool(b - 1.645 * s > -TOST and b + 1.645 * s < TOST),
                  "treated_pairs": int(x[c].sum()), "sites_with_treated": x.loc[x[c] == 1, "ref"].nunique()}
    return out, m


def difference(m, a, b):
    """beta_a - beta_b, its SE from the clustered covariance, and a one-sided p for a > b."""
    names = list(m.coef().index)
    V = np.asarray(m._vcov)
    ia, ib = names.index(a), names.index(b)
    diff = float(m.coef()[a] - m.coef()[b])
    se = float(np.sqrt(V[ia, ia] + V[ib, ib] - 2 * V[ia, ib]))
    return diff, se, 1 - norm.cdf(diff / se)


def holm(pvals, m=M_HOLM):
    """Holm step-down adjusted p-values for the tests that ran, out of m planned."""
    order = np.argsort(pvals)
    adj = np.empty(len(pvals))
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def verify(x_all, groups, sites):
    # V1 group assignment, hand check of 10 sites per split
    for _, r in groups.sample(10, random_state=1).iterrows():
        assert (r.S1 == "large") == (r.site_ha >= 20)
        assert (r.S2 == "valued") == (r.main_habitat in VALUED)
    # V2 one group containing every site reproduces the base beta
    x = G.prepare(x_all, drift=False)
    base = G.fit(x, drift=False)[0]["beta"]
    one = groups.assign(ALL="all")
    xg, cols = with_groups(x, one, "ALL", ["all"])
    b = fit_cols(xg, cols)[0]["treat_all"]["beta"]
    assert abs(b - base) < 1e-10, (b, base)
    # V3 injected +0.05 in one group only
    xg, cols = with_groups(x, groups, "S1", ["large", "small"])
    b0 = fit_cols(xg, cols)[0]
    b1 = fit_cols(xg.assign(dU=xg.dU + 0.05 * xg.treat_large), cols)[0]
    assert abs(b1["treat_large"]["beta"] - b0["treat_large"]["beta"] - 0.05) < 1e-8
    assert abs(b1["treat_small"]["beta"] - b0["treat_small"]["beta"]) < 1e-8
    return {"V1": "ok", "V2 base beta": base, "V3": "ok"}


def main():
    p, counts, _ = G.build_pairs()
    sites = G.load_sites()
    x_all = G.attach(p[["easting", "northing", "q1", "q2", "dU", "years", "lad", "addr"]], sites)
    groups = site_groups(sites)
    print("sites per group:", groups.S1.value_counts().to_dict(), groups.S2.value_counts().to_dict())
    print("verification:", verify(x_all, groups, sites))

    rows, diffs = [], []
    for split, (pred, comp) in {"S1": ("large", "small"), "S2": ("valued", "grassland")}.items():
        for drift in (False, True):
            for label, shift in (("main", 0), ("placebo g-8", 8)):
                x = G.prepare(x_all, drift=drift, fake_shift=shift)
                xg, cols = with_groups(x, groups, split, [pred, comp])
                res, m = fit_cols(xg, cols, drift=drift)
                for c, r in res.items():
                    rows.append({"split": split, "group": c.replace("treat_", ""), "drift": drift,
                                 "version": label, **r})
                if label == "main":
                    d, se, p1 = difference(m, f"treat_{pred}", f"treat_{comp}")
                    diffs.append({"split": split, "drift": drift, "pred_minus_comp": d, "se": se,
                                  "p_one_sided": p1})
    for drift in (False, True):
        for label, shift in (("main", 0), ("placebo g-8", 8)):
            xb, cols = with_bands(x_all, fake_shift=shift, drift=drift)
            res, _ = fit_cols(xb, cols, drift=drift)
            for c, r in res.items():
                rows.append({"split": "S5", "group": c.replace("treat_", ""), "drift": drift,
                             "version": label, **r})
    t = pd.DataFrame(rows)
    dd = pd.DataFrame(diffs)
    for drift in (False, True):
        k = dd.drift == drift
        dd.loc[k, "p_holm_of_4"] = holm(dd.loc[k, "p_one_sided"].to_numpy())
    t.to_csv(G.OUT / f"mechanisms_{G.TAG}.csv", index=False)
    dd.to_csv(G.OUT / f"mechanisms_differences_{G.TAG}.csv", index=False)
    pd.set_option("display.width", 220)
    show = ["split", "group", "drift", "version", "beta", "se", "p", "mde", "tost_3pct", "treated_pairs",
            "sites_with_treated"]
    print("\n" + t[show].round(4).to_string(index=False))
    print("\n" + dd.round(4).to_string(index=False))


# ---------------------------------------------------------------------------
# Wild cluster restricted bootstrap (added 1 Dec 2026 after seeing that S2's predicted group has
# only 18 sites with treated pairs: CRV1 SEs are unreliable with so few treated clusters)
# ---------------------------------------------------------------------------

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


def wild_bootstrap(x, cols, target, B=999, grid=None, batch=250, seed=None):
    """WCR bootstrap-t for one coefficient (clusters = sites, Webb weights), with a confidence
    interval by test inversion. Every FE group lies inside one site, so multiplying residuals
    by site-constant weights commutes with the FE projection: demean once, then bootstrap."""
    from scipy import sparse
    from intensity_robustness import demean, fe_groups
    seed = G.config.SEED if seed is None else seed
    groups = fe_groups(x, ["site_ring", "site_str", "site_q1", "site_q2"])
    for g in groups:                                   # the commuting argument needs nesting
        assert (x.groupby(g).ref.nunique() == 1).all()
    M = demean(x[["dU"] + cols].to_numpy(float), groups, np.ones(len(x)), tol=1e-12)
    y, X = M[:, 0], M[:, 1:]
    k = cols.index(target)
    cl, _ = pd.factorize(x.ref)
    C = sparse.csr_matrix((np.ones(len(x)), (np.arange(len(x)), cl)))
    n, G_, K = len(x), C.shape[1], X.shape[1]
    XtXi = np.linalg.inv(X.T @ X)
    adj = G_ / (G_ - 1) * (n - 1) / (n - K)

    def tstats(Y):                                     # Y: n x b
        Bt = XtXi @ (X.T @ Y)
        E = Y - X @ Bt
        V = np.zeros(Y.shape[1])
        for j in range(Y.shape[1]):
            S = C.T @ (X * E[:, [j]])                  # G x K cluster scores
            V[j] = adj * (XtXi @ (S.T @ S) @ XtXi)[k, k]
        return Bt[k], np.sqrt(V)

    b_hat, se_hat = tstats(y[:, None])
    b_hat, se_hat = float(b_hat[0]), float(se_hat[0])
    rng = np.random.default_rng(seed)
    W = WEBB[rng.integers(0, 6, size=(G_, B))]
    others = [j for j in range(K) if j != k]

    def pvalue(b0):
        Xr = X[:, others]
        yr = y - b0 * X[:, k]
        gam = np.linalg.lstsq(Xr, yr, rcond=None)[0]
        fit_r, u_r = Xr @ gam + b0 * X[:, k], yr - Xr @ gam
        t0 = (b_hat - b0) / se_hat
        ts = []
        for s0 in range(0, B, batch):
            w = W[:, s0:s0 + batch]
            Ystar = fit_r[:, None] + u_r[:, None] * w[cl]
            bs, ses = tstats(Ystar)
            ts.append((bs - b0) / ses)
        ts = np.concatenate(ts)
        return float(np.mean(np.abs(ts) >= abs(t0)))

    # check: unit weights reproduce the point estimate exactly
    chk = tstats((X @ (XtXi @ (X.T @ y)) + (y - X @ (XtXi @ (X.T @ y))))[:, None])[0][0]
    assert abs(chk - b_hat) < 1e-10
    out = {"beta": b_hat, "se_crv1_hand": se_hat, "p_wcr_at_0": pvalue(0.0), "B": B,
           "clusters": G_, "treated_clusters": int(x.loc[x[target] == 1, "ref"].nunique())}
    if grid is not None:
        ps = np.array([pvalue(b0) for b0 in grid])
        for lvl, a in (("90", 0.10), ("95", 0.05)):
            keep = grid[ps > a]
            out[f"ci{lvl}_lo"], out[f"ci{lvl}_hi"] = (float(keep.min()), float(keep.max())) if len(keep) else (np.nan, np.nan)
        out["grid_edge_hit"] = bool(ps[0] > 0.05 or ps[-1] > 0.05)
    return out


def run_bootstrap():
    p, counts, _ = G.build_pairs()
    sites = G.load_sites()
    x_all = G.attach(p[["easting", "northing", "q1", "q2", "dU", "years", "lad", "addr"]], sites)
    groups = site_groups(sites)
    x = G.prepare(x_all, drift=False)
    xg, cols = with_groups(x, groups, "S2", ["valued", "grassland"])
    pyf = fit_cols(xg, cols)[0]["treat_valued"]
    grid = np.round(np.arange(-0.06, 0.0601, 0.0025), 4)
    r = wild_bootstrap(xg, cols, "treat_valued", grid=grid)
    r["beta_pyfixest"], r["se_pyfixest"] = pyf["beta"], pyf["se"]
    assert abs(r["beta"] - pyf["beta"]) < 1e-8, (r["beta"], pyf["beta"])
    r["tost_3pct_wcr"] = bool(r["ci90_lo"] > -TOST and r["ci90_hi"] < TOST)
    pd.DataFrame([r]).to_csv(G.OUT / f"mechanisms_S2_wildboot_{G.TAG}.csv", index=False)
    print(pd.Series(r).to_string())


if __name__ == "__main__":
    run_bootstrap() if sys.argv[1:] == ["bootstrap"] else main()
