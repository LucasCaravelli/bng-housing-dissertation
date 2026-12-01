"""Intensity DiD with Green Belt controls (December 2024 NPPF "grey belt" confounder).

Run from the Pipeline folder, after the intensity rasters, intensity_score.py and
intensity_robustness.py's inputs exist:
    python src/greenbelt_controls.py

1. Green Belt rasterised on the 50 m grid; per council: share of land in Green Belt
   (GB_share) and share of the developable 0-500 m fringe zone in Green Belt (GB_fringe).
2. The baseline intensity DiD re-estimated with Green Belt x post-NPPF / x quarter controls.
Specification and reading rule: notes/greenbelt_controls.md.
"""

import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyfixest as pf
from rasterio.features import rasterize

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from intensity_grid import CROSSWALK, NCOL, NROW, RES, TRANSFORM, WORK as GRID_WORK, cell_area_ha  # noqa: E402
from intensity_robustness import DROP_QUARTERS, FE, OUTCOMES, fit_hand, load, standardise  # noqa: E402
from intensity_score import rings, settlements  # noqa: E402

GB_FILE = config.RAW_ROOT / "RawData-Planning" / "2026-11-06_GreenBelt" / "green-belt.geojson"
OUT = config.PROCESSED_DIR / "intensity"
POST_NPPF = "2025 Q1"


# ---------------------------------------------------------------------------
# Green Belt exposure per council
# ---------------------------------------------------------------------------

def greenbelt_shares():
    gb = gpd.read_file(GB_FILE).to_crs(27700)
    union = gb.geometry.union_all()
    gb_r = rasterize([(union, 1)], out_shape=(NROW, NCOL), transform=TRANSFORM, dtype=np.uint8)
    raster_ha, poly_ha = cell_area_ha(gb_r.sum()), union.area / 10_000
    print(f"Green Belt: {len(gb)} polygons; area raster {raster_ha:,.0f} ha vs polygon {poly_ha:,.0f} ha "
          f"(ratio {raster_ha / poly_ha:.4f})")
    assert abs(raster_ha / poly_ha - 1) < 0.01, "Green Belt area check failed"

    units = np.load(GRID_WORK / "units_50m.npy")
    n_units = int(units.max())
    total = np.bincount(units.ravel(), minlength=n_units + 1)
    in_gb = np.bincount(units.ravel(), weights=gb_r.ravel(), minlength=n_units + 1)

    # developable 0-500 m settlement fringe zone (the intensity zone)
    codes = json.loads((GRID_WORK / "habitat_classes.json").read_text())
    cls = np.load(GRID_WORK / "habitat_50m.npy")
    settle, _ = settlements(cls == codes["Built-up Areas and Gardens"], 40)
    ring = rings(settle)
    del settle
    xw = pd.read_csv(CROSSWALK)
    dev = np.zeros(256, dtype=bool)
    dev[[codes[c] for c in xw.le_class[xw.developable == 1]]] = True
    zone = (np.isin(ring, [1, 2]) & dev[cls]).astype(np.uint8)
    del ring, cls
    zone_n = np.bincount(units.ravel(), weights=zone.ravel(), minlength=n_units + 1)
    zone_gb = np.bincount(units.ravel(), weights=(zone & gb_r).ravel(), minlength=n_units + 1)

    u = pd.read_csv(GRID_WORK / "units_50m.csv")[["unit_id", "code", "name"]]
    u["GB_share"] = in_gb[u.unit_id] / total[u.unit_id]
    u["GB_fringe"] = zone_gb[u.unit_id] / np.maximum(zone_n[u.unit_id], 1)
    return u


# ---------------------------------------------------------------------------
# Estimation
# ---------------------------------------------------------------------------

def quarter_terms(d, var, prefix):
    names = []
    for i, q in enumerate(sorted(d.Quarter.unique())[1:]):
        d[f"{prefix}{i}"] = d[var] * (d.Quarter == q)
        names.append(f"{prefix}{i}")
    return names


def estimate(d, y, w, fe="lpa+quarter", control=None):
    d = d.dropna(subset=[y, "intensity"]).copy()
    d["I"] = standardise(d, "intensity")
    d["IxP"] = d.I * d.post
    extra = []
    if control == "gb_postnppf":
        d["gbP"] = d.GB_share * (d.Quarter >= POST_NPPF)
        extra = ["gbP"]
    elif control == "gb_quarter":
        extra = quarter_terms(d, "GB_share", "gq")
    elif control == "gbf_quarter":
        extra = quarter_terms(d, "GB_fringe", "gfq")
    fe_cols = FE[fe]
    m = pf.feols(f"{y} ~ {' + '.join(['IxP'] + extra)} | {' + '.join(fe_cols)}", data=d, weights=w,
                 vcov={"CRV1": "code"}, ssc=pf.ssc(k_fixef="nonnested"))
    b_hand, _ = fit_hand(d, y, w, fe_cols, ["IxP"] + extra, k=1)
    b = float(m.coef()["IxP"])
    assert abs(b - b_hand) < 1e-8, f"hand route disagrees: {b} vs {b_hand}"
    out = {"beta": b, "se": float(m.se()["IxP"]), "p": float(m.pvalue()["IxP"]),
           "n_lpa": d.code.nunique(), "n_obs": len(d)}
    if control == "gb_postnppf":
        out["gb_postnppf_coef"], out["gb_postnppf_se"] = float(m.coef()["gbP"]), float(m.se()["gbP"])
    return out


def main():
    u = greenbelt_shares()
    OUT.mkdir(parents=True, exist_ok=True)
    u.to_csv(OUT / "greenbelt_lpa2025.csv", index=False)

    p = load()
    p = p.merge(u[["code", "GB_share", "GB_fringe"]], on="code", how="left", validate="many_to_one")
    main_s = p[p.main_sample & ~p.Quarter.isin(DROP_QUARTERS)]
    lpa = main_s.drop_duplicates("code")
    print(f"\nmain sample: {len(lpa)} councils; with any Green Belt {int((lpa.GB_share > 0).sum())}; "
          f"GB_share >= 10%: {int((lpa.GB_share >= 0.10).sum())}")
    print(f"correlation with intensity: GB_share {lpa.intensity.corr(lpa.GB_share):+.3f}; "
          f"GB_fringe {lpa.intensity.corr(lpa.GB_fringe):+.3f}")

    specs = [("G0 baseline", main_s, "lpa+quarter", None),
             ("G1 + GB_share x PostNPPF", main_s, "lpa+quarter", "gb_postnppf"),
             ("G2 + GB_share x quarter", main_s, "lpa+quarter", "gb_quarter"),
             ("G3 region x quarter + GB_share x quarter", main_s, "region_quarter", "gb_quarter"),
             ("G4 + GB_fringe x quarter", main_s, "lpa+quarter", "gbf_quarter"),
             ("G5 drop councils with GB_share >= 10%", main_s[main_s.GB_share < 0.10], "lpa+quarter", None)]
    rows = []
    for label, d, fe, ctrl in specs:
        for y, outcome, w in OUTCOMES:
            rows.append({"spec": label, "outcome": outcome, **estimate(d, y, w, fe, ctrl)})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "greenbelt_controls.csv", index=False)

    base = t[t.spec.str.startswith("G0")].set_index("outcome")
    t["shift_in_baseline_se"] = [(r.beta - base.loc[r.outcome, "beta"]) / base.loc[r.outcome, "se"]
                                 for r in t.itertuples()]
    pd.set_option("display.width", 220)
    cell = [f"{b:+.4f} ({s:.4f}) p={pv:.2f} [{sh:+.2f} SE]" for b, s, pv, sh in
            zip(t.beta, t.se, t.p, t.shift_in_baseline_se)]
    print("\nbeta per SD of intensity x Post (shift vs baseline, in baseline SEs):")
    print(t.assign(cell=cell).pivot(index="spec", columns="outcome", values="cell")
          .reindex([s[0] for s in specs]).to_string())
    g1 = t[t.spec.str.startswith("G1")][["outcome", "gb_postnppf_coef", "gb_postnppf_se"]]
    print("\nG1 coefficient on GB_share x PostNPPF (descriptive):\n" + g1.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
