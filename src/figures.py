"""Figures for the report and the write-up (PNG for viewing, PDF for LaTeX).

Run from the Pipeline folder, after the design scripts:
    python src/figures.py

Every figure is drawn from saved results (data/processed/...) or the rebuilt inputs; no
estimate is computed here except the planning SDID trajectory (fig_s6), which re-fits the
weights from src/sdid.py.

Colours: the reference palette's first three categorical slots (blue, orange, aqua: validated
all-pairs for maps and scatters), its blue sequential ramp for magnitude, neutral greys for
context. Aqua is below 3:1 contrast on the surface, so every figure has a legend or labels.
Outputs: output/figures/<name>.png and .pdf
"""

import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.patches import Circle, Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

PROC = config.PROCESSED_DIR
FIG = config.REPO_ROOT / "output" / "figures"
GRID_WORK = config.WORK_ROOT / "intensity"
LAD_FILE = next((config.RAW_ROOT / "RawData-BNG").glob("LAD_MAY_2025_UK_BGC*.gpkg"))
PARKS_FILE = config.RAW_ROOT / "RawData-BNG" / "National_Parks_England.gpkg"

# palette (reference instance, light mode)
SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8984", "#e7e6e2"
NEUTRAL = "#f0efec"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.titlesize": 10, "axes.titlelocation": "left", "axes.titlecolor": INK,
    "legend.frameon": False, "lines.linewidth": 1.5,
})


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", dpi=200, bbox_inches="tight")
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", dpi=300)  # dpi for rasterised map layers
    plt.close(fig)
    print(f"  wrote {name}")


def note(fig, text, y=-0.02):
    fig.text(0.01, y, text, fontsize=7, color=INK2, va="top", wrap=True)


def england_lads():
    lad = gpd.read_file(LAD_FILE, columns=["LAD25CD", "LAD25NM"])
    return lad[lad.LAD25CD.str.startswith("E")].rename(columns={"LAD25CD": "code", "LAD25NM": "name"})


def parks():
    from intensity_grid import PARK_CODES
    p = gpd.read_file(PARKS_FILE, columns=["name"])
    p["code"] = p["name"].map(PARK_CODES)
    return p


def map_axes(ax):
    ax.set_axis_off()
    ax.set_aspect("equal")


def scale_bar(ax, x, y, km, label=None):
    ax.plot([x, x + km * 1000], [y, y], color=INK, lw=2, solid_capstyle="butt")
    ax.text(x + km * 500, y + 0.012 * (ax.get_ylim()[1] - ax.get_ylim()[0]), label or f"{km} km",
            ha="center", va="bottom", fontsize=7, color=INK)


def interval_points(ax, x, b, se, color, label=None, z=1.96, ms=4.5, offset=0.0):
    x = np.asarray(x, float) + offset
    ax.errorbar(x, b, yerr=z * np.asarray(se), fmt="o", ms=ms, color=color, ecolor=color,
                elinewidth=1, capsize=0, label=label, zorder=3)


# ===========================================================================
# Supply side
# ===========================================================================

def fig_s1_intensity_map():
    r = pd.read_csv(PROC / "intensity" / "intensity_lpa2025.csv")
    lad = england_lads().merge(r[["code", "intensity", "main_sample"]], on="code", how="left")
    pk = parks()
    bins = np.quantile(r.loc[r.main_sample, "intensity"], np.linspace(0, 1, 7))   # real min .. max
    cmap = ListedColormap(SEQ[:6])
    norm = BoundaryNorm(bins, cmap.N)
    fig, ax = plt.subplots(figsize=(6.4, 7.2))
    main = lad[lad.main_sample == True]  # noqa: E712
    other = lad[lad.main_sample != True]  # noqa: E712
    other.plot(ax=ax, color=GRID, edgecolor=SURFACE, linewidth=0.3, rasterized=True)
    main.plot(ax=ax, column="intensity", cmap=cmap, norm=norm, edgecolor=SURFACE, linewidth=0.3, rasterized=True)
    pk.plot(ax=ax, color="#b3b2ad", edgecolor=SURFACE, linewidth=0.3, rasterized=True)
    map_axes(ax)
    handles = [Patch(facecolor=SEQ[i], label=f"{bins[i]:.2f}-{bins[i + 1]:.2f}") for i in range(6)]
    handles += [Patch(facecolor=GRID, label="Excluded: urban / London councils"),
                Patch(facecolor="#b3b2ad", label="Excluded: national parks")]
    ax.legend(handles=handles, loc="upper left", fontsize=7.5, title="BNG intensity (sextiles,\nmain sample)",
              title_fontsize=8, bbox_to_anchor=(0.0, 0.98))
    ax.set_title("Supply: BNG intensity by planning authority (2025 boundaries)")
    note(fig, "Intensity = share of developable land within 500 m of settlements (built-up patches >= 10 ha) that has "
              "Medium or higher statutory-metric distinctiveness (Living England 2022-23). Main sample: 205 councils "
              "outside London with developable fringe >= settlement area. Source: rebuilt score, identical to the pilot.")
    save(fig, "fig_s1_intensity_map")


def fig_s2_intensity_method():
    """How the score is built, on one council: settlements, the 0-500 m zone, habitat value."""
    from intensity_grid import NCOL, NROW, RES, X0, Y1
    from intensity_score import rings, settlements
    r = pd.read_csv(PROC / "intensity" / "intensity_lpa2025.csv")
    units = pd.read_csv(GRID_WORK / "units_50m.csv")
    cand = r[r.main_sample & r.code.isin(units[units.area_ha_raster.between(25_000, 45_000)].code)]
    pick = cand.iloc[(cand.intensity - cand.intensity.median()).abs().argsort()].iloc[0]
    uid = int(units.loc[units.code == pick.code, "unit_id"].iloc[0])
    unit_r = np.load(GRID_WORK / "units_50m.npy", mmap_mode="r")
    rows, cols = np.nonzero(unit_r == uid)
    pad = 60                                                   # 3 km margin so rings are right at the edge
    r0, r1 = max(rows.min() - pad, 0), min(rows.max() + pad, NROW)
    c0, c1 = max(cols.min() - pad, 0), min(cols.max() + pad, NCOL)
    cls = np.load(GRID_WORK / "habitat_50m.npy", mmap_mode="r")[r0:r1, c0:c1].copy()
    inside = np.asarray(unit_r[r0:r1, c0:c1]) == uid
    codes = json.loads((GRID_WORK / "habitat_classes.json").read_text())
    xw = pd.read_csv(config.REPO_ROOT / "inputs" / "le_distinctiveness_crosswalk.csv")
    settle, _ = settlements(cls == codes["Built-up Areas and Gardens"], 40)
    ring = rings(settle)
    dev = np.zeros(256, bool)
    med = np.zeros(256, bool)
    for _, row in xw.iterrows():
        k = codes[row.le_class]
        dev[k] = row.developable == 1
        med[k] = (row.developable == 1) and (row.distinctiveness_main >= 4)
    layer = np.zeros(cls.shape, np.uint8)                      # 0 other
    zone = np.isin(ring, [1, 2]) & dev[cls]
    layer[zone & ~med[cls]] = 1                                 # zone, Low
    layer[zone & med[cls]] = 2                                  # zone, Medium+
    layer[settle] = 3                                           # settlement
    layer[~inside] = 4                                          # outside the council
    cmap = ListedColormap([NEUTRAL, ORANGE, BLUE, INK2, SURFACE])
    extent = [X0 + c0 * RES, X0 + c1 * RES, Y1 - r1 * RES, Y1 - r0 * RES]
    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    ax.imshow(layer, cmap=cmap, vmin=-0.5, vmax=4.5, extent=extent, interpolation="nearest")
    lad = england_lads()
    lad[lad.code == pick.code].boundary.plot(ax=ax, color=INK, linewidth=0.8)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    map_axes(ax)
    scale_bar(ax, extent[0] + 0.05 * (extent[1] - extent[0]), extent[2] + 0.04 * (extent[3] - extent[2]), 5)
    handles = [Patch(facecolor=INK2, label="Settlement (built-up patch >= 10 ha)"),
               Patch(facecolor=BLUE, label="0-500 m zone: Medium+ habitat (costly under BNG)"),
               Patch(facecolor=ORANGE, label="0-500 m zone: Low habitat (cheap)"),
               Patch(facecolor=NEUTRAL, label="Other land in the council")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=7.5)
    median = r.loc[r.main_sample, "intensity"].median()
    ax.set_title(f"How intensity is measured: {pick['name']} (intensity {pick.intensity:.2f}; "
                 f"main-sample median {median:.2f})")
    note(fig, "Intensity = blue / (blue + orange) area. 50 m grid; distance bands from a Euclidean distance "
              "transform; water, coast and built-up land excluded from the zone.", y=-0.07)
    save(fig, "fig_s2_intensity_method")


def quarter_x(q):
    q = pd.Series(q)
    return q.str[:4].astype(int) + (q.str[-1].astype(int) - 1) / 4


def bng_lines(ax, labels=True):
    ax.axvspan(2023.75, 2024.5, color=GRID, alpha=0.6, lw=0, zorder=0)
    for x, lab in [(2024.1, "BNG majors"), (2024.25, "BNG small sites")]:
        ax.axvline(x, color=INK2, lw=0.8, ls=(0, (2, 2)), zorder=1)


def fig_s3_planning_event_study():
    e = pd.read_csv(PROC / "intensity" / "event_study_coefs.csv")
    e = e[(e["sample"] == "main") & (e.scale == "per_lpa")]
    outs = [("log(1+dwelling decisions)", "Dwelling decisions (log)"),
            ("dwelling grant rate", "Dwelling grant rate"),
            ("log(1+householder decisions) [placebo]", "Householder decisions (log), placebo")]
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 7.4), sharex=True)
    for ax, (key, title) in zip(axs, outs):
        x = e[e.outcome == key]
        bng_lines(ax)
        ax.axhline(0, color=INK2, lw=0.8)
        interval_points(ax, quarter_x(x.quarter), x.b, x.se, BLUE, ms=3.5)
        ax.set_title(title)
        ax.set_ylabel("coef. per SD of intensity")
    axs[-1].set_xticks(range(2015, 2027))
    axs[0].annotate("reference 2023 Q3", xy=(2023.5, 0), xytext=(2020.6, 0.045), fontsize=7, color=INK2,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))
    fig.suptitle("Supply: event study by BNG intensity (205 councils, LPA and quarter FE)", x=0.01, ha="left",
                 fontsize=10.5, color=INK)
    fig.tight_layout()
    note(fig, "Points: intensity x quarter coefficients, 95% CIs (SE clustered by LPA). Grey band: 2023 Q4-2024 Q2 "
              "(fee rise, BNG transition; dropped from the DiD). Dashed: BNG for major (12 Feb 2024) and small sites "
              "(2 Apr 2024). High-intensity councils were 2-5% below in 2015-21 and caught up before BNG.")
    save(fig, "fig_s3_planning_event_study")


def fig_s4_robustness():
    t = pd.read_csv(PROC / "intensity" / "robustness_table.csv")
    t = t[~t.check.str.startswith("11")]
    order = list(dict.fromkeys(t.check))
    outs = [("log(1+dwelling decisions)", "Dwelling decisions (log)"),
            ("dwelling grant rate", "Dwelling grant rate"),
            ("log(1+householder decisions) [placebo]", "Householder (placebo)")]
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 6.8), sharey=True)
    y = np.arange(len(order))[::-1]
    for ax, (key, title) in zip(axs, outs):
        x = t[t.outcome == key].set_index("check").reindex(order)
        ax.axvline(0, color=INK2, lw=0.8)
        main = np.array([c.startswith("1 ") for c in order])
        col = np.where(main, ORANGE, BLUE)
        for yi, (b, se, c) in enumerate(zip(x.beta, x.se, col)):
            if np.isnan(b):
                continue
            ax.errorbar(b, y[yi], xerr=1.96 * se, fmt="o", ms=4, color=c, ecolor=c, elinewidth=1, capsize=0)
        ax.set_title(title)
        ax.set_xlabel("beta per SD of intensity x Post")
        ax.grid(axis="y", visible=False)
    axs[0].set_yticks(y)
    axs[0].set_yticklabels(order, fontsize=7.5)
    fig.suptitle("Supply: pre-registered robustness checks (95% CIs, SE clustered by LPA)", x=0.01, ha="left",
                 fontsize=10.5, color=INK)
    fig.tight_layout()
    note(fig, "Orange: baseline (205 councils). Check 5 uses the corrected first step (pilot value 0.0285 had a "
              "rank-deficiency rounding error). Check 11 (leave one region out) is summarised in the report table.")
    save(fig, "fig_s4_robustness")


def fig_s5_grant_rates():
    p = pd.read_csv(PROC / "planning" / "panel_england_lpa2025_quarter.csv")
    nat = p.groupby("Quarter")[["grant_major", "dec_major", "grant_minor", "dec_minor", "grant_hh", "dec_hh"]].sum()
    x = quarter_x(nat.index)
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    for lo, hi, lab in [(2022.0, 2023.5, "pre"), (2025.0, 2026.5, "post")]:
        ax.axvspan(lo, hi, color=NEUTRAL, lw=0, zorder=0)
        ax.text((lo + hi) / 2, 92.5, lab, ha="center", fontsize=7.5, color=INK2)
    bng_lines(ax)
    series = [("major", "Major dwellings (10+)", BLUE), ("minor", "Minor dwellings (1-9)", ORANGE),
              ("hh", "Householder (BNG-exempt)", AQUA)]
    for k, lab, c in series:
        y = 100 * nat[f"grant_{k}"] / nat[f"dec_{k}"]
        ax.plot(x, y, color=c, lw=1.6, label=lab)
        ax.text(x.iloc[-1] + 0.1, y.iloc[-1], lab.split(" (")[0], fontsize=7.5, color=INK, va="center")
    ax.set_xlim(2015, 2028.2)
    ax.set_ylim(64, 94)
    ax.set_ylabel("% of decisions granted")
    ax.set_xticks(range(2015, 2027))
    ax.legend(loc="lower left", fontsize=7.5, ncol=3)
    ax.set_title("Supply: national grant rates by application type (England, quarterly)")
    note(fig, "Pre (2022 Q1-2023 Q2) to post (2025 Q1-2026 Q2): major 80.0 -> 84.5%, minor 71.5 -> 74.6%, "
              "householder 89.7 -> 90.3%. Descriptive: the post window also follows the Dec 2024 NPPF.")
    save(fig, "fig_s5_grant_rates")


def fig_s6_wales_sdid():
    import sdid as S
    d, _, _ = S.load()
    q = sorted(d.Quarter.unique())
    pre = [x for x in q if x < S.DROP_QUARTERS[0]]
    post = [x for x in q if x >= S.POST_START]
    m, n_co, _ = S.outcome_matrix(d, "grate", pre + post)
    Y, T0 = m.values, len(pre)
    r = S.sdid(Y, n_co, T0, jackknife=False)
    tr = Y[n_co:].mean(0)
    syn = r["omega"] @ Y[:n_co]
    syn = syn + (tr[:T0] - syn[:T0]).mean()
    wal = Y[:n_co].mean(0)
    wal = wal + (tr[:T0] - wal[:T0]).mean()
    # break the lines across the dropped quarters (2023 Q4-2024 Q2) instead of joining them
    x = np.r_[quarter_x(pd.Series(pre)), np.nan, quarter_x(pd.Series(post))]
    gap = lambda v: np.r_[v[:T0], np.nan, v[T0:]]  # noqa: E731
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axs[0]
    bng_lines(ax)
    ax.plot(x, 100 * gap(tr), color=BLUE, label="England councils (mean)")
    ax.plot(x, 100 * gap(syn), color=ORANGE, label="Synthetic Wales (SDID weights, level-matched)")
    ax.plot(x, 100 * gap(wal), color=AQUA, ls=(0, (3, 2)), label="Wales, equal weights (DiD), level-matched")
    ax.set_ylabel("dwelling grant rate (%)")
    ax.set_title("Supply: England vs Welsh donor councils")
    ax.legend(fontsize=7.5, loc="lower left")
    ax2 = axs[1]
    tab = pd.read_csv(PROC / "sdid" / "sdid_table.csv")
    rows = tab[(tab.outcome == "dwelling grant rate [primary]")].set_index("check")
    labels = ["1 main", "2 placebo in time (fake post 2021 Q1-2023 Q3)", "3 drop interpolated councils"]
    short = ["Main (post 2024 Q3+)", "Placebo in time (2021-23)", "Drop interpolated"]
    yy = np.arange(len(labels))[::-1]
    for yi, lab in zip(yy, labels):
        b, se = rows.loc[lab, "tau"], rows.loc[lab, "se"]
        c = ORANGE if lab.startswith("2") else BLUE
        ax2.errorbar(100 * b, yi, xerr=196 * se, fmt="o", ms=4.5, color=c, ecolor=c, elinewidth=1)
    ax2.axvline(0, color=INK2, lw=0.8)
    ax2.set_yticks(yy)
    ax2.set_yticklabels(short)
    ax2.set_xlabel("SDID tau, pp of grant rate (95% CI)")
    ax2.set_title("Placebo larger than the estimate")
    ax2.grid(axis="y", visible=False)
    fig.tight_layout()
    note(fig, "Welsh grant rates fell from ~80% to ~65% in 2016-23 while England's held near 75%; reweighting donors "
              "cannot remove the divergence. Verdict: Wales is not a usable comparison group for planning outcomes.")
    save(fig, "fig_s6_wales_sdid")


# ===========================================================================
# Demand side
# ===========================================================================

def demand_sites():
    s = pd.read_csv(PROC / "bng" / "gainsite_context_2026-11-06_sites.csv")
    s["treat"] = pd.to_datetime(s.treat)
    return s


def fig_d1_sites_map():
    s = demand_sites()
    lad = england_lads()
    fig, ax = plt.subplots(figsize=(6.4, 7.2))
    lad.plot(ax=ax, color=NEUTRAL, edgecolor=SURFACE, linewidth=0.3, rasterized=True)
    for yr, c in [(2024, BLUE), (2025, ORANGE), (2026, AQUA)]:
        x = s[s.cohort == yr]
        ax.scatter(x.easting, x.northing, s=11, color=c, edgecolor=SURFACE, linewidth=0.4,
                   label=f"Registered {yr} ({len(x)})", zorder=3)
    map_axes(ax)
    ax.legend(loc="upper left", fontsize=7.5, title=f"Gain sites ({len(s)})", title_fontsize=8, markerscale=1.4)
    ax.set_title("Demand: registered biodiversity gain sites (6 Nov 2026 register)")
    note(fig, "Points: grid references (no site boundaries are published); year = reference date (application "
              f"submitted). {int(s.urban_fringe.sum())} sites are 'urban fringe' (>= 10% built-up within 1 km). "
              "Price data end Jun 2026, so 2026 sites act only as later-registered controls.")
    save(fig, "fig_d1_sites_map")


def fig_d2_ring_design():
    from intensity_grid import RES, X0, Y1
    s = demand_sites()
    t1 = s[s.urban_fringe & (s.cohort <= 2025)]
    pc = pd.read_parquet(config.WORK_ROOT / "gainsites" / "pc_index.parquet")
    cells = pd.read_parquet(config.WORK_ROOT / "gainsites" / "site_cells_2026-11-06_sites.parquet")
    inner_n = cells[cells.ring.isin(["0-500m", "500m-1km"])].groupby("ref").n.sum()
    pick = t1.assign(n=t1.ref.map(inner_n)).sort_values("n").iloc[len(t1) // 2]   # a typical site
    dx = np.hypot(pc.easting - pick.easting, pc.northing - pick.northing) - pick.radius_m
    near = pc[dx < 4300].assign(d=np.clip(dx[dx < 4300], 0, None))
    codes = json.loads((GRID_WORK / "habitat_classes.json").read_text())
    half = int((pick.radius_m + 4500) // RES)
    rc, cc = int((Y1 - pick.northing) // RES), int((pick.easting - X0) // RES)
    hab = np.load(GRID_WORK / "habitat_50m.npy", mmap_mode="r")[rc - half:rc + half, cc - half:cc + half]
    built = (np.asarray(hab) == codes["Built-up Areas and Gardens"]).astype(float)
    built[built == 0] = np.nan
    ext = [X0 + (cc - half) * RES, X0 + (cc + half) * RES, Y1 - (rc + half) * RES, Y1 - (rc - half) * RES]
    fig, ax = plt.subplots(figsize=(6.4, 6.4))
    ax.imshow(built, cmap=ListedColormap([GRID]), extent=ext, interpolation="nearest", zorder=0)
    groups = [(near.d < 1000, BLUE, "0-1 km: treated ring"), ((near.d >= 1000) & (near.d < 2000), MUTED, "1-2 km: buffer (dropped)"),
              ((near.d >= 2000) & (near.d < 4000), ORANGE, "2-4 km: comparison ring")]
    for mask, c, lab in groups:
        ax.scatter(near.easting[mask], near.northing[mask], s=3, color=c, label=lab, zorder=2, linewidths=0)
    for rad, ls in [(pick.radius_m, "-"), (pick.radius_m + 1000, "-"), (pick.radius_m + 2000, (0, (3, 2))),
                    (pick.radius_m + 4000, "-")]:
        ax.add_patch(Circle((pick.easting, pick.northing), rad, fill=False, ec=INK, lw=0.8, ls=ls, zorder=3))
    ax.add_patch(Circle((pick.easting, pick.northing), pick.radius_m, color=AQUA, zorder=4))
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    map_axes(ax)
    scale_bar(ax, ext[0] + 400, ext[2] + 400, 2)
    h, l = ax.get_legend_handles_labels()
    h += [Patch(facecolor=AQUA, label="Gain site (disc of its area)"), Patch(facecolor=GRID, label="Built-up land")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=7.5, markerscale=3)
    ax.set_title(f"Demand: the ring design around one urban-fringe site ({pick.base_ref}, registered "
                 f"{pick.treat:%b %Y})")
    note(fig, "Dots: postcodes with any sale 2018-26. Distance is from the implied site edge (circle of the site's "
              "area). Ring DiD: 0-1 km vs 2-4 km prices, before vs after registration, within each site.", y=-0.08)
    save(fig, "fig_d2_ring_design")


def fig_d3_stacked_event_study():
    e = pd.read_csv(PROC / "gainsites" / "t2_event_study_2026-11-06_sites.csv")
    e = pd.concat([e, pd.DataFrame({"halfyear": [-1], "beta": [0.0], "se": [0.0]})]).sort_values("halfyear")
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.axvspan(-0.5, e.halfyear.max() + 0.5, color=NEUTRAL, lw=0, zorder=0)
    ax.axhline(0, color=INK2, lw=0.8)
    interval_points(ax, e.halfyear, 100 * e.beta, 100 * e.se, BLUE)
    ax.set_xticks(e.halfyear)
    ax.set_xticklabels([f"{int(h)}" for h in e.halfyear])
    ax.set_xlabel("half-years since registration (reference: -1)")
    ax.set_ylabel("price effect within 1 km (%)")
    ax.set_title("Demand: event study, later-registered sites as controls (423 sites)")
    note(fig, "Stacked clean-control DiD (inner 0-1 km ring; FE stack x site and stack x quarter; weights = sales; "
              "SE clustered by site); 95% CIs. Shaded: after registration. Joint pre-trend test p = 0.39.")
    save(fig, "fig_d3_stacked_event_study")


def demand_estimates():
    tag = "2026-11-06_sites"
    G = PROC / "gainsites"
    rows = []
    t1 = pd.read_csv(G / f"t1_ring_did_{tag}.csv").iloc[0]
    rows.append(("Ring / stacked (sales-weighted)", "Ring DiD, urban fringe (71 sites)", t1.beta, t1.se))
    lab = {"1a": "Later sites as controls (155 treated)", "1b": "Later sites: ring DDD",
           "1c": "Later sites: urban fringe only", "1d": "Later sites: urban fringe, ring DDD",
           "1f": "Later sites: timing = works start", "1g": "Later sites: existing homes only"}
    for r in pd.read_csv(G / f"t2_stacked_{tag}.csv").itertuples():
        if r.spec[:2] in lab:
            rows.append(("Ring / stacked (sales-weighted)", lab[r.spec[:2]], r.beta, r.se))
    ep = pd.read_csv(G / f"t5_epc_{tag}.csv").set_index("spec")
    rows.append(("EPC hedonic", "Ring DiD + floor area, rooms, age, rating", ep.iloc[1].beta, ep.iloc[1].se))
    rows.append(("EPC hedonic", "Ring DiD, price per m2", ep.iloc[2].beta, ep.iloc[2].se))
    sd = pd.read_csv(G / f"t4_sdid_{tag}.csv").iloc[0]
    rows.append(("Synthetic DiD", "SDID, mean of 40 donor draws (64 sites)", sd.tau_mean_40_draws,
                 float(np.hypot(sd.se, sd.tau_sd_40_draws))))
    cs = pd.read_csv(G / f"cs_drdid_{tag}.csv").iloc[0]
    cw = pd.read_csv(G / f"cs_drdid_weighted_{tag}.csv").iloc[0]
    rows.append(("Callaway-Sant'Anna DR", "CS doubly robust, covariates (355 sites)", cs.att, cs.se_boot))
    rows.append(("Callaway-Sant'Anna DR", "CS doubly robust, sales-weighted", cw.att, cw.se_boot))
    return pd.DataFrame(rows, columns=["group", "label", "beta", "se"])


def fig_d4_estimates():
    t = demand_estimates()
    pct = lambda b: 100 * (np.exp(b) - 1)  # noqa: E731
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    ax.axvspan(-3, 3, color=NEUTRAL, lw=0, zorder=0)
    ax.axvline(0, color=INK2, lw=0.8)
    colours = {"Ring / stacked (sales-weighted)": BLUE, "EPC hedonic": BLUE, "Synthetic DiD": AQUA,
               "Callaway-Sant'Anna DR": ORANGE}
    y = np.arange(len(t))[::-1]
    for yi, r in zip(y, t.itertuples()):
        lo, hi, b = pct(r.beta - 1.96 * r.se), pct(r.beta + 1.96 * r.se), pct(r.beta)
        c = colours[r.group]
        ax.plot([lo, hi], [yi, yi], color=c, lw=1.2, solid_capstyle="round")
        ax.plot(b, yi, "o", ms=5, color=c, mec=SURFACE, mew=0.8, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(t.label, fontsize=7.8)
    ax.set_xlabel("effect on existing-home prices within 1 km of a gain site (%, 95% CI)")
    ax.grid(axis="y", visible=False)
    ax.text(0, y.max() + 0.9, "+/-3% equivalence band", ha="center", fontsize=7.5, color=INK2)
    ax.set_ylim(-0.8, y.max() + 1.4)
    handles = [Line2D([], [], marker="o", color=c, lw=1.2, label=g) for g, c in
               [("Ring / stacked / EPC (sales-weighted)", BLUE), ("Synthetic DiD", AQUA),
                ("Callaway-Sant'Anna doubly robust (site-level)", ORANGE)]]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, -0.13), ncol=3, fontsize=7.5)
    ax.set_title("Demand: every estimate of the gain-site price effect (423-site register)")
    note(fig, "TOST (90% CI inside +/-3%) passes for the ring DiD, the stacked DiD and works-start timing; the "
              "site-level CS estimates are too imprecise to test equivalence. SDID SE combines placebo SE and "
              "donor-draw SD.", y=-0.09)
    save(fig, "fig_d4_estimates")


def fig_d5_cs_event_study():
    e = pd.read_csv(PROC / "gainsites" / "cs_event_study_2026-11-06_sites.csv")
    e = e[e.spec.str.startswith("Main")]
    e = pd.concat([e, pd.DataFrame({"e": [-2], "att": [0.0], "se_boot": [0.0]})]).sort_values("e")
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.axvspan(-1.5, -0.5, color="#d6d5d0", lw=0, zorder=0)
    ax.axvspan(-0.5, e.e.max() + 0.5, color=NEUTRAL, lw=0, zorder=0)
    ax.axhline(0, color=INK2, lw=0.8)
    interval_points(ax, e.e, 100 * e.att, 100 * e.se_boot, ORANGE)
    top = ax.get_ylim()[1]
    ax.text(-1, top * 0.93, "anticipation", ha="center", fontsize=7, color=INK2)
    ax.text((e.e.max() - 0.5) / 2, top * 0.93, "after registration", ha="center", fontsize=7, color=INK2)
    ax.set_xticks(e.e)
    ax.set_xlabel("half-years since registration (base: -2; grey: anticipation half-year)")
    ax.set_ylabel("ATT, inner-minus-outer price gap (%)")
    ax.set_title("Demand: Callaway-Sant'Anna doubly robust event study (355 sites)")
    note(fig, "Not-yet-treated sites as controls; covariates: site area, built-up share, woodland habitat, IMD 2025, "
              "2018-19 price level. 95% CIs from a 499-rep site bootstrap. Pre-trend test p = 0.46.")
    save(fig, "fig_d5_cs_event_study")


def fig_b1_ebird():
    t = pd.read_csv(PROC / "ebird" / "selection_richness.csv")
    short = ["All species, 0-1 km vs 2-4 km", "  without effort controls", "  0-500 m vs 2-4 km",
             "  all 298 sites with lists in both rings", "Farmland Bird Index species"]
    pct = lambda b: 100 * (np.exp(b) - 1)  # noqa: E731
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    ax.axvline(0, color=INK2, lw=0.8)
    y = np.arange(len(t))[::-1]
    for yi, r in zip(y, t.itertuples()):
        c = AQUA if "Farmland" in r.spec else BLUE
        ax.plot([pct(r.lo95), pct(r.hi95)], [yi, yi], color=c, lw=1.2)
        ax.plot(pct(r.beta), yi, "o", ms=5, color=c, mec=SURFACE, mew=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(short, fontsize=7.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("difference in species per checklist, same effort (%, 95% CI)")
    ax.set_title("Biodiversity: were gain sites already bird-rich before BNG? (eBird 2015-23)")
    note(fig, "PPML, site FE, effort controls (duration, distance, observers, protocol, start hour), month and year FE; "
              "124 well-surveyed sites (spec 4: 298). Descriptive. The 2-4 km ring includes towns.", y=-0.06)
    save(fig, "fig_b1_ebird_selection")


def fig_p1_proposal_map():
    """Proposal map: BNG intensity by council, with registered gain sites as red dots."""
    red = "#e34948"                                            # reference palette red, distinct from the blue ramp
    r = pd.read_csv(PROC / "intensity" / "intensity_lpa2025.csv")
    lad = england_lads().merge(r[["code", "intensity", "main_sample"]], on="code", how="left")
    pk = parks()
    s = demand_sites()
    bins = np.quantile(r.loc[r.main_sample, "intensity"], np.linspace(0, 1, 7))
    cmap = ListedColormap(SEQ[:6])
    norm = BoundaryNorm(bins, cmap.N)
    fig, ax = plt.subplots(figsize=(6.6, 6.9))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.07)
    lad[lad.main_sample != True].plot(ax=ax, color=GRID, edgecolor=SURFACE, linewidth=0.3, rasterized=True)  # noqa: E712
    lad[lad.main_sample == True].plot(ax=ax, column="intensity", cmap=cmap, norm=norm, edgecolor=SURFACE,  # noqa: E712
                                      linewidth=0.3, rasterized=True)
    pk.plot(ax=ax, color="#b3b2ad", edgecolor=SURFACE, linewidth=0.3, rasterized=True)
    ax.scatter(s.easting, s.northing, s=9, color=red, edgecolor=SURFACE, linewidth=0.4, zorder=3)
    map_axes(ax)
    handles = [Patch(facecolor=SEQ[i], label=f"{bins[i]:.2f}-{bins[i + 1]:.2f}") for i in range(6)]
    handles += [Patch(facecolor=GRID, label="Urban / London (excluded)"),
                Patch(facecolor="#b3b2ad", label="National parks (excluded)"),
                Line2D([], [], marker="o", ls="", color=red, mec=SURFACE, mew=0.6, ms=5.5,
                       label=f"Gain site ({len(s)})")]
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(0.0, 0.47), fontsize=7.5,
              title="BNG intensity (sextiles)", title_fontsize=8)
    ax.set_title("BNG intensity by planning authority, and registered biodiversity gain sites")
    note(fig, "BNG intensity: share of developable land within 500 m of settlements whose habitat has Medium or "
              "higher distinctiveness under the statutory biodiversity metric (Living England 2022-23); planning "
              "authorities on 2025 boundaries. Gain sites: Natural England Biodiversity Gain Site Register, "
              "6 November 2026 (grid-reference points).", y=0.02)
    save(fig, "fig_p1_proposal_map")


def fig_a1_application_rush():
    """No rush of applications before BNG; a clear rush before the April 2025 householder fee
    doubling (positive control). A: national year-on-year change with 95% bootstrap intervals;
    B: extra applications per SD of BNG intensity, with 95% CIs."""
    nat = pd.read_csv(PROC / "anticipation" / "a_national_bootstrap.csv").set_index("quarter")
    base = nat[nat.index.to_series().between("2019 Q1", "2023 Q3") & ~nat.index.str.startswith(("2020", "2021"))]
    mu, sd = base["yoy_%"].mean(), base["yoy_%"].std()
    show = nat.loc["2022 Q1":"2026 Q2"]
    es = pd.read_csv(PROC / "anticipation" / "b_intensity_event_study.csv")
    es = pd.concat([es, pd.DataFrame({"quarter": ["2023 Q2"], "beta": [0.0], "se": [0.0]})])
    es = es[es.quarter.between("2022 Q1", "2025 Q4")].sort_values("quarter")
    bng = ("2024 Q1", "2024 Q2")
    tick = lambda q: q[-2:] + ("\n" + q[:4] if q.endswith("Q1") else "")  # noqa: E731

    with plt.rc_context({"font.size": 11, "axes.titlesize": 12.5, "axes.labelsize": 11,
                         "xtick.labelsize": 10, "ytick.labelsize": 10.5}):
        fig, axs = plt.subplots(2, 1, figsize=(10, 9.2), gridspec_kw={"height_ratios": [1.2, 1]})
        ax = axs[0]
        x = np.arange(len(show))
        ax.axhspan(mu - 2 * sd, mu + 2 * sd, color=NEUTRAL, lw=0, zorder=0)
        ax.axhline(mu, color=MUTED, lw=1, ls=(0, (4, 3)), zorder=1)
        colours = [BLUE if q in bng else ORANGE if q == "2025 Q1" else "#c9c8c3" for q in show.index]
        ax.bar(x, show["yoy_%"], width=0.7, color=colours, zorder=2)
        ax.errorbar(x, show["yoy_%"], yerr=[show["yoy_%"] - show.ci95_lo, show.ci95_hi - show["yoy_%"]],
                    fmt="none", ecolor=INK, elinewidth=1.3, capsize=3, zorder=3)
        ax.axhline(0, color=INK2, lw=1, zorder=3)
        idx = list(show.index)
        i25 = idx.index("2025 Q1")
        ax.annotate("Householder fee doubled\n1 Apr 2025: rush", xy=(i25, show.loc["2025 Q1", "ci95_hi"]),
                    xytext=(i25, show.loc["2025 Q1", "ci95_hi"] + 6), ha="center", fontsize=10.5, color=INK,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
        i1, i2 = idx.index(bng[0]), idx.index(bng[1])
        ytxt = mu - 2 * sd - 3
        for i in (i1, i2):
            ax.plot([i, i], [show.iloc[i]["ci95_lo"] - 0.3, ytxt + 0.8], color=MUTED, lw=0.8, zorder=1)
        ax.text((i1 + i2) / 2, ytxt, "BNG mandatory\n(12 Feb and 2 Apr 2024):\nno rush", ha="center", va="top",
                fontsize=10.5, color=INK)
        ax.text(len(show) - 0.5, mu - 2 * sd + 0.7, "normal range 2019-23 (mean +/- 2 SD)", ha="right",
                fontsize=9.5, color=INK2)
        ax.set_xticks(x)
        ax.set_xticklabels([tick(q) for q in idx])
        ax.set_ylabel("applications received,\n% change on a year earlier")
        ax.set_ylim(ytxt - 9, show["ci95_hi"].max() + 13)
        ax.set_xlim(-0.7, len(show) - 0.3)
        ax.grid(axis="x", visible=False)
        ax.set_title("A. Planning applications in England, year-on-year change (95% CIs)")

        ax = axs[1]
        xe = np.arange(len(es))
        ax.axhline(0, color=INK2, lw=1)
        for i, r in enumerate(es.itertuples()):
            c = BLUE if r.quarter in bng else INK2
            if r.quarter == "2023 Q2":
                ax.plot(i, 0, "o", ms=7, mfc=SURFACE, mec=INK2, mew=1.3)
                continue
            ax.errorbar(i, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=6.5, color=c, ecolor=c, elinewidth=1.4,
                        capsize=3)
        ax.set_xticks(xe)
        ax.set_xticklabels([tick(q) for q in es.quarter])
        ax.set_ylabel("extra applications per SD\nof BNG intensity (%)")
        ax.grid(axis="x", visible=False)
        ax.set_title("B. No extra rush where BNG costs more (205 councils; 95% CIs; hollow = reference)")
        fig.tight_layout(h_pad=2.2)
        fig.text(0.01, -0.005, "A: MHCLG PS1, applications received (all types), 306 planning authorities; error bars: 95% "
                 "bootstrap intervals (councils resampled, 999 draws). B: LPA and quarter fixed effects, SE clustered by "
                 "LPA. Blue: BNG deadline quarters; orange: quarter before the householder fee doubled.",
                 fontsize=9, color=INK2, va="top", wrap=True)
        save(fig, "fig_a1_application_rush")


# ===========================================================================
# England vs Wales synthetic DiD (figures for the write-up)
# ===========================================================================

def wales_panel():
    """Dwelling grant rate matrix (Welsh donors first) and the SDID fit, as in src/sdid.py."""
    import sdid as S
    d, interpolated, _ = S.load()
    q = sorted(d.Quarter.unique())
    pre = [x for x in q if x < S.DROP_QUARTERS[0]]
    post = [x for x in q if x >= S.POST_START]
    m, n_co, _ = S.outcome_matrix(d, "grate", pre + post)
    return d, interpolated, m, n_co, pre, post


def mean_change(m, before, after):
    """Council mean grant rate in `after` minus mean in `before`, in pp."""
    return 100 * (m[after].mean(axis=1) - m[before].mean(axis=1))


def fig_w1_wales_map():
    """Where the England-Wales comparison is made, and how grant rates changed council by council:
    A design; B change after BNG; C the same change over the placebo window (before BNG)."""
    d, interpolated, m, n_co, pre, post = wales_panel()
    lad = gpd.read_file(LAD_FILE, columns=["LAD25CD", "LAD25NM"])
    lad = lad[lad.LAD25CD.str[0].isin(["E", "W"])].rename(columns={"LAD25CD": "code", "LAD25NM": "name"})
    wales_in, eng_in = set(m.index[:n_co]), set(m.index[n_co:])
    tab = pd.read_csv(PROC / "sdid" / "sdid_table.csv").set_index(["check", "outcome"])
    main = tab.loc[("1 main", "dwelling grant rate [primary]")]
    plac = tab.loc[("2 placebo in time (fake post 2021 Q1-2023 Q3)", "dwelling grant rate [primary]")]

    fake_pre, fake_post = [x for x in pre if x < "2021 Q1"], [x for x in pre if x >= "2021 Q1"]
    changes = [("B. Change after BNG", mean_change(m, pre, post),
                "2024 Q3-26 Q1 vs 2016 Q1-23 Q3", main),
               ("C. Placebo: change before BNG", mean_change(m, fake_pre, fake_post),
                "2021 Q1-23 Q3 vs 2016 Q1-20 Q4", plac)]

    bins = [-30, -10, -5, -2, 2, 5, 10, 30]
    div = ["#a32a28", "#e34948", "#f4aaa7", "#ecebe7", "#9ec5f4", "#3987e5", "#184f95"]
    cmap, norm = ListedColormap(div), BoundaryNorm(bins, len(div))

    with plt.rc_context({"font.size": 10.5, "axes.titlesize": 12}):
        fig, axs = plt.subplots(1, 3, figsize=(15, 7.4))
        # A: design
        ax = axs[0]
        kind = np.select([lad.code.isin(eng_in), lad.code.isin(wales_in) & lad.code.isin(interpolated),
                          lad.code.isin(wales_in)], ["treated", "interp", "donor"], "out")
        lad["kind"] = kind
        style = {"treated": dict(color=SEQ[1]), "donor": dict(color=ORANGE),
                 "interp": dict(color=ORANGE, hatch="////"), "out": dict(color=NEUTRAL, hatch="xxx")}
        for k, st in style.items():
            sub = lad[lad.kind == k]
            if len(sub):
                sub.plot(ax=ax, facecolor=st["color"], edgecolor="white" if k != "interp" else SURFACE,
                         linewidth=0.25, hatch=st.get("hatch"), rasterized=True)
        map_axes(ax)
        n_out = int((lad.kind == "out").sum())
        ax.legend(handles=[Patch(fc=SEQ[1], ec="none", label=f"English councils, treated ({len(eng_in)})"),
                           Patch(fc=ORANGE, ec="none", label=f"Welsh councils, donors ({n_co})"),
                           Patch(fc=ORANGE, ec=SURFACE, hatch="////", label="  of which: gap interpolated (4)"),
                           Patch(fc=NEUTRAL, ec=MUTED, hatch="xxx",
                                 label=f"Excluded ({n_out}): London, missing data")],
                  loc="upper right", fontsize=9.5, bbox_to_anchor=(1.02, 1.0))
        ax.set_title("A. Design: England (BNG) vs Wales (no BNG)")

        for ax, (title, ch, window, est) in zip(axs[1:], changes):
            g = lad.merge(ch.rename("change"), left_on="code", right_index=True, how="left")
            g[g.change.isna()].plot(ax=ax, facecolor=NEUTRAL, edgecolor="white", linewidth=0.25, rasterized=True)
            g[g.change.notna()].plot(ax=ax, column="change", cmap=cmap, norm=norm, edgecolor="white",
                                     linewidth=0.25, rasterized=True)
            # national borders drawn on top so Wales stands out
            lad.assign(c=lad.code.str[0]).dissolve("c").boundary.plot(ax=ax, color=INK, linewidth=0.7)
            map_axes(ax)
            ax.set_title(f"{title}, dwelling grant rate (pp)\n{window}", fontsize=11)
            e, w = ch[ch.index.isin(eng_in)], ch[ch.index.isin(wales_in)]
            did = e.mean() - w.mean()
            assert abs(did - 100 * est.tau_did) < 1e-6, (did, est.tau_did)   # equals the plain DiD in sdid_table
            se_did = np.sqrt(e.var() / len(e) + w.var() / len(w))
            txt = (f"Mean change (SE)\n"
                   f"England  {e.mean():+.1f} ({e.std() / np.sqrt(len(e)):.1f})\n"
                   f"Wales    {w.mean():+.1f} ({w.std() / np.sqrt(len(w)):.1f})\n"
                   f"Plain DiD  {did:+.1f} ({se_did:.1f})\n"
                   f"SDID  {100 * est.tau:+.1f} ({100 * est.se:.1f})")
            ax.text(0.98, 0.98, txt, transform=ax.transAxes, ha="right", va="top", fontsize=9.5,
                    family="DejaVu Sans Mono", color=INK,
                    bbox=dict(boxstyle="round,pad=0.4", fc=SURFACE, ec=GRID))
        handles = [Patch(fc=c, ec="none", label=f"{lo:+d} to {hi:+d}".replace("-30 to", "below").replace("to +30", "and above"))
                   for c, lo, hi in zip(div, bins[:-1], bins[1:])]
        handles[0].set_label("below -10")
        handles[-1].set_label("above +10")
        fig.legend(handles=handles, loc="lower center", ncol=7, fontsize=9.5, bbox_to_anchor=(0.66, 0.02),
                   title="change in dwelling grant rate (percentage points)", title_fontsize=9.5)
        fig.tight_layout(rect=(0, 0.08, 1, 1))
        fig.text(0.01, 0.0, "Councils only (London boroughs and national parks excluded); grant rate = dwelling "
                 "applications granted / decided, quarterly. SE of mean changes across councils; SDID SE: jackknife over "
                 "councils. Wales had already diverged from England before BNG (panel C), so the post-BNG comparison "
                 "(panel B) is not informative about BNG.", fontsize=9, color=INK2, va="top", wrap=True)
        save(fig, "fig_w1_wales_map")


def jackknife_gap(Y, n_co, T0, omega, lam):
    """Quarterly SDID gap (England minus synthetic Wales, net of the lambda-weighted pre-period gap),
    and its jackknife SE: leave one council out, weights fixed (Algorithm 3, quarter by quarter)."""
    def gap(Yk, n_c, om):
        g = Yk[n_c:].mean(0) - om @ Yk[:n_c]
        return g - lam @ g[:T0]
    full = gap(Y, n_co, omega)
    reps = []
    for i in range(Y.shape[0]):
        keep = np.arange(Y.shape[0]) != i
        om = omega[keep[:n_co]]
        reps.append(gap(Y[keep], n_co - (i < n_co), om / om.sum()))
    reps = np.array(reps)
    n = len(reps)
    return full, np.sqrt((n - 1) / n * ((reps - reps.mean(0)) ** 2).sum(0))


def fig_w2_wales_sdid():
    """A: England minus synthetic Wales by quarter with 95% jackknife bands; B: SDID estimates with
    95% CIs for every outcome, main vs placebo in time."""
    import sdid as S
    d, interpolated, m, n_co, pre, post = wales_panel()
    Y, T0 = m.values, len(pre)
    r = S.sdid(Y, n_co, T0, jackknife=True)
    g, se_g = jackknife_gap(Y, n_co, T0, r["omega"], r["lambda"])
    assert abs(g[T0:].mean() - r["tau"]) < 1e-10           # post mean of the gap is the SDID tau
    tab = pd.read_csv(PROC / "sdid" / "sdid_table.csv").set_index(["check", "outcome"])
    assert abs(tab.loc[("1 main", "dwelling grant rate [primary]"), "tau"] - r["tau"]) < 1e-9

    with plt.rc_context({"font.size": 10.5, "axes.titlesize": 12, "axes.labelsize": 10.5}):
        fig, axs = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"width_ratios": [1.45, 1]})
        ax = axs[0]
        bng_lines(ax)
        x = np.r_[quarter_x(pd.Series(pre)), np.nan, quarter_x(pd.Series(post))]
        brk = lambda v: 100 * np.r_[v[:T0], np.nan, v[T0:]]  # noqa: E731
        ax.axvspan(2021.0, 2023.75, color=ORANGE, alpha=0.07, lw=0, zorder=0)
        ax.text(2022.37, 0.97, "placebo window", transform=ax.get_xaxis_transform(), ha="center", va="top",
                fontsize=9.5, color=ORANGE)
        ax.axhline(0, color=INK2, lw=0.9)
        ax.fill_between(x, brk(g - 1.96 * se_g), brk(g + 1.96 * se_g), color=BLUE, alpha=0.18, lw=0,
                        label="95% CI (jackknife)")
        ax.plot(x, brk(g), color=BLUE, lw=1.6, marker="o", ms=3, label="England minus synthetic Wales")
        tau, se = 100 * r["tau"], 100 * r["se"]
        xp = quarter_x(pd.Series(post))
        ax.fill_between([xp.iloc[0], xp.iloc[-1]], tau - 1.96 * se, tau + 1.96 * se, color=INK, alpha=0.08, lw=0)
        ax.plot([xp.iloc[0], xp.iloc[-1]], [tau, tau], color=INK, lw=1.8,
                label=f"SDID estimate {tau:+.1f} pp (SE {se:.1f})")
        ax.set_ylabel("gap in dwelling grant rate (pp)")
        ax.set_title("A. England minus synthetic Wales, dwelling grant rate")
        ax.legend(loc="lower left", fontsize=9.5)

        ax = axs[1]
        outs = [("dwelling grant rate [primary]", "Dwelling grant rate (pp)"),
                ("minor dwelling grant rate", "Minor dwelling grant rate (pp)"),
                ("log(1+dwelling decisions)", "Dwelling decisions (%)"),
                ("householder grant rate [placebo]", "Householder grant rate (pp)\nexempt from BNG"),
                ("log(1+householder decisions) [placebo]", "Householder decisions (%)\nexempt from BNG")]
        specs = [("1 main", "Main: after BNG", BLUE, -0.17),
                 ("2 placebo in time (fake post 2021 Q1-2023 Q3)", "Placebo in time: 2021-23, before BNG", ORANGE, 0.17)]
        yy = np.arange(len(outs))[::-1]
        for key, lab, c, off in specs:
            b = np.array([100 * tab.loc[(key, o), "tau"] for o, _ in outs])
            s = np.array([100 * tab.loc[(key, o), "se"] for o, _ in outs])
            ax.errorbar(b, yy + off, xerr=1.96 * s, fmt="o", ms=6, color=c, ecolor=c, elinewidth=1.5,
                        capsize=3, label=lab)
        ax.axvline(0, color=INK2, lw=0.9)
        ax.axhline(1.5, color=GRID, lw=1)
        ax.set_yticks(yy)
        ax.set_yticklabels([lab for _, lab in outs])
        ax.set_xlabel("SDID estimate with 95% CI (jackknife SE)")
        ax.grid(axis="y", visible=False)
        ax.set_ylim(-0.6, len(outs) + 0.1)
        ax.legend(loc="upper left", fontsize=9.5)
        ax.set_title("B. Estimates after BNG vs placebo in time (95% CIs)")
        fig.tight_layout(w_pad=2.5)
        fig.text(0.01, -0.02, "Synthetic DiD (Arkhangelsky et al. 2021), English councils outside London (treated) vs "
                 f"{n_co} Welsh councils (donors), 2016 Q1-2026 Q1, quarters 2023 Q4-2024 Q2 dropped (grey). The gap is net "
                 "of the time-weighted pre-period gap, so its post-period mean is the SDID estimate. Bands and bars: 95% "
                 "intervals from the jackknife over councils, which ignore country-level shocks (two clusters). "
                 "Reading: the main estimate is not significant, but the same comparison finds a significant 'effect' "
                 "before BNG existed and moves the exempt householder outcomes, so Wales cannot show whether BNG had an effect.",
                 fontsize=9, color=INK2, va="top", wrap=True)
        save(fig, "fig_w2_wales_sdid")


def fig_h1_honestdid():
    """HonestDiD sensitivity of the intensity DiD (log dwelling decisions): A binned event study;
    B 95% FLCI under smoothness Delta^SD(M); C approximate interval under relative magnitudes."""
    H = PROC / "honestdid"
    key = "log(1+dwelling decisions)"
    es = pd.read_csv(H / "binned_event_study.csv").query("outcome == @key").sort_values("e")
    sdt = pd.read_csv(H / "sd_flci.csv").query("outcome == @key")
    rmt = pd.read_csv(H / "rm_bounds.csv").query("outcome == @key")
    summ = pd.read_csv(H / "summary.csv").set_index("outcome").loc[key]
    bench = summ.M_benchmark_max_pre_2nd_diff
    with plt.rc_context({"font.size": 10.5, "axes.titlesize": 11.5, "axes.labelsize": 10.5}):
        fig, axs = plt.subplots(1, 3, figsize=(15.5, 5.0), gridspec_kw={"width_ratios": [1.25, 1, 1]})
        ax = axs[0]
        ax.axvspan(-0.5, 2.5, color=GRID, alpha=0.5, lw=0, zorder=0)
        ax.axhline(0, color=INK2, lw=0.9)
        for r in es.itertuples():
            if r.e == -1:
                ax.plot(r.e, 0, "o", ms=7, mfc=SURFACE, mec=INK2, mew=1.3)
                continue
            c = BLUE if r.e >= 1 else MUTED if r.e == 0 else INK2
            ax.errorbar(r.e, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=6, color=c, ecolor=c, elinewidth=1.4,
                        capsize=3)
        ax.set_xticks(es.e)
        ax.set_xticklabels([f"{e:+d}" if e else "0" for e in es.e])
        ax.set_xlabel("event year (0 = 2023 Q4-2024 Q2; hollow = reference 2022 Q4-2023 Q3)")
        ax.set_ylabel("dwelling decisions per SD of intensity (%)")
        ax.grid(axis="x", visible=False)
        ax.set_title("A. Event study by year (95% CIs)")
        ax.text(1.0, 0.02, "after BNG", transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                fontsize=9.5, color=INK2)

        for ax, tab, xcol, lo, hi, xlab, title, xb in [
                (axs[1], sdt, "M", "lb", "ub", "M: how much the trend may bend (pp per year$^2$)",
                 "B. Smoothness: trend may bend by M", 100 * bench),
                (axs[2], rmt, "Mbar", "ci_lo_approx", "ci_hi_approx",
                 "$\\bar{M}$: post change / largest pre change", "C. Relative magnitudes (approximate)", 1.0)]:
            x = 100 * tab[xcol] if xcol == "M" else tab[xcol]
            mid = (tab[lo] + tab[hi]) / 2
            ax.axhline(0, color=INK2, lw=0.9)
            ax.axhline(-5, color=ORANGE, lw=1, ls=(0, (4, 3)), label="5% reduction per SD")
            ax.errorbar(x, 100 * mid, yerr=100 * (tab[hi] - tab[lo]) / 2, fmt="none", ecolor=BLUE,
                        elinewidth=6, alpha=0.55)
            if xcol == "M":
                ax.plot(x, 100 * tab.estimate, "o", ms=4.5, color=BLUE)
            else:
                ax.plot(x, 100 * tab.naive, "o", ms=4.5, color=BLUE)
            ax.axvline(xb, color=INK2, lw=0.9, ls=(0, (2, 2)))
            ax.text(xb, 0.98, " benchmark" if xcol == "Mbar" else " pre-BNG\n curvature", transform=ax.get_xaxis_transform(),
                    ha="left", va="top", fontsize=9.5, color=INK2)
            ax.legend(loc="lower left", fontsize=9.5)
            ax.set_xlabel(xlab)
            ax.set_ylabel("effect after BNG (%), 95% interval")
            ax.grid(axis="x", visible=False)
            ax.set_title(title)
        axs[2].sharey(axs[1])
        fig.tight_layout(w_pad=2.5)
        fig.text(0.01, -0.02, "Main sample, 205 councils; LPA and quarter fixed effects; SE clustered by council. Effect = "
                 "average of event years +1 and +2 (2024 Q3-2026 Q2). B: fixed-length 95% confidence intervals (Rambachan "
                 "and Roth 2023; Armstrong and Kolesar 2018); M = 0 extrapolates a linear pre-trend. C: identified set "
                 "widened by 1.96 SE, treating the largest pre-period change as known (approximate). Every interval "
                 "includes zero; a 5% reduction is excluded only if trends are assumed almost exactly linear.",
                 fontsize=9, color=INK2, va="top", wrap=True)
        save(fig, "fig_h1_honestdid")


# ===========================================================================
# Paper style (Rampling et al. 2024, Conservation Biology): used for figures from 1 Dec 2026 on
# ===========================================================================

SET1 = {"red": "#E41A1C", "blue": "#377EB8", "green": "#4DAF4A", "purple": "#984EA3",
        "orange": "#FF7F00", "brown": "#A65628", "pink": "#F781BF", "grey": "#999999"}
DARKBLUE, LIGHTBLUE = "#2E75B6", "#DEEBF7"
PAPER = {"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
         "font.size": 11, "axes.labelsize": 12, "axes.labelweight": "bold", "axes.titlesize": 12,
         "xtick.labelsize": 11, "ytick.labelsize": 11, "axes.edgecolor": "black", "axes.linewidth": 0.9,
         "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
         "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#E5E5E5",
         "grid.linewidth": 0.8, "figure.facecolor": "white", "axes.facecolor": "white",
         "savefig.facecolor": "white", "legend.frameon": False, "legend.title_fontsize": 11}


def panel_label(ax, s):
    ax.text(-0.12, 1.04, s, transform=ax.transAxes, fontsize=13, fontweight="bold", va="bottom", ha="left")


def fig_m1_supply_mechanisms():
    """(a) Triple-difference event study, minor vs major dwelling decisions, per SD of intensity;
    (b) separate DiDs by application type and outcome, 95% CIs."""
    M = PROC / "supply_mechanisms"
    es = pd.read_csv(M / "event_studies.csv").query("test == 'A decisions: minor vs major (DDD)'")
    sep = pd.read_csv(M / "separate_dids.csv")
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.15, 1]})
        ax = axs[0]
        ax.axhline(0, color="black", lw=0.9)
        ax.axvline(-0.5, color="#BBBBBB", lw=0.9, ls=(0, (3, 3)))
        for r in es.itertuples():
            post = r.e >= 1
            c = SET1["red"] if post else SET1["blue"]
            if r.e == -1:
                ax.plot(r.e, 0, "o", ms=8, mfc="white", mec="black", mew=1)
                continue
            ax.errorbar(r.e, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=8, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.5, capsize=3)
        ax.set_xticks(es.e)
        ax.set_xlabel("Event year (reference = 2022 Q4 to 2023 Q3)")
        ax.set_ylabel("Minor minus major decisions (%)")
        ax.grid(axis="x", visible=False)
        panel_label(ax, "(a)")
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=SET1["blue"], mec="black", label="Before BNG"),
                           Line2D([], [], marker="o", ls="", color=SET1["red"], mec="black", label="After BNG"),
                           Line2D([], [], marker="o", ls="", mfc="white", mec="black", label="Reference year")],
                  loc="upper left")

        ax = axs[1]
        rows = [("minor", "ldec", "Decisions, minor", "%"), ("major", "ldec", "Decisions, major", "%"),
                ("minor", "ext", "Extension share, minor", "pp"), ("major", "ext", "Extension share, major", "pp"),
                ("hh", "ext", "Extension share, householder", "pp"),
                ("minor", "slow", "Over 26 weeks, minor", "pp"), ("major", "slow", "Over 26 weeks, major", "pp")]
        colour = {"minor": SET1["blue"], "major": SET1["orange"], "hh": SET1["grey"]}
        yy = np.arange(len(rows))[::-1]
        for yi, (t, o, lab, _) in zip(yy, rows):
            r = sep[(sep.type == t) & (sep.outcome == o)].iloc[0]
            ax.errorbar(100 * r.beta, yi, xerr=196 * r.se, fmt="o", ms=8, color=colour[t], mec="black", mew=0.6,
                        ecolor=colour[t], elinewidth=1.5, capsize=3)
        ax.axvline(0, color="black", lw=0.9)
        for yl in (4.5, 1.5):
            ax.axhline(yl, color="#CCCCCC", lw=0.8)
        ax.set_yticks(yy)
        ax.set_yticklabels([f"{lab} ({u})" for _, _, lab, u in rows])
        ax.set_xlabel("Effect per SD of BNG intensity (95% CI)")
        ax.grid(axis="y", visible=False)
        panel_label(ax, "(b)")
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=colour[k], mec="black", label=l)
                           for k, l in [("minor", "Minor dwellings"), ("major", "Major dwellings"),
                                        ("hh", "Householder (exempt)")]],
                  title="Application type", loc="upper left", bbox_to_anchor=(1.02, 1.0))
        fig.tight_layout(w_pad=3)
        save(fig, "fig_m1_supply_mechanisms")


def fig_m2_major_delays():
    """(a) Event study of the major-minus-householder late share per SD of intensity;
    (b) separate DiDs of late shares by application type, 95% CIs (paper style)."""
    M = PROC / "major_delays"
    es = pd.read_csv(M / "event_study.csv").sort_values("e")
    sep = pd.read_csv(M / "separate_dids.csv")
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13, 5.0), gridspec_kw={"width_ratios": [1.15, 1]})
        ax = axs[0]
        ax.axhline(0, color="black", lw=0.9)
        ax.axvline(-0.5, color="#BBBBBB", lw=0.9, ls=(0, (3, 3)))
        for r in es.itertuples():
            if r.e == -1:
                ax.plot(r.e, 0, "o", ms=8, mfc="white", mec="black", mew=1)
                continue
            c = SET1["red"] if r.e >= 1 else SET1["blue"]
            ax.errorbar(r.e, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=8, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.5, capsize=3)
        ax.set_xticks(es.e)
        ax.set_xlabel("Event year (reference = 2022 Q4 to 2023 Q3)")
        ax.set_ylabel("Major minus householder late share (pp)")
        ax.grid(axis="x", visible=False)
        panel_label(ax, "(a)")
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=SET1["blue"], mec="black", label="Before BNG"),
                           Line2D([], [], marker="o", ls="", color=SET1["red"], mec="black", label="After BNG"),
                           Line2D([], [], marker="o", ls="", mfc="white", mec="black", label="Reference year")],
                  loc="lower right")

        ax = axs[1]
        rows = [("major", "late", "Late share, major"), ("minor", "late", "Late share, minor"),
                ("hh", "late", "Late share, householder"), ("major", "pa_late", "Late on extension, major")]
        colour = {"major": SET1["orange"], "minor": SET1["blue"], "hh": SET1["grey"]}
        yy = np.arange(len(rows))[::-1]
        for yi, (t, o, _) in zip(yy, rows):
            r = sep[(sep.type == t) & (sep.outcome == o)].iloc[0]
            ax.errorbar(100 * r.beta, yi, xerr=196 * r.se, fmt="o", ms=8, color=colour[t], mec="black", mew=0.6,
                        ecolor=colour[t], elinewidth=1.5, capsize=3)
        ax.axvline(0, color="black", lw=0.9)
        ax.set_yticks(yy)
        ax.set_yticklabels([lab for _, _, lab in rows])
        ax.set_xlabel("Effect per SD of BNG intensity, pp (95% CI)")
        ax.grid(axis="y", visible=False)
        ax.set_ylim(-0.6, len(rows) - 0.4)
        panel_label(ax, "(b)")
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=colour[k], mec="black", label=l)
                           for k, l in [("major", "Major dwellings"), ("minor", "Minor dwellings"),
                                        ("hh", "Householder (exempt)")]],
                  title="Application type", loc="upper left", bbox_to_anchor=(1.02, 1.0))
        fig.tight_layout(w_pad=3)
        save(fig, "fig_m2_major_delays")


def fig_m3_dwelling_hh_ddd():
    """(a) Event study of dwelling minus householder decisions per SD of intensity;
    (b) triple difference and separate DiDs, decisions and grant rates, 95% CIs (paper style)."""
    M = PROC / "dwelling_hh_ddd"
    es = pd.read_csv(M / "event_studies.csv").query("test == 'log(1 + decisions), dwellings vs householder'").sort_values("e")
    ddd = pd.read_csv(M / "ddd_results.csv").set_index("test")
    sep = pd.read_csv(M / "separate_dids.csv")
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13, 5.0), gridspec_kw={"width_ratios": [1.15, 1]})
        ax = axs[0]
        ax.axhline(0, color="black", lw=0.9)
        ax.axvline(-0.5, color="#BBBBBB", lw=0.9, ls=(0, (3, 3)))
        for r in es.itertuples():
            if r.e == -1:
                ax.plot(r.e, 0, "o", ms=8, mfc="white", mec="black", mew=1)
                continue
            c = SET1["red"] if r.e >= 1 else SET1["blue"]
            ax.errorbar(r.e, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=8, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.5, capsize=3)
        ax.set_xticks(es.e)
        ax.set_xlabel("Event year (reference = 2022 Q4 to 2023 Q3)")
        ax.set_ylabel("Dwelling minus householder decisions (%)")
        ax.grid(axis="x", visible=False)
        panel_label(ax, "(a)")
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=SET1["blue"], mec="black", label="Before BNG"),
                           Line2D([], [], marker="o", ls="", color=SET1["red"], mec="black", label="After BNG"),
                           Line2D([], [], marker="o", ls="", mfc="white", mec="black", label="Reference year")],
                  loc="upper left")

        ax = axs[1]
        g = lambda t, y: sep[(sep.type == t) & (sep.outcome == y)].iloc[0]  # noqa: E731
        rows = [(ddd.loc["log(1 + decisions), dwellings vs householder"], "Decisions: dwellings minus householder", "ddd"),
                (g("dw", "ldec"), "Decisions: dwellings", "dw"), (g("hh", "ldec"), "Decisions: householder", "hh"),
                (ddd.loc["grant rate, dwellings vs householder"], "Grant rate: dwellings minus householder", "ddd"),
                (g("dw", "grate"), "Grant rate: dwellings", "dw"), (g("hh", "grate"), "Grant rate: householder", "hh")]
        colour = {"ddd": SET1["purple"], "dw": SET1["orange"], "hh": SET1["grey"]}
        yy = np.arange(len(rows))[::-1]
        for yi, (r, _, k) in zip(yy, rows):
            ax.errorbar(100 * r["beta"], yi, xerr=196 * r["se"], fmt="o", ms=8, color=colour[k], mec="black",
                        mew=0.6, ecolor=colour[k], elinewidth=1.5, capsize=3)
        ax.axvline(0, color="black", lw=0.9)
        ax.axhline(2.5, color="#CCCCCC", lw=0.8)
        ax.set_yticks(yy)
        ax.set_yticklabels([lab for _, lab, _ in rows])
        ax.set_xlabel("Effect per SD of BNG intensity, % or pp (95% CI)")
        ax.grid(axis="y", visible=False)
        panel_label(ax, "(b)")
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=colour[k], mec="black", label=l)
                           for k, l in [("ddd", "Triple difference"), ("dw", "Dwellings (BNG-liable)"),
                                        ("hh", "Householder (exempt)")]],
                  title="Estimate", loc="upper left", bbox_to_anchor=(1.02, 1.0))
        fig.tight_layout(w_pad=3)
        save(fig, "fig_m3_dwelling_hh_ddd")


def fig_m4_dose_response():
    """Dwelling minus householder decisions by BNG intensity quintile (relative to the lowest),
    after BNG and in the 2021-23 placebo window, with the linear fit; 95% CIs (paper style)."""
    M = PROC / "dwelling_hh_ddd"
    t = pd.read_csv(M / "dose_response.csv")
    tests = pd.read_csv(M / "dose_response_tests.csv").iloc[0]
    with plt.rc_context(PAPER):
        fig, ax = plt.subplots(figsize=(8.5, 5.2))
        ax.axhline(0, color="black", lw=0.9)
        xs = np.linspace(t.mean_I_sd.min() - 0.1, t.mean_I_sd.max() + 0.1, 50)
        ax.plot(xs, 100 * tests.slope_per_sd * (xs - t.mean_I_sd.iloc[0]), color=SET1["purple"], lw=1.6,
                ls=(0, (5, 3)), zorder=1)
        for r in t.itertuples():
            ax.errorbar(r.mean_I_sd - 0.04, 100 * r.placebo_beta, yerr=196 * r.placebo_se, fmt="o", ms=8,
                        mfc="white", mec=SET1["blue"], ecolor=SET1["blue"], elinewidth=1.4, capsize=3, mew=1.4)
            ax.errorbar(r.mean_I_sd + 0.04, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=9, color=SET1["red"],
                        mec="black", mew=0.6, ecolor=SET1["red"], elinewidth=1.6, capsize=3)
        ax.set_xticks(t.mean_I_sd)
        ax.set_xticklabels([f"Q{q}\n({x:+.1f})" for q, x in zip(t.quintile, t.mean_I_sd)])
        ax.set_xlabel("BNG intensity quintile (mean, SD units)")
        ax.set_ylabel("Dwelling minus householder\ndecisions vs lowest quintile (%)")
        ax.grid(axis="x", visible=False)
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=SET1["red"], mec="black", label="After BNG (2024 Q3 on)"),
                           Line2D([], [], marker="o", ls="", mfc="white", mec=SET1["blue"], mew=1.4,
                                  label="Placebo: 2021-23, before BNG"),
                           Line2D([], [], color=SET1["purple"], ls=(0, (5, 3)),
                                  label=f"Linear fit: {100 * tests.slope_per_sd:+.1f}% per SD "
                                        f"(SE {100 * tests.slope_se:.1f})")],
                  loc="upper left", bbox_to_anchor=(1.02, 1.0))
        fig.tight_layout()
        save(fig, "fig_m4_dose_response")


def fig_m5_ddd_robustness():
    """(a) Event studies by application type: dwellings vs householder, per SD of intensity;
    (b) HonestDiD smoothness bounds for the triple difference (paper style)."""
    M = PROC / "dwelling_hh_ddd"
    ev = pd.read_csv(M / "event_by_type.csv")
    sd = pd.read_csv(M / "honest_sd.csv")
    summ = pd.read_csv(M / "honest_summary.csv").iloc[0]
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13, 5.0), gridspec_kw={"width_ratios": [1.2, 1]})
        ax = axs[0]
        ax.axhline(0, color="black", lw=0.9)
        ax.axvspan(-0.5, 0.5, color="#EEEEEE", lw=0, zorder=0)
        for t, c, off, lab in [("dw", SET1["orange"], -0.12, "Dwellings (BNG-liable)"),
                               ("hh", SET1["grey"], 0.12, "Householder (exempt)")]:
            x = ev[ev.type == t].sort_values("e")
            ax.errorbar(x.e + off, 100 * x.beta, yerr=196 * x.se, fmt="o", ms=7.5, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.4, capsize=2.5, label=lab)
        ax.set_xticks(sorted(ev.e.unique()))
        ax.set_xlabel("Event year (reference = 2022 Q4 to 2023 Q3; grey = transition)")
        ax.set_ylabel("Decisions per SD of BNG intensity (%)")
        ax.grid(axis="x", visible=False)
        ax.legend(loc="lower left")
        panel_label(ax, "(a)")

        ax = axs[1]
        ax.axhline(0, color="black", lw=0.9)
        for thr, lab in [(-2, "2% fall"), (-5, "5% fall")]:
            ax.axhline(thr, color=SET1["red"], lw=1, ls=(0, (4, 3)))
            ax.text(3.05, thr - 0.4, lab, ha="right", va="top", fontsize=10, color=SET1["red"])
        x = 100 * sd.M
        ax.errorbar(x, 100 * (sd.lb + sd.ub) / 2, yerr=100 * (sd.ub - sd.lb) / 2, fmt="none", ecolor=DARKBLUE,
                    elinewidth=7, alpha=0.6)
        ax.plot(x, 100 * sd.estimate, "o", ms=6, color=DARKBLUE, mec="black", mew=0.6)
        ax.axvline(100 * summ.M_benchmark, color="black", lw=0.9, ls=(0, (2, 2)))
        ax.text(100 * summ.M_benchmark + 0.05, 0.97, "pre-BNG\ncurvature", transform=ax.get_xaxis_transform(),
                va="top", fontsize=10)
        ax.set_xlabel("M: allowed bend in the trend (pp per year$^2$)")
        ax.set_ylabel("Effect after BNG, 95% interval (%)")
        ax.grid(axis="x", visible=False)
        panel_label(ax, "(b)")
        fig.tight_layout(w_pad=3)
        save(fig, "fig_m5_ddd_robustness")


def fig_l1_gainsite_landcover():
    """(a) Pre-specified land-cover outcomes 2021-2025: gain sites minus matched control discs, and the
    250-750 m ring (placebo); (b) post-hoc transitions by registration cohort. 95% CIs (paper style)."""
    M = PROC / "landcover"
    r = pd.read_csv(M / "landcover_results.csv")
    r = r[r["sample"] == "main: registered by Jun 2025"]
    t = pd.read_csv(M / "posthoc_transitions_ci.csv")
    labels = {"O1_any_change": "Any change of type", "O2_habitat_gain": "Farmland to habitat",
              "O3_woodland_gain": "Gain of woodland", "O4_loss": "Loss of semi-natural"}
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13.5, 5.0), gridspec_kw={"width_ratios": [1, 1.1]})
        ax = axs[0]
        yy = np.arange(len(labels))[::-1]
        for area, c, off in [("site", DARKBLUE, 0.16), ("ring 250-750 m (placebo)", "#9DC3E6", -0.16)]:
            x = r[r.area == area].set_index("outcome").loc[list(labels)]
            ax.errorbar(100 * x["diff"], yy + off, xerr=100 * (x.ci95_hi - x["diff"]), fmt="o", ms=8, color=c,
                        mec="black", mew=0.6, ecolor=c, elinewidth=1.6, capsize=3,
                        label="Gain site" if area == "site" else "Ring 250-750 m (placebo)")
        ax.axvline(0, color="black", lw=0.9)
        ax.set_yticks(yy)
        ax.set_yticklabels(list(labels.values()))
        ax.set_xlabel("Site minus controls (% of area, 95% CI)")
        ax.grid(axis="y", visible=False)
        ax.legend(loc="lower right")
        panel_label(ax, "(a)")

        ax = axs[1]
        names = ["arable to improved grassland", "improved grassland to neutral grassland",
                 "improved grassland to arable", "any to woodland", "arable or grassland to built"]
        short = ["Arable to grassland", "Improved to neutral grassland", "Grassland to arable", "To woodland",
                 "To built land"]
        yy = np.arange(len(names))[::-1]
        for grp, c, off, lab in [("2024", DARKBLUE, 0.16, "Registered 2024"),
                                 ("2025 H1", "#9DC3E6", -0.16, "Registered Jan-Jun 2025")]:
            x = t[t["sample"] == grp].set_index("transition").loc[names]
            ax.errorbar(100 * x["diff"], yy + off, xerr=196 * x.se, fmt="o", ms=8, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.6, capsize=3, label=lab)
        ax.axvline(0, color="black", lw=0.9)
        ax.set_yticks(yy)
        ax.set_yticklabels(short)
        ax.set_xlabel("Site minus controls (% of area, 95% CI)")
        ax.grid(axis="y", visible=False)
        ax.legend(loc="lower right")
        panel_label(ax, "(b)")
        fig.tight_layout(w_pad=3)
        save(fig, "fig_l1_gainsite_landcover")


def fig_n1_newbuild_premium():
    """(a) Event study of the new-build premium per SD of BNG intensity; (b) pooled estimates and checks.
    95% CIs (paper style)."""
    M = PROC / "newbuild_ddd"
    es = pd.read_csv(M / "event_study.csv").sort_values("e")
    t = pd.read_csv(M / "results.csv").set_index("check")
    with plt.rc_context(PAPER):
        fig, axs = plt.subplots(1, 2, figsize=(13, 5.0), gridspec_kw={"width_ratios": [1, 1.1]})
        ax = axs[0]
        ax.axhline(0, color="black", lw=0.9)
        ax.axvline(-0.5, color="#BBBBBB", lw=0.9, ls=(0, (3, 3)))
        for r in es.itertuples():
            if r.e == -1:
                ax.plot(r.e, 0, "o", ms=8, mfc="white", mec="black", mew=1)
                continue
            c = SET1["red"] if r.e >= 1 else SET1["blue"]
            ax.errorbar(r.e, 100 * r.beta, yerr=196 * r.se, fmt="o", ms=8, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.5, capsize=3)
        ax.set_xticks(es.e)
        ax.set_xlabel("Event year (reference = 2022 Q4 to 2023 Q3)")
        ax.set_ylabel("New-build premium per SD of intensity (%)")
        ax.grid(axis="x", visible=False)
        ax.legend(handles=[Line2D([], [], marker="o", ls="", color=SET1["blue"], mec="black", label="Before BNG"),
                           Line2D([], [], marker="o", ls="", color=SET1["red"], mec="black", label="After BNG"),
                           Line2D([], [], marker="o", ls="", mfc="white", mec="black", label="Reference year")],
                  loc="lower right")
        panel_label(ax, "(a)")

        ax = axs[1]
        post = es[es.e == 1].iloc[0]
        rows = [("Pooled: post vs all pre-BNG years", t.loc["main (end 2025 Q2)"], SET1["purple"]),
                ("Pooled, sample ending 2024 Q4", t.loc["end 2024 Q4"], SET1["purple"]),
                ("Pooled, without nutrient-neutrality councils", t.loc["drop nutrient-neutrality councils"], SET1["purple"]),
                ("Post vs reference year (event year +1)", {"beta": post.beta, "se": post.se}, SET1["red"]),
                ("Placebo: 2021-23, before BNG", t.loc["placebo 2021-23 (pre-BNG sales)"], SET1["grey"])]
        yy = np.arange(len(rows))[::-1]
        for yi, (_, r, c) in zip(yy, rows):
            ax.errorbar(100 * r["beta"], yi, xerr=196 * r["se"], fmt="o", ms=8, color=c, mec="black", mew=0.6,
                        ecolor=c, elinewidth=1.5, capsize=3)
        ax.axvline(0, color="black", lw=0.9)
        ax.set_yticks(yy)
        ax.set_yticklabels([lab for lab, _, _ in rows])
        ax.set_xlabel("New-build premium per SD of intensity, % (95% CI)")
        ax.grid(axis="y", visible=False)
        panel_label(ax, "(b)")
        fig.tight_layout(w_pad=3)
        save(fig, "fig_n1_newbuild_premium")


def main():
    for f in [fig_s1_intensity_map, fig_s2_intensity_method, fig_s3_planning_event_study, fig_s4_robustness,
              fig_s5_grant_rates, fig_s6_wales_sdid, fig_d1_sites_map, fig_d2_ring_design,
              fig_d3_stacked_event_study, fig_d4_estimates, fig_d5_cs_event_study, fig_b1_ebird,
              fig_p1_proposal_map, fig_a1_application_rush, fig_w1_wales_map, fig_w2_wales_sdid,
              fig_h1_honestdid, fig_m1_supply_mechanisms,
              fig_m2_major_delays, fig_m3_dwelling_hh_ddd,
              fig_m4_dose_response, fig_m5_ddd_robustness,
              fig_l1_gainsite_landcover, fig_n1_newbuild_premium]:
        f()


if __name__ == "__main__":
    which = sys.argv[1:] or None
    if which:
        for name in which:
            globals()[name]()
    else:
        main()
