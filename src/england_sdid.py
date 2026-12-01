"""Within-England synthetic DiD: top-tercile intensity councils vs bottom-tercile donors.

Run from the Pipeline folder, after the planning panel, intensity score and greenbelt_controls.py:
    python src/england_sdid.py

Reuses the SDID estimator verified in src/sdid.py (exact-optimum weights, jackknife SE).
Specification and reading rules: notes/england_sdid.md.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from intensity_robustness import DROP_QUARTERS, OUTCOMES, POST_START, load  # noqa: E402
from sdid import sdid, tau_from, verify  # noqa: E402

OUT = config.PROCESSED_DIR / "intensity"
N_PLACEBO = 200


def panel(d, y, treated, donors, quarters):
    """Councils x quarters, donors first. Councils with any undefined value are dropped."""
    m = d[d.Quarter.isin(quarters)].pivot(index="code", columns="Quarter", values=y)[quarters]
    m = m.loc[[c for c in m.index if c in treated or c in donors]]
    complete = m.notna().all(axis=1)
    dropped = int((~complete).sum())
    m = m[complete]
    is_donor = m.index.isin(donors)
    m = pd.concat([m[is_donor], m[~is_donor]])
    return m, int(is_donor.sum()), dropped


def placebo_se(Y, n_co, T0, n_treated, rng):
    """Algorithm 4: give the treatment to random donors (same number as the treated)."""
    donors = Y[:n_co]
    taus = []
    for _ in range(N_PLACEBO):
        perm = rng.permutation(n_co)
        fake = np.vstack([donors[perm[n_treated:]], donors[perm[:n_treated]]])
        taus.append(sdid(fake, n_co - n_treated, T0, jackknife=False)["tau"])
    return float(np.std(taus, ddof=1))


def run(label, d, y, treated, donors, pre, post, placebo=False, rng=None):
    m, n_co, dropped = panel(d, y, treated, donors, pre + post)
    r = sdid(m.values, n_co, len(pre))
    row = {"spec": label, "outcome": y, "tau": r["tau"], "se_jackknife": r["se"], "tau_did": r["tau_did"],
           "rmse_sdid": r["rmse_sdid"], "rmse_did": r["rmse_did"],
           "rmse_reduction_%": 100 * (1 - r["rmse_sdid"] / r["rmse_did"]), "eff_donors": r["eff_donors"],
           "n_treated": len(m) - n_co, "n_donors": n_co, "dropped_incomplete": dropped}
    if placebo:
        row["se_placebo"] = placebo_se(m.values, n_co, len(pre), len(m) - n_co, rng)
    return row, r, m, n_co


def main():
    p = load()
    gb = pd.read_csv(OUT / "greenbelt_lpa2025.csv")[["code", "GB_share"]]
    p = p.merge(gb, on="code", how="left")
    d = p[p.main_sample & ~p.Quarter.isin(DROP_QUARTERS)]
    per = d.drop_duplicates("code").set_index("code")
    terc = pd.qcut(per.intensity, 3, labels=False)
    top, bottom, middle = set(terc[terc == 2].index), set(terc[terc == 0].index), set(terc[terc == 1].index)
    print(f"terciles: top {len(top)} (intensity {per.intensity[list(top)].min():.2f}-{per.intensity[list(top)].max():.2f}), "
          f"bottom {len(bottom)} ({per.intensity[list(bottom)].min():.2f}-{per.intensity[list(bottom)].max():.2f})")
    quarters = sorted(d.Quarter.unique())
    pre = [q for q in quarters if q < DROP_QUARTERS[0]]
    post = [q for q in quarters if q >= POST_START]
    fake_pre, fake_post = [q for q in pre if q < "2021 Q1"], [q for q in pre if q >= "2021 Q1"]
    low_gb = set(per[per.GB_share < 0.10].index)
    rng = np.random.default_rng(config.SEED)

    rows, fits = [], {}
    for y, outcome, _ in OUTCOMES:
        row, r, m, n_co = run("1 main: top vs bottom tercile", d, y, top, bottom, pre, post)
        rows.append(row)
        fits[y] = (r, m, n_co)
        rows.append(run("2 placebo in time (fake post 2021 Q1-2023 Q3)", d[d.Quarter.isin(pre)], y, top, bottom,
                        fake_pre, fake_post)[0])
        rows.append(run("3 donors = bottom two terciles", d, y, top, bottom | middle, pre, post,
                        placebo=True, rng=rng)[0])
        rows.append(run("4 drop councils with GB_share >= 10%", d, y, top & low_gb, bottom & low_gb, pre, post)[0])
    t = pd.DataFrame(rows)

    print("\nVerification, dwelling decisions (main):")
    r, m, n_co = fits["ly"]
    verify(m.values, n_co, len(pre), r)

    # treated-minus-synthetic gap by quarter (after level matching), for the figure
    gaps = []
    for y, (r, m, n_co) in fits.items():
        Y, T0 = m.values, len(pre)
        tr = Y[n_co:].mean(0)
        for name, w in [("sdid", r["omega"]), ("did", np.full(n_co, 1 / n_co))]:
            syn = w @ Y[:n_co]
            gap = tr - syn
            gap = gap - (gap[:T0] @ r["lambda"] if name == "sdid" else gap[:T0].mean())
            gaps += [{"outcome": y, "method": name, "quarter": q, "gap": g} for q, g in zip(m.columns, gap)]
    pd.DataFrame(gaps).to_csv(OUT / "england_sdid_gaps.csv", index=False)

    t.to_csv(OUT / "england_sdid.csv", index=False)
    pd.set_option("display.width", 230)
    cols = ["spec", "outcome", "tau", "se_jackknife", "se_placebo", "tau_did", "rmse_sdid", "rmse_did",
            "rmse_reduction_%", "eff_donors", "n_treated", "n_donors", "dropped_incomplete"]
    print("\n" + t.reindex(columns=cols).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
