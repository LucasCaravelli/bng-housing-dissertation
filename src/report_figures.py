"""Figures for the written report, in the style of Rampling et al. (2024, Conservation Biology).

Run from the Pipeline folder, after the analysis scripts:
    python src/report_figures.py            # all
    python src/report_figures.py fig_r1_summary_forest

Every estimate is read from saved results; nothing is re-estimated here except the bootstrap bands
for the descriptive trends (fig_r4) and the median distance (fig_r6), seeded with config.SEED.
Outputs: output/figures/fig_r*.png and .pdf
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from figures import (DARKBLUE, LIGHTBLUE, PAPER, PROC, SET1, demand_sites, england_lads,  # noqa: E402
                     map_axes, panel_label, parks, save)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

G = PROC / "gainsites"
TAG = "2026-11-06_sites"
BLUES = ["#EFF3FF", "#C6DBEF", "#9ECAE1", "#6BAED6", "#3182BD", "#08519C"]   # ColorBrewer Blues


def _row(label, b, se=0.0, lo=None, hi=None, ok=True, colour=DARKBLUE):
    if lo is None:
        lo, hi = b - 1.96 * se, b + 1.96 * se
    return {"label": label, "b": 100 * b, "lo": 100 * lo, "hi": 100 * hi, "ok": ok, "colour": colour}


def _forest(ax, rows, xlabel, band=None):
    yy = np.arange(len(rows))[::-1]
    if band:
        ax.axvspan(-band, band, color="#F2F2F2", lw=0, zorder=0)
    for y, r in zip(yy, rows):
        if r["label"].startswith("§"):                     # section header
            continue
        ax.plot([r["lo"], r["hi"]], [y, y], color=r["colour"], lw=1.6, zorder=2)
        for x in (r["lo"], r["hi"]):
            ax.plot([x, x], [y - 0.15, y + 0.15], color=r["colour"], lw=1.6, zorder=2)
        ax.plot(r["b"], y, "o", ms=8, zorder=3, mec="black", mew=0.7,
                mfc=r["colour"] if r["ok"] else "white")
    ax.axvline(0, color="black", lw=0.9)
    ax.set_yticks(yy)
    ax.set_yticklabels([("–  " + r["label"].strip()) if r["label"].startswith("  ") else r["label"].lstrip("§")
                        for r in rows])
    for lab, r in zip(ax.get_yticklabels(), rows):
        if r["label"].startswith("§"):
            lab.set_fontweight("bold")
    ax.set_xlabel(xlabel)
    ax.grid(axis="y", visible=False)


# ---------------------------------------------------------------------------
# R1 Summary of the key estimates
# ---------------------------------------------------------------------------

def fig_r1_summary_forest():
    """All key estimates with 95% CIs. Filled = design passes its validity checks; hollow = fails one."""
    did = pd.read_csv(PROC / "intensity" / "did_baseline.csv").iloc[0]
    hd = pd.read_csv(PROC / "honestdid" / "sd_flci.csv").query("outcome == 'log(1+dwelling decisions)' and M == 0").iloc[0]
    sd = pd.read_csv(PROC / "intensity" / "england_sdid.csv").query("outcome == 'ly'").iloc[0]
    ddd = pd.read_csv(PROC / "dwelling_hh_ddd" / "ddd_results.csv").iloc[0]
    hd2 = pd.read_csv(PROC / "dwelling_hh_ddd" / "honest_sd.csv").query("M == 0").iloc[0]
    short = pd.read_csv(PROC / "dwelling_hh_ddd" / "short_post.csv").iloc[0]
    mm = pd.read_csv(PROC / "supply_mechanisms" / "ddd_results.csv").iloc[0]
    supply = [
        _row("§Plain intensity designs", 0),
        _row("Intensity DiD", did.beta, did.se_pilot_correction, ok=False, colour=SET1["grey"]),
        _row("  Bounded, linear pre-trend", hd.estimate, lo=hd.lb, hi=hd.ub, colour=SET1["grey"]),
        _row("Within-England synthetic DiD", sd.tau, sd.se_jackknife, ok=False, colour=SET1["grey"]),
        _row("§Within council and quarter", 0),
        _row("Dwellings vs householder", ddd.beta, ddd.se, colour=DARKBLUE),
        _row("  Bounded, linear pre-trend", hd2.estimate, lo=hd2.lb, hi=hd2.ub, colour=DARKBLUE),
        _row("  Sample ending 2024 Q4", short.beta, short.se, colour=DARKBLUE),
        _row("Minor vs major dwellings", mm.beta, mm.se, colour=SET1["orange"]),
    ]
    t1 = pd.read_csv(G / f"t1_ring_did_{TAG}.csv").iloc[0]
    t2 = pd.read_csv(G / f"t2_stacked_{TAG}.csv").iloc[0]
    t4 = pd.read_csv(G / f"t4_sdid_{TAG}.csv").iloc[0]
    t5 = pd.read_csv(G / f"t5_epc_{TAG}.csv").set_index("spec").iloc[1]
    rs_pre = pd.read_csv(G / f"repeat_sales_{TAG}.csv").set_index("check").loc["1 main"]
    rs = pd.read_csv(G / f"repeat_sales_posthoc_nodrift_{TAG}.csv").set_index("diag").loc["no drift: main"]
    mech = pd.read_csv(G / f"mechanisms_{TAG}.csv").query("split == 'S1' and group == 'large' and drift == False and version == 'main'").iloc[0]
    nb = pd.read_csv(PROC / "newbuild_ddd" / "event_study.csv").query("e == 1").iloc[0]
    nbp = pd.read_csv(PROC / "newbuild_ddd" / "results.csv").iloc[0]
    sdid_se = float(np.hypot(t4.se, t4.tau_sd_40_draws))
    demand = [
        _row("§Prices near gain sites (amenity)", 0),
        _row("Ring DiD, urban fringe", t1.beta, t1.se),
        _row("Stacked DiD, later sites as controls", t2.beta, t2.se),
        _row("Synthetic DiD (mean of 40 draws)", t4.tau_mean_40_draws, sdid_se),
        _row("With EPC housing controls", t5.beta, t5.se),
        _row("Repeat sales, pre-specified", rs_pre.beta, rs_pre.se, ok=False, colour=SET1["grey"]),
        _row("Repeat sales, preferred", rs.beta, rs.se),
        _row("  Large sites (20 ha or more)", mech.beta, mech.se),
        _row("§New-build premium (cost)", 0),
        _row("Post vs all pre-BNG years", nbp.beta, nbp.se, ok=False, colour=SET1["grey"]),
        _row("Post vs year before BNG", nb.beta, nb.se, colour=SET1["orange"]),
    ]
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(14, 6.2))
        _forest(axs[0], supply, "Effect on decisions per SD of BNG intensity (%, 95% CI)")
        panel_label(axs[0], "(a)")
        _forest(axs[1], demand, "Effect on house prices (%, 95% CI)", band=3)
        axs[1].text(0, 1.01, "shaded: ±3%", transform=axs[1].get_xaxis_transform(), ha="center", fontsize=10,
                    color="#555555")
        panel_label(axs[1], "(b)")
        fig.legend(handles=[Line2D([], [], marker="o", ls="", mfc=DARKBLUE, mec="black", label="Passes its validity checks"),
                            Line2D([], [], marker="o", ls="", mfc="white", mec="black",
                                   label="Fails a pre-trend or placebo check")],
                   loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.03))
        fig.tight_layout(rect=(0, 0.05, 1, 1), w_pad=4)
        save(fig, "fig_r1_summary_forest")


# ---------------------------------------------------------------------------
# R2 Study map
# ---------------------------------------------------------------------------

def fig_r2_study_map():
    """BNG intensity by council (main sample) and registered gain sites."""
    r = pd.read_csv(PROC / "intensity" / "intensity_lpa2025.csv")
    lad = england_lads().merge(r[["code", "intensity", "main_sample"]], on="code", how="left")
    pk = parks()
    s = demand_sites()
    main = r[r.main_sample.astype(bool)]
    bins = np.quantile(main.intensity, np.linspace(0, 1, 6))
    cmap, norm = ListedColormap(BLUES[1:6]), BoundaryNorm(bins, 5)
    with plt.rc_context(PAPER):
        fig, ax = plt.subplots(figsize=(11, 8.6))
        ms = lad.main_sample.fillna(False).astype(bool)
        lad[~ms].plot(ax=ax, color="#E0E0E0", edgecolor="#9E9E9E", linewidth=0.25, rasterized=True)
        lad[ms].plot(ax=ax, column="intensity", cmap=cmap, norm=norm, edgecolor="#7F7F7F", linewidth=0.25,
                     rasterized=True)
        pk.plot(ax=ax, color="#BDBDBD", edgecolor="#7F7F7F", linewidth=0.25, hatch="////", rasterized=True)
        ax.scatter(s.easting, s.northing, s=14, color=SET1["red"], edgecolor="black", linewidth=0.4, zorder=3)
        map_axes(ax)
        handles = [Patch(facecolor=BLUES[i + 1], edgecolor="#7F7F7F", label=f"{bins[i]:.2f} to {bins[i + 1]:.2f}")
                   for i in range(5)]
        handles += [Patch(facecolor="#E0E0E0", edgecolor="#9E9E9E", label="Urban and London (excluded)"),
                    Patch(facecolor="#BDBDBD", edgecolor="#7F7F7F", hatch="////", label="National parks (excluded)"),
                    Line2D([], [], marker="o", ls="", color=SET1["red"], mec="black", mew=0.4, ms=6,
                           label=f"Registered gain site ({len(s)})")]
        ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.0, 0.5), title="BNG intensity (quintiles)")
        save(fig, "fig_r2_study_map")


# ---------------------------------------------------------------------------
# R3 Policy timeline with national decisions
# ---------------------------------------------------------------------------

EVENTS = [("2022-03-16", "Nutrient neutrality\nextended"), ("2023-12-06", "Planning fee\nrise"),
          ("2024-02-12", "BNG: major\nsites"), ("2024-04-02", "BNG: small\nsites"),
          ("2024-12-12", "New NPPF and\nhousing targets"), ("2025-04-01", "Householder\nfee doubled")]


def fig_r3_timeline():
    """National dwelling and householder decisions (England, 2019 = 100), with policy dates."""
    p = pd.read_csv(PROC / "planning" / "panel_england_lpa2025_quarter.csv")
    p["dw"] = p.dec_major + p.dec_minor
    n = p.groupby("Quarter")[["dw", "dec_hh"]].sum()
    n.index = pd.PeriodIndex(n.index.str.replace(" ", ""), freq="Q").to_timestamp(how="start") + pd.Timedelta(days=45)
    base = n[n.index.year == 2019].mean()
    idx = 100 * n / base
    with plt.rc_context(PAPER):
        fig, ax = plt.subplots(figsize=(14, 5.2))
        ax.axvspan(pd.Timestamp("2023-10-01"), pd.Timestamp("2024-07-01"), color="#EEEEEE", lw=0, zorder=0)
        ax.plot(idx.index, idx.dw, "-o", ms=4, lw=2, color=SET1["orange"], mec="black", mew=0.4,
                label="Dwelling decisions (BNG-liable)")
        ax.plot(idx.index, idx.dec_hh, "-o", ms=4, lw=2, color=SET1["grey"], mec="black", mew=0.4,
                label="Householder decisions (exempt)")
        top = idx.max().max() + 6
        for i, (d, lab) in enumerate(EVENTS):
            x = pd.Timestamp(d)
            ax.axvline(x, color="black", lw=0.8, ls=(0, (3, 3)))
            ax.text(x, top + (6 if i % 2 else 0), str(i + 1), ha="center", va="center", fontsize=9.5,
                    fontweight="bold", bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec="black", lw=0.8))
        ax.set_ylim(idx.min().min() - 5, top + 12)
        key = "\n".join(f"{i + 1}  {lab.replace(chr(10), ' ')} ({pd.Timestamp(d):%b %Y})"
                         for i, (d, lab) in enumerate(EVENTS))
        ax.text(1.02, 0.5, key, transform=ax.transAxes, va="center", fontsize=10, linespacing=1.6)
        ax.set_ylabel("Decisions per quarter (2019 = 100)")
        ax.set_xlabel("Quarter (grey = transition quarters dropped from the designs)")
        ax.legend(loc="lower left")
        ax.grid(axis="x", visible=False)
        save(fig, "fig_r3_timeline")


# ---------------------------------------------------------------------------
# R4 Raw trends behind the main supply design
# ---------------------------------------------------------------------------

def fig_r4_raw_trends(reps=499):
    """Dwelling minus householder decisions (log of totals) for high vs low intensity terciles, relative to
    2022 Q4-2023 Q3; bands = 95% bootstrap over councils within tercile (seed config.SEED)."""
    p = pd.read_csv(PROC / "planning" / "panel_england_lpa2025_quarter.csv")
    r = pd.read_csv(PROC / "intensity" / "intensity_lpa2025.csv")
    r = r[r.main_sample.astype(bool)]
    r["terc"] = pd.qcut(r.intensity, 3, labels=["low", "mid", "high"])
    p = p.merge(r[["code", "terc"]], on="code")
    p = p[p.terc != "mid"]
    p["dw"] = p.dec_major + p.dec_minor
    quarters = sorted(p.Quarter.unique())
    ref = [q for q in quarters if "2022 Q4" <= q <= "2023 Q3"]
    rng = np.random.default_rng(config.SEED)

    def series(sub, draws=None):
        dw = sub.pivot(index="code", columns="Quarter", values="dw").fillna(0)[quarters].to_numpy()
        hh = sub.pivot(index="code", columns="Quarter", values="dec_hh").fillna(0)[quarters].to_numpy()
        if draws is None:
            w = np.ones((1, len(dw)))
        else:
            w = np.stack([np.bincount(rng.integers(0, len(dw), len(dw)), minlength=len(dw)) for _ in range(draws)])
        g = np.log(w @ dw) - np.log(w @ hh)
        g = pd.DataFrame(g).T.rolling(4).mean().T.to_numpy()      # trailing 4-quarter average (seasonality)
        rcols = [quarters.index(q) for q in ref]
        return 100 * (g - g[:, rcols].mean(axis=1, keepdims=True))

    out = {}
    for t in ("low", "high"):
        sub = p[p.terc == t]
        out[t] = (series(sub)[0], series(sub, reps))
    gap_pt = out["high"][0] - out["low"][0]
    gap_bs = out["high"][1] - out["low"][1]
    x = pd.PeriodIndex([q.replace(" ", "") for q in quarters], freq="Q").to_timestamp() + pd.Timedelta(days=45)
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13.5, 5.0))
        for ax in axs:
            ax.axvspan(pd.Timestamp("2023-10-01"), pd.Timestamp("2024-07-01"), color="#EEEEEE", lw=0, zorder=0)
            ax.axvline(pd.Timestamp("2024-02-12"), color="black", lw=0.8, ls=(0, (3, 3)))
            ax.axhline(0, color="black", lw=0.9)
            ax.grid(axis="x", visible=False)
        ax = axs[0]
        for t, c, lab in [("low", LIGHTBLUE, "Lowest third of intensity"), ("high", DARKBLUE, "Highest third")]:
            pt, bs = out[t]
            lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
            ax.fill_between(x, lo, hi, color=c if t == "high" else "#9DC3E6", alpha=0.35, lw=0)
            ax.plot(x, pt, "-o", ms=3.5, lw=1.8, color=c if t == "high" else "#6BAED6", mec="black", mew=0.3,
                    label=lab)
        ax.set_ylabel("Dwelling minus householder decisions\n(%, 4-quarter average, vs year to 2023 Q3)")
        ax.legend(loc="lower left")
        panel_label(ax, "(a)")
        ax = axs[1]
        lo, hi = np.percentile(gap_bs, [2.5, 97.5], axis=0)
        ax.fill_between(x, lo, hi, color=SET1["purple"], alpha=0.25, lw=0)
        ax.plot(x, gap_pt, "-o", ms=3.5, lw=1.8, color=SET1["purple"], mec="black", mew=0.3,
                label="Highest minus lowest third")
        ax.set_ylabel("Gap, high minus low intensity (%)")
        ax.legend(loc="lower left")
        panel_label(ax, "(b)")
        for ax in axs:
            ax.set_xlabel("Quarter (dashed: BNG for major sites; grey: transition)")
        fig.tight_layout(w_pad=3)
        save(fig, "fig_r4_raw_trends")


# ---------------------------------------------------------------------------
# R5 Repeat sales: estimates, placebos and splits
# ---------------------------------------------------------------------------

def fig_r5_repeat_sales():
    rs = pd.read_csv(G / f"repeat_sales_posthoc_nodrift_{TAG}.csv").set_index("diag")
    pl = pd.read_csv(G / f"repeat_sales_posthoc_placebos_{TAG}.csv").query("drift == False").set_index("diag")
    pre = pd.read_csv(G / f"repeat_sales_{TAG}.csv").set_index("check")
    me = pd.read_csv(G / f"mechanisms_{TAG}.csv").query("drift == False and version == 'main'").set_index(["split", "group"])
    wb = pd.read_csv(G / f"mechanisms_S2_wildboot_{TAG}.csv").iloc[0]
    rows = [
        _row("§Main estimate", 0),
        _row("Preferred (no ring trend)", rs.loc["no drift: main", "beta"], rs.loc["no drift: main", "se"]),
        _row("  Clustered by council", rs.loc["no drift: clustered by council", "beta"], rs.loc["no drift: clustered by council", "se"]),
        _row("  Works start as the date", rs.loc["no drift: works start as date", "beta"], rs.loc["no drift: works start as date", "se"]),
        _row("Pre-specified (with ring trend)", pre.loc["1 main", "beta"], pre.loc["1 main", "se"], ok=False, colour=SET1["grey"]),
        _row("§Placebos: fake registration date", 0),
        *[_row(f"  {k} quarters earlier", pl.loc[f"placebo g-{k}q", "beta"], pl.loc[f"placebo g-{k}q", "se"],
               colour=SET1["grey"]) for k in (4, 8, 12)],
        _row("§Where an amenity should show", 0),
        _row("Sites of 20 ha or more", me.loc[("S1", "large"), "beta"], me.loc[("S1", "large"), "se"], colour=SET1["green"]),
        _row("Sites under 20 ha", me.loc[("S1", "small"), "beta"], me.loc[("S1", "small"), "se"], colour=SET1["green"]),
        _row("Woodland, heath or wetland (wild bootstrap)", wb.beta, lo=wb.ci95_lo, hi=wb.ci95_hi, colour=SET1["green"]),
        _row("Grassland", me.loc[("S2", "grassland"), "beta"], me.loc[("S2", "grassland"), "se"], colour=SET1["green"]),
        *[_row(f"  Homes {a}-{b} m from the site", me.loc[("S5", f"b{a}"), "beta"], me.loc[("S5", f"b{a}"), "se"],
               colour=SET1["green"]) for a, b in ((0, 250), (250, 500), (500, 750), (750, 1000))],
    ]
    with plt.rc_context(PAPER):
        fig, ax = plt.subplots(figsize=(9.5, 8.0))
        _forest(ax, rows, "Price change of the same home within 1 km vs 2-4 km (%, 95% CI)", band=3)
        ax.text(0, 1.01, "shaded: ±3%", transform=ax.get_xaxis_transform(), ha="center", fontsize=10, color="#555555")
        fig.tight_layout()
        save(fig, "fig_r5_repeat_sales")


# ---------------------------------------------------------------------------
# R6 Distance from developments to the off-site units they buy
# ---------------------------------------------------------------------------

def fig_r6_offsite_distance(reps=999):
    a = pd.read_csv(PROC / "onsite" / "part2_allocations.csv")
    a = a[a.pc_in_alloc_unit.astype(str) == "True"].dropna(subset=["dist_km"])
    d = a.dist_km.to_numpy()
    rng = np.random.default_rng(config.SEED)
    meds = np.array([np.median(rng.choice(d, len(d))) for _ in range(reps)])
    med, lo, hi = np.median(d), *np.percentile(meds, [2.5, 97.5])
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
        ax = axs[0]
        bins = np.arange(0, 205, 10)
        ax.hist(np.clip(d, 0, 200), bins=bins, color=DARKBLUE, edgecolor="white")
        ax.set_xlabel("Distance from development to gain site (km; last bar = 200 km or more)")
        ax.set_ylabel("Allocations")
        ax.grid(axis="x", visible=False)
        panel_label(ax, "(a)")
        ax = axs[1]
        xs = np.sort(d)
        ax.plot(xs, 100 * np.arange(1, len(xs) + 1) / len(xs), color=DARKBLUE, lw=2)
        ax.axvspan(lo, hi, color=LIGHTBLUE, zorder=0)
        ax.axvline(med, color="black", lw=1)
        ax.text(med + 3, 8, f"median {med:.0f} km\n(95% CI {lo:.0f} to {hi:.0f})", fontsize=10)
        for k in (5, 10, 20):
            ax.axvline(k, color="#BBBBBB", lw=0.8, ls=(0, (2, 2)))
        ax.set_xscale("log")
        ax.set_xlim(1, max(xs.max(), 300))
        ax.set_xticks([1, 2, 5, 10, 20, 50, 100, 200, 500])
        ax.set_xticklabels(["1", "2", "5", "10", "20", "50", "100", "200", "500"])
        ax.minorticks_off()
        ax.set_xlabel("Distance (km, log scale; dashed: 5, 10, 20 km)")
        ax.set_ylabel("Cumulative share of allocations (%)")
        panel_label(ax, "(b)")
        fig.tight_layout(w_pad=3)
        save(fig, "fig_r6_offsite_distance")
    return len(d), med, lo, hi


ALL = [fig_r1_summary_forest, fig_r2_study_map, fig_r3_timeline, fig_r4_raw_trends, fig_r5_repeat_sales,
       fig_r6_offsite_distance]

if __name__ == "__main__":
    for f in ALL if len(sys.argv) == 1 else [globals()[n] for n in sys.argv[1:]]:
        out = f()
        if out:
            print(f.__name__, out)
