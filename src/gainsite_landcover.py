"""Did registered gain sites change land-cover type between 2021 and 2025, relative to similar land nearby?

Run from the Pipeline folder (after copying the UKCEH LCM 2021 and 2025 25 m rasters to
~/Diss Data/landcover/):
    python src/gainsite_landcover.py

Each site is a disc of its registered area around its grid reference; each gets 20 control discs of
the same size 2-10 km away with the same dominant 2021 class. Outcomes are shares of pixels changing
class. Specification, checks and reading rules: notes/gainsite_landcover.md.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
import rasterio
from rasterio.windows import from_bounds
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

LC = config.WORK_ROOT / "landcover"
MAPS = {2021: LC / "gblcm25m2021.tif", 2025: LC / "gblcm2025_25m.tif"}
SITES = config.PROCESSED_DIR / "bng" / "gainsite_context_2026-11-06_sites.csv"
OUT = config.PROCESSED_DIR / "landcover"
N_CONTROLS, MAX_DRAWS, MIN_CONTROLS = 20, 2000, 5
FARMED = {3, 4}                                   # arable, improved grassland
HABITAT = {1, 2, 5, 6, 7, 8, 9, 10, 11, 14}       # woodland, semi-natural grassland, fen, heath, bog, freshwater
WOOD = {1, 2}
SEMI = {1, 2, 5, 6, 7, 8, 9, 10, 11}
DEVELOPED = {3, 4, 20, 21}
URBAN_WATER = {13, 14, 20, 21}
MAIN_CUTOFF = pd.Timestamp("2025-06-30")


class Maps:
    def __init__(self):
        self.src = {y: rasterio.open(p) for y, p in MAPS.items()}
        a, b = self.src[2021], self.src[2025]
        assert a.crs.to_epsg() == 27700 and b.crs.to_epsg() == 27700, (a.crs, b.crs)
        assert abs(a.res[0] - 25) < 1e-9 and abs(b.res[0] - 25) < 1e-9
        self.same_grid = a.transform == b.transform

    def disc(self, x, y, r_in, r_out):
        """Classes of pixels whose centre lies at distance in [r_in, r_out] from (x, y), both years."""
        out = {}
        for yr, s in self.src.items():
            w = from_bounds(x - r_out - 25, y - r_out - 25, x + r_out + 25, y + r_out + 25, s.transform)
            w = w.round_offsets().round_lengths()
            a = s.read(1, window=w, boundless=True, fill_value=0)
            t = s.window_transform(w)
            cols, rows = np.meshgrid(np.arange(a.shape[1]), np.arange(a.shape[0]))
            cx, cy = t.c + (cols + 0.5) * t.a, t.f + (rows + 0.5) * t.e
            d = np.hypot(cx - x, cy - y)
            m = (d <= r_out) & (d >= r_in)
            out[yr] = (a[m], np.round(cx[m], 1), np.round(cy[m], 1))
        if not self.same_grid:                     # align by pixel centre
            k21 = pd.DataFrame({"x": out[2021][1], "y": out[2021][2], "c21": out[2021][0]})
            k25 = pd.DataFrame({"x": out[2025][1], "y": out[2025][2], "c25": out[2025][0]})
            j = k21.merge(k25, on=["x", "y"])
            return j.c21.to_numpy(), j.c25.to_numpy()
        return out[2021][0], out[2025][0]


def outcomes(c21, c25):
    ok = (c21 > 0) & (c25 > 0)
    c21, c25 = c21[ok], c25[ok]
    n = len(c21)
    if n == 0:
        return None
    isin = np.isin
    return {"pixels": n,
            "O1_any_change": float(np.mean(c21 != c25)),
            "O2_habitat_gain": float(np.mean(isin(c21, list(FARMED)) & isin(c25, list(HABITAT)))),
            "O3_woodland_gain": float(np.mean(~isin(c21, list(WOOD)) & isin(c25, list(WOOD)))),
            "O4_loss": float(np.mean(isin(c21, list(SEMI)) & isin(c25, list(DEVELOPED)))),
            "dominant_2021": int(np.bincount(c21).argmax()),
            "urban_water_2021": float(np.mean(isin(c21, list(URBAN_WATER))))}


def load_sites():
    s = pd.read_csv(SITES)
    s["ref_date"] = pd.to_datetime(s.ref_date)
    s = s[s.gr_digits >= 6].copy()
    s["group"] = np.where(s.ref_date.dt.year == 2024, "2024",
                          np.where(s.ref_date <= MAIN_CUTOFF, "2025 H1", "later"))
    return s.reset_index(drop=True)


def draw_controls(M, s, all_xy, rng):
    tree = cKDTree(all_xy)
    rows, short = [], []
    for site in s.itertuples():
        site_out = outcomes(*M.disc(site.easting, site.northing, 0, site.radius_m))
        if site_out is None:
            continue
        got, draws = 0, 0
        while got < N_CONTROLS and draws < MAX_DRAWS:
            draws += 1
            dist, ang = rng.uniform(2000, 10000), rng.uniform(0, 2 * np.pi)
            x, y = site.easting + dist * np.cos(ang), site.northing + dist * np.sin(ang)
            if tree.query_ball_point([x, y], 1000):                          # rule (i)
                continue
            o = outcomes(*M.disc(x, y, 0, site.radius_m))
            if o is None or o["pixels"] < 0.9 * site_out["pixels"]:           # off the map / at sea
                continue
            if o["dominant_2021"] != site_out["dominant_2021"] or o["urban_water_2021"] >= 0.2:  # (ii), (iii)
                continue
            got += 1
            rows.append({"ref": site.ref, "kind": "control", "k": got, "x": x, "y": y, **o})
        if got < MIN_CONTROLS:
            short.append(site.ref)
        rows.append({"ref": site.ref, "kind": "site", "k": 0, "x": site.easting, "y": site.northing, **site_out})
    return pd.DataFrame(rows), short


def ring_outcomes(M, d, s):
    r = s.set_index("ref").radius_m
    out = []
    for row in d.itertuples():
        rad = r[row.ref]
        o = outcomes(*M.disc(row.x, row.y, rad + 250, rad + 750))
        if o:
            out.append({"ref": row.ref, "kind": row.kind, "k": row.k, **o})
    return pd.DataFrame(out)


OUTS = ["O1_any_change", "O2_habitat_gain", "O3_woodland_gain", "O4_loss"]


def differences(d, s, keep):
    """Site minus the mean of its controls, by site; then the mean over sites with CIs."""
    ctrl = d[d.kind == "control"].groupby("ref")[OUTS].mean()
    site = d[d.kind == "site"].set_index("ref")[OUTS]
    diff = (site - ctrl).dropna().loc[lambda x: x.index.isin(keep)]
    rng = np.random.default_rng(config.SEED)
    boot = np.array([diff.iloc[rng.integers(0, len(diff), len(diff))].mean().to_numpy() for _ in range(999)])
    res = []
    for j, o in enumerate(OUTS):
        m, sd = diff[o].mean(), diff[o].std(ddof=1)
        se = sd / np.sqrt(len(diff))
        res.append({"outcome": o, "sites": len(diff), "site_mean": site.loc[diff.index, o].mean(),
                    "control_mean": ctrl.loc[diff.index, o].mean(), "diff": m, "se": se,
                    "ci95_lo": m - 1.96 * se, "ci95_hi": m + 1.96 * se,
                    "boot_lo": np.percentile(boot[:, j], 2.5), "boot_hi": np.percentile(boot[:, j], 97.5)})
    return pd.DataFrame(res), diff


def verify(M, s, d, all_xy):
    from rasterio.features import geometry_mask
    from shapely.geometry import Point
    # V1 pixel counts by an independent route (vector disc mask) for three sites
    src = M.src[2021]
    for site in s.head(3).itertuples():
        w = from_bounds(site.easting - site.radius_m - 25, site.northing - site.radius_m - 25,
                        site.easting + site.radius_m + 25, site.northing + site.radius_m + 25, src.transform)
        w = w.round_offsets().round_lengths()
        mask = ~geometry_mask([Point(site.easting, site.northing).buffer(site.radius_m, 256)],
                              out_shape=(int(w.height), int(w.width)), transform=src.window_transform(w))
        mine = len(M.disc(site.easting, site.northing, 0, site.radius_m)[0])
        assert abs(int(mask.sum()) - mine) <= max(2, 0.01 * mine), (site.ref, int(mask.sum()), mine)
    vals = np.unique(np.concatenate([M.disc(r.easting, r.northing, 0, r.radius_m)[0] for r in s.head(30).itertuples()]))
    assert set(vals) <= set(range(0, 22)), vals
    # V2 controls obey the rules and are reproducible
    tree = cKDTree(all_xy)
    c = d[d.kind == "control"]
    assert all(not tree.query_ball_point([x, y], 1000) for x, y in zip(c.x, c.y))
    sd = d[d.kind == "site"].set_index("ref").dominant_2021
    assert (c.dominant_2021.to_numpy() == sd.loc[c.ref].to_numpy()).all() and (c.urban_water_2021 < 0.2).all()
    # V3 mean difference = regression with site-group fixed effects (sites with exactly 20 controls)
    full = c.groupby("ref").size().loc[lambda n: n == N_CONTROLS].index
    x = d[d.ref.isin(full)].assign(is_site=lambda z: (z.kind == "site").astype(int))
    x["w"] = np.where(x.is_site == 1, 1.0, 1.0 / N_CONTROLS)
    b = float(pf.feols("O2_habitat_gain ~ is_site | ref", data=x, weights="w").coef()["is_site"])
    direct = (x[x.is_site == 1].set_index("ref").O2_habitat_gain
              - x[x.is_site == 0].groupby("ref").O2_habitat_gain.mean()).mean()
    assert abs(b - direct) < 1e-10, (b, direct)
    return {"V1": "pixel counts match; classes in 0-21", "V2": "controls obey rules",
            "V3 regression = mean difference": round(b, 8)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    M = Maps()
    print(f"same grid in both years: {M.same_grid}; 2021 bands {M.src[2021].count}, 2025 bands {M.src[2025].count}")
    allsites = pd.read_csv(SITES)
    all_xy = allsites[["easting", "northing"]].to_numpy(float)
    s = load_sites()
    print("sites by group:", s.group.value_counts().to_dict())
    d, short = draw_controls(M, s, all_xy, np.random.default_rng(config.SEED))
    d2, _ = draw_controls(M, s.head(5), all_xy, np.random.default_rng(config.SEED))
    assert d2[["x", "y"]].equals(d[d.ref.isin(s.head(5).ref)][["x", "y"]].reset_index(drop=True)), "draws not reproducible"
    print(f"sites dropped with < {MIN_CONTROLS} controls: {len(short)}")
    print("verification:", verify(M, s, d, all_xy))
    rings = ring_outcomes(M, d, s)
    d.to_csv(OUT / "discs.csv", index=False)
    rings.to_csv(OUT / "rings.csv", index=False)
    keep_all = set(d.ref) - set(short)
    res = []
    for label, refs in [("main: registered by Jun 2025", s[s.group != "later"].ref),
                        ("2024", s[s.group == "2024"].ref), ("2025 H1", s[s.group == "2025 H1"].ref),
                        ("later (Jul 2025 on)", s[s.group == "later"].ref)]:
        keep = set(refs) & keep_all
        t, _ = differences(d, s, keep)
        res.append(t.assign(sample=label, area="site"))
        t, _ = differences(rings, s, keep)
        res.append(t.assign(sample=label, area="ring 250-750 m (placebo)"))
    r = pd.concat(res, ignore_index=True)
    r.to_csv(OUT / "landcover_results.csv", index=False)
    pd.set_option("display.width", 220)
    print("\n" + r[["sample", "area", "outcome", "sites", "site_mean", "control_mean", "diff", "ci95_lo",
                    "ci95_hi"]].round(4).to_string(index=False))
    tr = d[d.kind == "site"]
    print("\nsite pixels 2021 dominant class:", tr.dominant_2021.value_counts().to_dict())


# ---------------------------------------------------------------------------
# Post-hoc (added 1 Dec 2026 after the pre-specified results): which transitions changed?
# ---------------------------------------------------------------------------

TRANSITIONS = {"arable to improved grassland": ({3}, {4}), "improved grassland to neutral grassland": ({4}, {5}),
               "improved grassland to arable": ({4}, {3}), "any to woodland": (set(range(1, 22)) - WOOD, WOOD),
               "arable or grassland to built": ({3, 4, 5}, {20, 21})}


def posthoc_transitions():
    M = Maps()
    d = pd.read_csv(OUT / "discs.csv")
    s = load_sites().set_index("ref")
    rows = []
    n_ctrl = d[d.kind == "control"].groupby("ref").size()
    enough = n_ctrl[n_ctrl >= MIN_CONTROLS].index                 # same rule as the main estimate
    for r in d[d.ref.isin(s[s.group != "later"].index) & d.ref.isin(enough)].itertuples():
        c21, c25 = M.disc(r.x, r.y, 0, s.loc[r.ref, "radius_m"])
        ok = (c21 > 0) & (c25 > 0)
        c21, c25 = c21[ok], c25[ok]
        row = {"ref": r.ref, "kind": r.kind, "group": s.loc[r.ref, "group"]}
        for name, (a, b) in TRANSITIONS.items():
            row[name] = float(np.mean(np.isin(c21, list(a)) & np.isin(c25, list(b))))
        rows.append(row)
    t = pd.DataFrame(rows)
    res = []
    for grp, sub in [("main", t), ("2024", t[t.group == "2024"]), ("2025 H1", t[t.group == "2025 H1"])]:
        site = sub[sub.kind == "site"].set_index("ref")
        ctrl = sub[sub.kind == "control"].groupby("ref")[list(TRANSITIONS)].mean()
        for name in TRANSITIONS:
            dif = (site[name] - ctrl[name]).dropna()
            se = dif.std(ddof=1) / np.sqrt(len(dif))
            res.append({"sample": grp, "transition": name, "sites": len(dif), "site_mean": site.loc[dif.index, name].mean(),
                        "control_mean": ctrl.loc[dif.index, name].mean(), "diff": dif.mean(), "se": se})
    r = pd.DataFrame(res)
    r.to_csv(OUT / "posthoc_transitions_ci.csv", index=False)
    pd.set_option("display.width", 200)
    print(r.assign(**{c: 100 * r[c] for c in ["site_mean", "control_mean", "diff", "se"]}).round(2).to_string(index=False))


if __name__ == "__main__":
    posthoc_transitions() if sys.argv[1:] == ["posthoc"] else main()
