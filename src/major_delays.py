"""Did BNG delay decisions on major housing sites? Confirmatory test (notes/major_delays.md).

Run from the Pipeline folder:
    python src/major_delays.py

D1 [main] share of decisions not made in time (13 weeks for majors, 8 for householder, or the
   agreed extension); triple difference, major dwellings vs BNG-exempt householder.
D2 share of decisions with an extension that miss the agreed date; D3 average weeks to decision
   for decisions without an extension (PS2 time bands, midpoints).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
import supply_mechanisms as SM  # noqa: E402
from intensity_robustness import fit_hand  # noqa: E402
from planning_panel import PS2_FILE, TO_2025, read_mhclg  # noqa: E402

OUT = config.PROCESSED_DIR / "major_delays"
TYPES = {"major": "major dwellings", "minor": "minor dwellings", "hh": "(other) householder developments"}
BANDS = [("within 8 weeks", 4.0), ("within 8 to 13 weeks", 10.5), ("within 13 to 16 weeks", 14.5),
         ("within 16 to 26 weeks", 21.0), ("within 26 to 52 weeks", 39.0), ("beyond 52 weeks", 60.0)]


def extract():
    """Extra PS2 columns, aggregated to 2025 council units exactly as planning_panel.py does."""
    raw = read_mhclg(PS2_FILE)
    cols = {}
    for t, lab in TYPES.items():
        cols[f"Total decisions; {lab} (all)"] = f"all_{t}"
        cols[f"Total decisions; {lab} (PAs only)"] = f"pax_{t}"
        cols[f"Total decisions in time; {lab} (PAs only)"] = f"pain_{t}"
        cols[f"Total decided within maximum time; {lab} (excluding PAs)"] = f"inmax_{t}"
        for k, (band, _) in enumerate(BANDS):
            cols[f"Total decided {band}; {lab} (excluding PAs)"] = f"b{k}_{t}"
    missing = [c for c in cols if c not in raw.columns]
    assert not missing, missing
    p = raw[~raw.LPACD.str.startswith("E51")][["LPACD", "Quarter"] + list(cols)].rename(columns=cols)
    vals = list(cols.values())
    p[vals] = p[vals].apply(pd.to_numeric, errors="coerce")
    p["code"] = p.LPACD.map(TO_2025).fillna(p.LPACD)
    g = p.groupby(["code", "Quarter"])
    loose = g[vals].sum(min_count=1)
    complete = g[vals].count().eq(g.size(), axis=0)
    out = loose.where(complete).reset_index()                 # missing if any predecessor missing
    # Deviation (data, recorded before estimating): the published "within maximum time" column
    # is empty (zeros, 2018 Q1-2020 Q3 only), so decisions within the statutory period are
    # rebuilt from the time bands: 13 weeks for majors (<8 + 8-13), 8 weeks for minors and householder.
    statutory = {"major": ["b0", "b1"], "minor": ["b0"], "hh": ["b0"]}
    for t, bands in statutory.items():
        out[f"inmax_{t}"] = sum(out[f"{b}_{t}"] for b in bands)
    return out


def stack(d, types):
    parts = []
    for t in types:
        x = d[["code", "Quarter", "I", "post", "e", "nn"]].copy()
        x["type"] = t
        dec, pa = d[f"all_{t}"], d[f"pax_{t}"]
        nonpa = dec - pa
        x["dec"], x["pa"], x["nonpa"] = dec, pa, nonpa
        x["late"] = 1 - (d[f"inmax_{t}"] + d[f"pain_{t}"]) / dec.where(dec > 0)
        x["pa_late"] = 1 - d[f"pain_{t}"] / pa.where(pa > 0)
        bands = d[[f"b{k}_{t}" for k in range(len(BANDS))]]
        x["weeks"] = (bands.to_numpy() @ np.array([m for _, m in BANDS])) / bands.sum(axis=1).where(bands.sum(axis=1) > 0)
        x["band_total"] = bands.sum(axis=1)
        parts.append(x)
    s = pd.concat(parts, ignore_index=True)
    s["treat_type"] = (s.type == types[0]).astype(int)
    s["IxP"] = s.I * s.post
    s["IxPxT"] = s.IxP * s.treat_type
    return s


def verify(d, s):
    # V1 data step: totals equal the panel's
    for t, col in [("major", "dec_major"), ("hh", "dec_hh"), ("minor", "dec_minor")]:
        both = d[[f"all_{t}", col]].dropna()
        assert (both[f"all_{t}"] == both[col]).all(), t
        pas = d[[f"pax_{t}", f"pa_{t}"]].dropna()
        assert (pas[f"pax_{t}"] == pas[f"pa_{t}"]).all(), t
    # time bands add up to decisions without an extension (reported, not asserted: MHCLG rounding)
    x = s[s.type == "major"]
    gap = (x.band_total - x.nonpa).abs().sum() / x.nonpa.sum()
    # V2 hand FWL route for the main beta (weighted)
    y = s.dropna(subset=["late"])
    m0 = pf.feols(f"late ~ IxPxT | {SM.DDD_FE}", data=y, weights="dec", vcov={"CRV1": "code"},
                  ssc=pf.ssc(k_adj=False), fixef_rm="none")
    b_h, se_h = fit_hand(y, "late", "dec", ["code^Quarter", "code^type", "type^Quarter"], ["IxPxT"], k=1)
    assert abs(b_h - float(m0.coef()["IxPxT"])) < 1e-8 and abs(se_h - float(m0.se()["IxPxT"])) < 1e-8
    # V3 injected effect
    b0 = float(pf.feols(f"late ~ IxPxT | {SM.DDD_FE}", data=y, weights="dec").coef()["IxPxT"])
    b1 = float(pf.feols(f"late ~ IxPxT | {SM.DDD_FE}", data=y.assign(late=y.late + 0.05 * y.IxPxT),
                        weights="dec").coef()["IxPxT"])
    assert abs((b1 - b0) - 0.05) < 1e-8
    return {"V1": "totals equal", "band gap (share of non-extension decisions)": round(gap, 5),
            "V2 beta hand": b_h, "V3": round(b1 - b0, 10)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = SM.base_panel().merge(extract(), on=["code", "Quarter"], how="left", validate="one_to_one")
    s = stack(d, ["major", "hh"])
    print(f"councils {d.code.nunique()}, quarters {d.Quarter.nunique()}")
    print("verification:", verify(d, s))
    nat = d.assign(yr=d.Quarter.str[:4]).groupby("yr")[["all_major", "inmax_major", "pain_major", "all_hh",
                                                        "inmax_hh", "pain_hh"]].sum()
    print("late share by year, majors / householder (main sample):\n" + pd.DataFrame({
        "major": 1 - (nat.inmax_major + nat.pain_major) / nat.all_major,
        "hh": 1 - (nat.inmax_hh + nat.pain_hh) / nat.all_hh}).round(3).T.to_string())

    r, _ = SM.ddd(s, "late", "dec")
    es, p_pre = SM.event_study(s, "late", "dec")
    pl = SM.placebo(s, "late", "dec")
    nn = SM.ddd(s[s.nn == 0], "late", "dec")[0]
    main_row = {"test": "D1 late share, major vs householder (DDD)", **r, "pretrend_p": p_pre,
                "placebo_beta": pl["beta"], "placebo_se": pl["se"], "placebo_p": pl["p"],
                "drop_nn_beta": nn["beta"], "drop_nn_se": nn["se"]}
    sm = stack(d, ["major", "minor", "hh"])
    sep = []
    for t, y, w in [("major", "late", "dec"), ("minor", "late", "dec"), ("hh", "late", "dec"),
                    ("major", "pa_late", "pa"), ("major", "weeks", "band_total"), ("hh", "weeks", "band_total")]:
        sep.append({"type": t, "outcome": y, **SM.did(sm, t, y, w)})
    sep = pd.DataFrame(sep)
    pd.DataFrame([main_row]).to_csv(OUT / "ddd_main.csv", index=False)
    es.to_csv(OUT / "event_study.csv", index=False)
    sep.to_csv(OUT / "separate_dids.csv", index=False)
    pd.set_option("display.width", 250)
    print("\nmain:\n" + pd.Series(main_row).to_string())
    print("\nevent study:\n" + es.round(4).to_string(index=False))
    print("\nseparate DiDs:\n" + sep.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
