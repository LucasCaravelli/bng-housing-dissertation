"""How much BNG is bought off site, and how local is off-site delivery? (parameter s)

Run from the Pipeline folder, after register.py, planning_panel.py, intensity_grid.py units and
intensity_score.py:
    python src/onsite_share.py

Part 1: lower bound on the share of BNG-liable permissions that use registered off-site units
        (developments in the register's allocation table / major + minor permissions granted),
        nationally and by planning unit, and its association with BNG intensity.
Part 2: where off-site units come from: same planning authority, a neighbouring one, or further;
        and distance from the development (postcode in the project name) to the gain site.
Specification, checks and reading rules: notes/onsite_share.md.
"""

import re
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm
from pyproj import Geod, Transformer
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from intensity_grid import LAD_FILE, NCOL, NROW, PARKS_FILE, PARK_CODES, RES, WORK as GRID_WORK, X0, Y1  # noqa: E402
from planning_panel import PS2_FILE, TO_2025, read_mhclg  # noqa: E402

BNG = config.PROCESSED_DIR / "bng"
OUT = config.PROCESSED_DIR / "onsite"
ONSPD_RAW = config.RAW_ROOT / "RawData-Housing" / "ONS_Postcode_Directory_(August_2026)_(Hosted_Table).csv"
WINDOWS = {"main 2024 Q3-2026 Q2": ("2024 Q3", "2026 Q2"),
           "2024 Q2-2026 Q2": ("2024 Q2", "2026 Q2"),
           "2025 Q1-2026 Q2": ("2025 Q1", "2026 Q2")}
GRANT_COLS = ["Total granted; major total (all)", "Total granted; minor total (all)"]
POSTCODE = r"\b([A-Z]{1,2}\d[A-Z\d]?)\s*(\d[A-Z]{2})\b"


# ---------------------------------------------------------------------------
# Names and units
# ---------------------------------------------------------------------------

def norm(name):
    s = str(name)
    if "â€" in s:                                     # UTF-8 text read as cp1252 (mojibake)
        s = s.encode("cp1252").decode("utf-8")
    s = s.lower().replace("&", "and").replace("’", "").replace("'", "")
    s = re.sub(r"\s+lpa$", "", s.strip())
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # a unitary authority listed under a different name ("Kingston upon Hull, City of")
    return {"hull city council": "kingston upon hull city of"}.get(s, s)


def unit_lookup():
    """Normalised name -> 2025 unit code: current unit names plus every name an authority has
    used in PS2 since 2015 (e.g. Carlisle, Ryedale), mapped through the merger table."""
    units = pd.read_csv(GRID_WORK / "units_50m.csv")
    look = {norm(n): c for n, c in zip(units["name"], units.code)}
    ps2 = read_mhclg(PS2_FILE)[["LPACD", "LPANM"]].drop_duplicates()
    for code, name in zip(ps2.LPACD, ps2.LPANM):
        code25 = TO_2025.get(code, code)
        if code25 in set(units.code):
            look.setdefault(norm(name), code25)
    return look, units


def map_allocating(names, look):
    rows = []
    for n in names:
        key = norm(n)
        if key in look:
            rows.append((n, look[key], "unit"))
        elif "development corporation" in key:
            rows.append((n, None, "development corporation"))
        else:
            rows.append((n, None, "county council"))
    return pd.DataFrame(rows, columns=["alloc_name", "alloc_code", "alloc_kind"])


def site_units(sites, units):
    """Planning unit containing each site point; nearest unit cell within 1 km off the coast."""
    raster = np.load(GRID_WORK / "units_50m.npy", mmap_mode="r")
    id2code = dict(zip(units.unit_id, units.code))
    codes, how = [], []
    for e, n in zip(sites.easting, sites.northing):
        r, c = int((Y1 - n) // RES), int((e - X0) // RES)
        uid = int(raster[r, c]) if 0 <= r < NROW and 0 <= c < NCOL else 0
        if uid:
            codes.append(id2code[uid]); how.append("inside")
            continue
        win = np.asarray(raster[max(r - 20, 0):r + 21, max(c - 20, 0):c + 21])
        rr, cc = np.nonzero(win)
        if len(rr):
            k = np.argmin((rr - min(r, 20)) ** 2 + (cc - min(c, 20)) ** 2)
            codes.append(id2code[int(win[rr[k], cc[k]])]); how.append("nearest within 1 km")
        else:
            codes.append(None); how.append("no unit")
    return codes, how


def neighbours(units):
    """Pairs of units whose boundaries touch (councils with park land cut out, and parks),
    allowing a 50 m tolerance for the generalised boundaries."""
    lad = gpd.read_file(LAD_FILE, columns=["LAD25CD"]).rename(columns={"LAD25CD": "code"})
    lad = lad[lad.code.str.startswith("E")]
    pk = gpd.read_file(PARKS_FILE, columns=["name"])
    pk["code"] = pk["name"].map(PARK_CODES)
    union = pk.geometry.union_all()
    lad["geometry"] = lad.geometry.difference(union)
    g = pd.concat([lad[["code", "geometry"]], pk[["code", "geometry"]]], ignore_index=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs=lad.crs).dissolve("code").reset_index()
    buf = g.assign(geometry=g.buffer(50))
    pairs = gpd.sjoin(buf, buf, predicate="intersects")
    pairs = pairs[pairs.code_left != pairs.code_right]
    return set(zip(pairs.code_left, pairs.code_right))


# ---------------------------------------------------------------------------
# Part 1
# ---------------------------------------------------------------------------

def part1(alloc_dev, units):
    ps2 = read_mhclg(PS2_FILE)[["LPACD", "Quarter"] + GRANT_COLS]
    for c in GRANT_COLS:
        ps2[c] = pd.to_numeric(ps2[c], errors="coerce")
    ps2["perm"] = ps2[GRANT_COLS].sum(axis=1, min_count=2)
    ps2["code"] = ps2.LPACD.map(TO_2025).fillna(ps2.LPACD)
    n_off = alloc_dev.developerReference.nunique()
    rows = []
    for label, (a, b) in WINDOWS.items():
        n_perm = ps2.loc[ps2.Quarter.between(a, b), "perm"].sum()
        rows.append({"window": label, "N_off_developments": n_off, "N_perm_major_minor": int(n_perm),
                     "o_low": n_off / n_perm, "max_share_wholly_on_site": 1 - n_off / n_perm})
    nat = pd.DataFrame(rows)

    # per unit, main window, main sample
    a, b = WINDOWS["main 2024 Q3-2026 Q2"]
    perm_j = ps2[ps2.Quarter.between(a, b)].groupby("code").perm.sum()
    off_j = alloc_dev[alloc_dev.alloc_kind == "unit"].groupby("alloc_code").developerReference.nunique()
    r = pd.read_csv(config.PROCESSED_DIR / "intensity" / "intensity_lpa2025.csv")[["code", "intensity", "main_sample"]]
    j = r[r.main_sample].assign(perm=lambda d: d.code.map(perm_j), off=lambda d: d.code.map(off_j).fillna(0))
    j = j[j.perm > 0]
    j["o_low"] = j.off / j.perm
    rho, p_rho = spearmanr(j.intensity, j.o_low)
    X = sm.add_constant((j.intensity - j.intensity.mean()) / j.intensity.std())
    w = sm.WLS(j.o_low, X, weights=j.perm).fit(cov_type="HC1")
    assoc = {"councils": len(j), "spearman_rho": rho, "spearman_p": p_rho,
             "wls_beta_per_sd": w.params.iloc[1], "wls_se": w.bse.iloc[1], "wls_p": w.pvalues.iloc[1],
             "o_low_median": j.o_low.median(), "o_low_p10": j.o_low.quantile(.1), "o_low_p90": j.o_low.quantile(.9)}
    return nat, j, assoc


# ---------------------------------------------------------------------------
# Part 2
# ---------------------------------------------------------------------------

def part2(alloc, sites, units):
    s = sites[(sites.status == "Registered") & sites.easting.notna()].copy()
    s["site_code"], s["site_how"] = site_units(s, units)
    a = alloc.merge(s[["base_ref", "easting", "northing", "site_code", "site_how"]], on="base_ref", how="left")
    a["units_total"] = a[["areaUnits", "hedgerowUnits", "watercoursesUnits"]].fillna(0).sum(axis=1)
    nb = neighbours(units)
    def cat(r):
        if r.alloc_kind != "unit":
            return r.alloc_kind
        if pd.isna(r.site_code):
            return "site not located"
        if r.alloc_code == r.site_code:
            return "same authority"
        return "neighbouring authority" if (r.alloc_code, r.site_code) in nb else "further"
    a["where"] = a.apply(cat, axis=1)

    # distance from the development postcode (in the project name) to the gain site
    m = a.projectName.fillna("").str.upper().str.extract(POSTCODE)
    a["dev_pc"] = (m[0] + " " + m[1]).where(m[0].notna())
    pc = pd.read_parquet(config.PROCESSED_DIR / "housing" / "onspd_england.parquet", columns=["pcds", "easting", "northing"])
    a = a.merge(pc.rename(columns={"pcds": "dev_pc", "easting": "dev_e", "northing": "dev_n"}), on="dev_pc", how="left")
    raster = np.load(GRID_WORK / "units_50m.npy", mmap_mode="r")
    id2code = dict(zip(units.unit_id, units.code))
    has = a.dev_e.notna()
    rr = ((Y1 - a.loc[has, "dev_n"]) // RES).astype(int).to_numpy()
    cc = ((a.loc[has, "dev_e"] - X0) // RES).astype(int).to_numpy()
    a.loc[has, "dev_code"] = [id2code.get(int(raster[r, c])) for r, c in zip(rr, cc)]
    a["pc_in_alloc_unit"] = has & (a.dev_code == a.alloc_code)
    a["dist_km"] = np.hypot(a.dev_e - a.easting, a.dev_n - a.northing) / 1000

    # S4: geodesic check from latitude/longitude
    sub = a[a.dist_km.notna()]
    ll = pd.read_csv(ONSPD_RAW, usecols=["pcds", "lat", "long"], dtype={"pcds": str}).set_index("pcds")
    tf = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)
    slon, slat = tf.transform(sub.easting.to_numpy(), sub.northing.to_numpy())
    dlat, dlon = ll.loc[sub.dev_pc, "lat"].to_numpy(), ll.loc[sub.dev_pc, "long"].to_numpy()
    geo = Geod(ellps="WGS84").inv(dlon, dlat, slon, slat)[2] / 1000
    far = sub.dist_km > 1
    rel = np.abs(geo[far.to_numpy()] - sub.dist_km[far]) / sub.dist_km[far]
    print(f"S4 distance, grid vs geodesic (pairs > 1 km): median |rel diff| {np.median(rel):.4f}, max {rel.max():.4f}")
    return a


def shares(a, weight):
    w = a[weight] if weight else pd.Series(1.0, index=a.index)
    t = w.groupby(a["where"]).sum()
    located = t.drop(["county council", "development corporation", "site not located"], errors="ignore")
    return (100 * t / t.sum()).round(1), (100 * located / located.sum()).round(1)


def distance_summary(d, weight):
    x = d.dist_km.to_numpy()
    w = d[weight].to_numpy() if weight else np.ones(len(d))
    o = np.argsort(x)
    cw = np.cumsum(w[o]) / w.sum()
    q = lambda p: x[o][np.searchsorted(cw, p)]  # noqa: E731
    return {"n": len(d), "median_km": q(0.5), "p25_km": q(0.25), "p75_km": q(0.75),
            **{f"within_{k}km_%": 100 * w[x <= k].sum() / w.sum() for k in (5, 10, 20)}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    alloc = pd.read_csv(BNG / "register_allocations_2026-11-06.csv")
    sites = pd.read_csv(BNG / "register_sites_2026-11-06.csv")
    assert len(alloc) == 3437 and alloc.developerReference.nunique() == 2977, "S1 failed"
    look, units = unit_lookup()
    names = map_allocating(alloc.localPlanningAuthority.drop_duplicates(), look)
    alloc = alloc.merge(names, left_on="localPlanningAuthority", right_on="alloc_name", how="left")
    non_exact = names[(names.alloc_kind == "unit") & ~names.alloc_name.str.replace(r"\s+LPA$", "", regex=True)
                      .isin(set(units["name"]))]
    print(f"S1 allocation rows {len(alloc)}, developments {alloc.developerReference.nunique()}")
    print(f"S2 authorities: {len(names)}; mapped to units {int((names.alloc_kind == 'unit').sum())} "
          f"(non-exact: {dict(zip(non_exact.alloc_name, non_exact.alloc_code))}); "
          f"county councils {sorted(names.loc[names.alloc_kind == 'county council', 'alloc_name'])}; "
          f"corporations {sorted(names.loc[names.alloc_kind == 'development corporation', 'alloc_name'])}")

    nat, j, assoc = part1(alloc.drop_duplicates("developerReference"), units)
    print("\nPart 1: lower bound on off-site use (developments with registered off-site units / "
          "major + minor permissions)\n" + nat.round(4).to_string(index=False))
    print("by council (main sample, main window): " + ", ".join(f"{k} {v:.4g}" for k, v in assoc.items()))

    a = part2(alloc, sites, units)
    print(f"S3 gain sites: {a.drop_duplicates('base_ref').site_how.value_counts().to_dict()}")
    for weight, lab in [(None, "allocation rows"), ("units_total", "biodiversity units")]:
        allc, located = shares(a, weight)
        print(f"\nPart 2, where off-site units come from, weighted by {lab}:")
        print("  all rows (%):", allc.to_dict())
        print("  authorities located (%):", located.to_dict())
    d_all = a[a.dist_km.notna()]
    d_ok = a[a.dist_km.notna() & a.pc_in_alloc_unit]
    print(f"\nS5 postcodes found {len(d_all)}; inside the allocating unit {len(d_ok)} ({len(d_ok) / len(d_all):.0%})")
    rows = []
    for lab, d in [("postcode inside allocating unit (main)", d_ok), ("all postcodes", d_all)]:
        for weight, wl in [(None, "rows"), ("units_total", "units")]:
            rows.append({"sample": lab, "weight": wl, **distance_summary(d, weight)})
    dist = pd.DataFrame(rows).round(1)
    print("Part 2, distance development -> gain site:\n" + dist.to_string(index=False))

    nat.to_csv(OUT / "part1_national.csv", index=False)
    j.to_csv(OUT / "part1_by_council.csv", index=False)
    pd.DataFrame([assoc]).to_csv(OUT / "part1_intensity_association.csv", index=False)
    a.drop(columns=["projectName"]).to_csv(OUT / "part2_allocations.csv", index=False)
    dist.to_csv(OUT / "part2_distance.csv", index=False)


if __name__ == "__main__":
    main()
