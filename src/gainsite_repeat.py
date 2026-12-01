"""Repeat-sales difference-in-differences around registered gain sites.

Run from the Pipeline folder, after hedonic_base.py and gainsite_context.py:
    python src/gainsite_repeat.py

The same home's change in quality-adjusted price across two sales, within 1 km of a gain site
against 2-4 km away, when registration falls between the two sales. Fixed characteristics of
the home and its location (including the pre-BNG premium near future sites) drop out.
Specification, checks and reading rules: notes/gainsite_repeat_sales.md.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.spatial import cKDTree
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from hedonic_base import WORK, quarter_index  # noqa: E402
from intensity_robustness import fit_hand  # noqa: E402

CONTEXT = config.PROCESSED_DIR / "bng"
OUT = config.PROCESSED_DIR / "gainsites"
TAG = "2026-11-06_sites"
MAXD = 4000.0
MIN_GAP_DAYS = 183          # at least 6 months between the two sales
TRIM = 0.005                # top and bottom 0.5% of dU
TOST = 0.03


# ---------------------------------------------------------------------------
# Pairs
# ---------------------------------------------------------------------------

def build_pairs():
    d = pd.read_parquet(WORK / "sales_resid.parquet",
                        columns=["tid", "date", "q", "pcds", "easting", "northing", "lad", "ptype",
                                 "tenure", "new", "addr", "u"])
    d = d.sort_values(["addr", "date", "tid"], kind="mergesort").reset_index(drop=True)
    nxt = d.groupby("addr").shift(-1)
    has_next = nxt.tid.notna()
    n_raw = int(has_next.sum())
    assert n_raw == len(d) - d.addr.nunique(), "pairs != sales - homes"
    p = pd.DataFrame({"addr": d.addr[has_next], "pcds": d.pcds[has_next],
                      "easting": d.easting[has_next], "northing": d.northing[has_next],
                      "lad": d.lad[has_next], "tid1": d.tid[has_next], "tid2": nxt.tid[has_next],
                      "date1": d.date[has_next], "date2": nxt.date[has_next],
                      "q1": d.q[has_next], "q2": nxt.q[has_next].astype(int),
                      "dU": nxt.u[has_next] - d.u[has_next],
                      "new1": d.new[has_next], "new2": nxt.new[has_next].astype(int),
                      "same_type": (d.ptype == nxt.ptype)[has_next],
                      "same_tenure": (d.tenure == nxt.tenure)[has_next]})
    counts = {"pairs_raw": n_raw}
    keep = (p.new1 == 0) & (p.new2 == 0)
    counts["drop_new_build"] = int((~keep).sum())
    k2 = keep & p.same_type & p.same_tenure
    counts["drop_type_or_tenure_change"] = int((keep & ~k2).sum())
    gap = (p.date2 - p.date1).dt.days
    k3 = k2 & (gap >= MIN_GAP_DAYS)
    counts["drop_under_6_months"] = int((k2 & ~k3).sum())
    p = p[k3].copy()
    lo, hi = p.dU.quantile([TRIM, 1 - TRIM])
    k4 = p.dU.between(lo, hi)
    counts["drop_trim"] = int((~k4).sum())
    counts["trim_lo"], counts["trim_hi"] = float(lo), float(hi)
    p = p[k4].copy()
    p["years"] = (p.date2 - p.date1).dt.days / 365.25
    counts["pairs_kept"] = len(p)
    counts["homes"] = p.addr.nunique()
    return p.reset_index(drop=True), counts, d


def check_pairs(p, d, counts, rng, n=200):
    """V1: rebuild the pairs of a random sample of homes by hand from the raw sales."""
    lo, hi = counts["trim_lo"], counts["trim_hi"]
    addr = d.addr.to_numpy()
    for a in rng.choice(p.addr.unique(), size=n, replace=False):
        i0, i1 = np.searchsorted(addr, a, side="left"), np.searchsorted(addr, a, side="right")
        s = d.iloc[i0:i1].sort_values(["date", "tid"])
        hand = []
        for k in range(len(s) - 1):
            r1, r2 = s.iloc[k], s.iloc[k + 1]
            du = r2.u - r1.u
            if (r1.new == 0 and r2.new == 0 and r1.ptype == r2.ptype and r1.tenure == r2.tenure
                    and (r2.date - r1.date).days >= MIN_GAP_DAYS and lo <= du <= hi):
                hand.append((r1.tid, r2.tid, du, r1.q, r2.q))
        mine = p[p.addr == a].sort_values("date1")
        assert len(hand) == len(mine), a
        for (t1, t2, du, q1, q2), r in zip(hand, mine.itertuples()):
            assert t1 == r.tid1 and t2 == r.tid2 and abs(du - r.dU) < 1e-12 and q1 == r.q1 and q2 == r.q2, a
    return n


# ---------------------------------------------------------------------------
# Sites
# ---------------------------------------------------------------------------

def load_sites():
    s = pd.read_csv(CONTEXT / f"gainsite_context_{TAG}.csv")
    s["treat"] = pd.to_datetime(s.treat)
    s["works"] = pd.to_datetime(s.works_start, errors="coerce")
    s["g"] = quarter_index(s.treat)
    s["g_early"] = quarter_index(s[["treat", "works"]].min(axis=1))
    return s[s.treat.dt.year.isin([2024, 2025])].reset_index(drop=True)


def attach(points, sites):
    """Every point within MAXD of a site edge, stacked by site, with its distance to the edge."""
    xy = points[["easting", "northing"]].to_numpy(float)
    tree = cKDTree(xy)
    out = []
    for s in sites.itertuples(index=False):
        idx = np.asarray(tree.query_ball_point([s.easting, s.northing], r=s.radius_m + MAXD), dtype=int)
        if idx.size == 0:
            continue
        dist = np.clip(np.hypot(xy[idx, 0] - s.easting, xy[idx, 1] - s.northing) - s.radius_m, 0, None)
        out.append(pd.DataFrame({"row": idx, "ref": s.ref, "dist": dist, "g": s.g, "g_early": s.g_early}))
    a = pd.concat(out, ignore_index=True)
    return a.merge(points, left_on="row", right_index=True)


# ---------------------------------------------------------------------------
# Estimation
# ---------------------------------------------------------------------------

def prepare(x, inner_max=1000.0, gcol="g", fake_shift=0, drift=True):
    x = x[(x.dist < inner_max) | (x.dist >= 2000)].copy()
    x["inner"] = (x.dist < inner_max).astype(int)
    g = x[gcol] - fake_shift
    if fake_shift:                                   # placebo: both sales before the true date
        x = x[x.q2 < x[gcol]].copy()
        g = x[gcol] - fake_shift
    x["straddle"] = ((x.q1 < g) & (x.q2 >= g)).astype(int)
    x["treat"] = x.inner * x.straddle
    x["inner_years"] = x.inner * x.years if drift else 0.0
    x["site_ring"] = x.ref + "_" + x.inner.astype(str)
    x["site_str"] = x.ref + "_" + x.straddle.astype(str)
    x["site_q1"] = x.ref + "_" + x.q1.astype(str)
    x["site_q2"] = x.ref + "_" + x.q2.astype(str)
    return x


FE = "site_ring + site_str + site_q1 + site_q2"


def fit(x, cluster="ref", drift=True, **kw):
    rhs = "treat + inner_years" if drift else "treat"
    m = pf.feols(f"dU ~ {rhs} | {FE}", data=x, vcov={"CRV1": cluster}, **kw)
    b, s = float(m.coef()["treat"]), float(m.se()["treat"])
    tr = x[x.treat == 1]
    return {"beta": b, "se": s, "p": 2 * (1 - norm.cdf(abs(b / s))),
            "ci90_lo": b - 1.645 * s, "ci90_hi": b + 1.645 * s, "mde": 2.8 * s,
            "tost_3pct": bool(b - 1.645 * s > -TOST and b + 1.645 * s < TOST),
            "pairs": int(m._N), "treated_pairs": len(tr), "sites_with_treated": tr.ref.nunique(),
            "sites": x.ref.nunique()}, m


def verify(x):
    # V2 hand FWL route, like with like: no singleton removal, no (N-1)/(N-k) factor
    m0 = pf.feols(f"dU ~ treat + inner_years | {FE}", data=x, vcov={"CRV1": "ref"},
                  ssc=pf.ssc(k_adj=False), fixef_rm="none")
    b_h, se_h = fit_hand(x.rename(columns={"ref": "code"}), "dU", None,
                         ["site_ring", "site_str", "site_q1", "site_q2"], ["treat", "inner_years"], k=1)
    assert abs(b_h - float(m0.coef()["treat"])) < 1e-8, (b_h, m0.coef()["treat"])
    assert abs(se_h - float(m0.se()["treat"])) < 1e-8, (se_h, m0.se()["treat"])
    # V3 injected effect
    y = x.assign(dU=x.dU + 0.05 * x.treat)
    b0 = float(pf.feols(f"dU ~ treat + inner_years | {FE}", data=x, fixef_rm="none").coef()["treat"])
    b1 = float(pf.feols(f"dU ~ treat + inner_years | {FE}", data=y, fixef_rm="none").coef()["treat"])
    assert abs((b1 - b0) - 0.05) < 1e-8, b1 - b0
    return {"V2_beta_hand": b_h, "V2_se_hand": se_h, "V3_injected_shift": b1 - b0}


def levels(sites, d):
    """Comparison: sale-level ring DiD on the same sites (levels of u, not changes)."""
    sales = d[d.new == 0][["easting", "northing", "q", "u"]].reset_index(drop=True)
    x = attach(sales, sites)
    x = x[(x.dist < 1000) | (x.dist >= 2000)].copy()
    x["inner"] = (x.dist < 1000).astype(int)
    x["treat"] = x.inner * (x.q >= x.g)
    x["site_ring"] = x.ref + "_" + x.inner.astype(str)
    x["site_q"] = x.ref + "_" + x.q.astype(str)
    m = pf.feols("u ~ treat | site_ring + site_q", data=x, vcov={"CRV1": "ref"})
    pre = x[x.q < x.g]
    gap = pre[pre.inner == 1].u.mean() - pre[pre.inner == 0].u.mean()
    return {"beta": float(m.coef()["treat"]), "se": float(m.se()["treat"]), "sales": int(m._N),
            "pre_level_gap_inner_minus_outer": gap}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(config.SEED)
    p, counts, d = build_pairs()
    print("pairs:", counts)
    print(f"V1 pairs rebuilt by hand for {check_pairs(p, d, counts, rng)} random homes: identical")
    sites = load_sites()
    pts = p[["easting", "northing", "q1", "q2", "dU", "years", "lad", "addr"]]
    x_all = attach(pts, sites)
    print(f"sites {len(sites)}; stacked pair-site rows within 4 km: {len(x_all):,}")

    rows = []
    specs = [("1 main", dict()),
             ("2 inner 0-500 m", dict(inner_max=500.0)),
             ("3 works start as date", dict(gcol="g_early")),
             ("4 no ring drift", dict(drift=False)),
             ("5 placebo: fake date g-8 quarters, pre-g pairs", dict(fake_shift=8))]
    for name, kw in specs:
        x = prepare(x_all, **kw)
        r, m = fit(x, drift=kw.get("drift", True))
        rows.append({"check": name, **r})
        if name == "1 main":
            print("verification:", verify(x))
            r6, _ = fit(x, cluster="lad")
            rows.append({"check": "6 clustered by council", **r6})
            pi = float(m.coef()["inner_years"])
            print(f"ring drift (inner x years held): {pi:+.4f} ({float(m.se()['inner_years']):.4f})")
    t = pd.DataFrame(rows)
    lv = levels(sites, d)
    print(f"\nlevels comparison (same sites, sale level): beta {lv['beta']:+.4f} ({lv['se']:.4f}), "
          f"{lv['sales']:,} sales; pre-period level gap inner - outer {lv['pre_level_gap_inner_minus_outer']:+.4f}")
    t.to_csv(OUT / f"repeat_sales_{TAG}.csv", index=False)
    pd.DataFrame([{**counts, **{f"levels_{k}": v for k, v in lv.items()}}]).to_csv(
        OUT / f"repeat_sales_counts_{TAG}.csv", index=False)
    pd.set_option("display.width", 220)
    print("\n" + t.round(4).to_string(index=False))
    posthoc(x_all)


# ---------------------------------------------------------------------------
# Post-hoc diagnostics (added 1 Dec 2026 AFTER the pre-specified placebo failed; see Part B)
# ---------------------------------------------------------------------------

def posthoc(x_all):
    """Placebos at 4, 8 and 12 quarters with and without the ring drift, the no-drift versions
    of checks 1-3 and 6, and the inner-minus-outer price-change profile by years held."""
    rows = []
    for shift in (4, 8, 12):
        for drift in (True, False):
            r, _ = fit(prepare(x_all, fake_shift=shift, drift=drift), drift=drift)
            rows.append({"diag": f"placebo g-{shift}q", "drift": drift, **r})
    pd.DataFrame(rows).to_csv(OUT / f"repeat_sales_posthoc_placebos_{TAG}.csv", index=False)
    rows = []
    for name, kw, cl in [("no drift: main", {}, "ref"), ("no drift: clustered by council", {}, "lad"),
                         ("no drift: inner 0-500 m", {"inner_max": 500.0}, "ref"),
                         ("no drift: works start as date", {"gcol": "g_early"}, "ref")]:
        r, _ = fit(prepare(x_all, drift=False, **kw), drift=False, cluster=cl)
        rows.append({"diag": name, **r})
    pd.DataFrame(rows).to_csv(OUT / f"repeat_sales_posthoc_nodrift_{TAG}.csv", index=False)
    x = prepare(x_all)
    pre = x[x.q2 < x.g].copy()
    pre["hold_bin"] = pd.cut(pre.years, [0.5, 1, 2, 3, 4, 5, 6, 9])
    prof = pre.groupby(["hold_bin", "inner"], observed=True).dU.agg(["mean", "count"]).unstack()
    print("\npost-hoc: mean dU by years held, pairs before registration (inner 1 vs outer 0):\n"
          + prof.round(4).to_string())


if __name__ == "__main__":
    main()
