"""LaTeX tables for the written report, built from saved results (no number typed by hand).

Run from the Pipeline folder, after the analysis scripts:
    python src/report_latex.py

Outputs (output/tables/): tab_supply_ddd.tex, tab_supply_bounds.tex, tab_supply_mechanisms.tex,
tab_demand_prices.tex, tab_demand_mechanisms.tex. Each needs \\usepackage{booktabs, threeparttable}.
Every table is checked to be narrower than a default A4 article text block (12.2 cm), by measuring
each cell's text in a Times font at the table's font size (see check_width).
Stars: * p<0.10, ** p<0.05, *** p<0.01 (two-sided, normal approximation).
"""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

P = config.PROCESSED_DIR
G = P / "gainsites"
TAG = "2026-11-06_sites"
OUT = config.REPO_ROOT / "output" / "tables"
TEXTWIDTH_CM = 12.2           # default LaTeX article, a4paper, 10 pt (345 pt)


def stars(p):
    return "^{***}" if p < 0.01 else "^{**}" if p < 0.05 else "^{*}" if p < 0.10 else ""


def pval(b, s):
    return 2 * (1 - norm.cdf(abs(b / s))) if s > 0 else np.nan


def est(b, s, k=100, d=1):
    """Coefficient with stars, scaled by k (100: % or pp)."""
    return f"${k * b:.{d}f}{stars(pval(b, s))}$"


def sep(s, k=100, d=1):
    return f"$({k * s:.{d}f})$"


def ci(lo, hi, k=100, d=1):
    return f"$[{k * lo:.{d}f},\\ {k * hi:.{d}f}]$"


def num(x, d=2):
    return f"${x:.{d}f}$"


def head(caption, label, cols, size=r"\footnotesize", colsep="4pt"):
    return [r"\begin{table}[htbp]", r"\centering", r"\begin{threeparttable}", f"\\caption{{{caption}}}",
            f"\\label{{{label}}}", size, f"\\setlength{{\\tabcolsep}}{{{colsep}}}", f"\\begin{{tabular}}{{{cols}}}",
            r"\toprule"]


def foot(notes):
    return [r"\bottomrule", r"\end{tabular}", r"\begin{tablenotes}[flushleft]\footnotesize",
            r"\item \textit{Notes:} " + notes, r"\item $^{*}$ $p<0.10$, $^{**}$ $p<0.05$, $^{***}$ $p<0.01$.",
            r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}"]


# ---------------------------------------------------------------------------
# Width check: measure every cell in a Times font at the table's size
# ---------------------------------------------------------------------------

def _plain(cell):
    c = re.sub(r"\\(textit|textbf|emph)\{([^}]*)\}", r"\2", cell)
    c = c.replace(r"\ ", " ").replace(r"\%", "%").replace(r"\times", "x").replace(r"\hat", "")
    c = re.sub(r"\^\{(\**)\}", r"\1", c)
    c = re.sub(r"\\[a-zA-Z]+", "", c)
    return c.replace("$", "").replace("{", "").replace("}", "").replace("--", "-").strip()


def check_width(lines, pt=8.0, colsep_pt=4.0):
    """Width of the tabular in cm: max text width per column + 2 x tabcolsep per column.
    Multicolumn cells are skipped (they are short headers spanning wide columns)."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family=["Times New Roman", "Times", "DejaVu Serif"])
    body, inside = [], False
    for ln in lines:
        if ln.startswith(r"\begin{tabular}"):
            inside = True
            continue
        if ln.startswith(r"\end{tabular}"):
            break
        if inside and "&" in ln and "multicolumn" not in ln:
            body.append([_plain(c) for c in ln.replace(r"\\", "").split("&")])
    ncol = max(len(r) for r in body)
    widths = np.zeros(ncol)
    for r in body:
        for j, c in enumerate(r):
            if c:
                w = TextPath((0, 0), c, size=pt, prop=fp).get_extents().width   # in points
                widths[j] = max(widths[j], w)
    total_pt = widths.sum() + 2 * colsep_pt * ncol
    return total_pt / 72.27 * 2.54


def write(name, lines, pt=8.0, colsep_pt=4.0):
    w = check_width(lines, pt, colsep_pt)
    assert w <= TEXTWIDTH_CM, f"{name}: {w:.1f} cm is wider than {TEXTWIDTH_CM} cm"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(lines) + "\n")
    print(f"wrote {name}: width {w:.1f} cm (limit {TEXTWIDTH_CM})")


# ---------------------------------------------------------------------------
# 1 Supply: dwellings vs householder
# ---------------------------------------------------------------------------

def supply_ddd():
    D = P / "dwelling_hh_ddd"
    t = pd.read_csv(D / "ddd_results.csv").set_index("test")
    dd, gr = t.iloc[0], t.iloc[1]
    s = pd.read_csv(D / "separate_dids.csv").set_index(["type", "outcome"])
    sh = pd.read_csv(D / "short_post.csv").iloc[0]
    dw, hh = s.loc[("dw", "ldec")], s.loc[("hh", "ldec")]
    cols = [dw, hh, dd, sh, gr]
    L = head("BNG intensity and planning decisions: dwellings versus householder applications",
             "tab:supply_ddd", "l c c c c c")
    L += [r" & \multicolumn{2}{c}{Separate DiD} & \multicolumn{3}{c}{Triple difference} \\",
          r"\cmidrule(lr){2-3} \cmidrule(lr){4-6}",
          r" & (1) & (2) & (3) & (4) & (5) \\",
          r" & Dwellings & Householder & Dw.\ $-$ hh. & To 2024 Q4 & Grant rate \\", r"\midrule",
          "Effect per SD of intensity & " + " & ".join(est(c.beta, c.se) for c in cols) + r" \\",
          " & " + " & ".join(sep(c.se) for c in cols) + r" \\",
          "95\\% CI & " + " & ".join(ci(c.beta - 1.96 * c.se, c.beta + 1.96 * c.se) for c in cols) + r" \\",
          r"\addlinespace",
          f"Pre-trend test, $p$ & -- & -- & {num(dd.pretrend_p)} & -- & {num(gr.pretrend_p)} \\\\",
          f"Placebo 2021--23 & -- & -- & {est(dd.placebo_beta, dd.placebo_se)} & -- & {est(gr.placebo_beta, gr.placebo_se)} \\\\",
          f" & & & {sep(dd.placebo_se)} & & {sep(gr.placebo_se)} \\\\",
          f"Without NN councils & -- & -- & {est(dd.drop_nn_beta, dd.drop_nn_se)} & -- & {est(gr.drop_nn_beta, gr.drop_nn_se)} \\\\",
          f" & & & {sep(dd.drop_nn_se)} & & {sep(gr.drop_nn_se)} \\\\",
          r"\addlinespace",
          r"Council $\times$ quarter FE & No & No & Yes & Yes & Yes \\",
          f"Observations & {int(dw.n_obs):,} & {int(hh.n_obs):,} & {int(dd.n_obs):,} & {int(sh.n_obs):,} & {int(gr.n_obs):,} \\\\"]
    L += foot("205 councils (main sample), quarterly 2015 Q1--2026 Q2; 2023 Q4--2024 Q2 dropped as transition; "
              "post from 2024 Q3. Intensity standardised across councils. Columns (1)--(4): "
              r"$\log(1+\text{decisions})$, effects $\times 100$ ($\approx$\%); column (5): grant rate in percentage "
              "points, weighted by decisions. Columns (1)--(2) include council and quarter fixed effects; (3)--(5) stack "
              r"dwelling and householder rows with council $\times$ quarter, council $\times$ type and type $\times$ "
              "quarter fixed effects. (4) ends the sample in 2024 Q4, before the December 2024 NPPF and the April 2025 "
              "householder fee rise. Pre-trend: joint test of event-year coefficients before BNG. Placebo: fake post "
              "period 2021 Q1--2023 Q3 on pre-BNG quarters. NN: nutrient-neutrality councils. Standard errors "
              "clustered by council in parentheses.")
    write("tab_supply_ddd.tex", L)


# ---------------------------------------------------------------------------
# 2 Supply: HonestDiD bounds
# ---------------------------------------------------------------------------

def supply_bounds():
    sd1 = pd.read_csv(P / "honestdid" / "sd_flci.csv").query("outcome == 'log(1+dwelling decisions)'").set_index("M")
    rm1 = pd.read_csv(P / "honestdid" / "rm_bounds.csv").query("outcome == 'log(1+dwelling decisions)'").set_index("Mbar")
    sd2 = pd.read_csv(P / "dwelling_hh_ddd" / "honest_sd.csv").set_index("M")
    rm2 = pd.read_csv(P / "dwelling_hh_ddd" / "honest_rm.csv").set_index("Mbar")
    b1 = pd.read_csv(P / "honestdid" / "summary.csv").iloc[0]
    b2 = pd.read_csv(P / "dwelling_hh_ddd" / "honest_summary.csv").iloc[0]
    L = head("Sensitivity to violations of parallel trends (Rambachan and Roth, 2023)", "tab:supply_bounds",
             "l c c", size=r"\footnotesize")
    L += [r" & (1) Intensity DiD & (2) Dwellings $-$ householder \\", r"\midrule",
          r"\multicolumn{3}{l}{\textit{A. Smoothness: the trend may bend by $M$ pp per year$^2$}} \\"]
    for M in [0, 0.0025, 0.005, 0.01, 0.02]:
        r1, r2 = sd1.loc[M], sd2.loc[M]
        L.append(f"$M = {100 * M:.2f}$ & {ci(r1.lb, r1.ub)} & {ci(r2.lb, r2.ub)} \\\\")
    L.append(f"Pre-BNG curvature (benchmark) & {num(100 * b1.M_benchmark_max_pre_2nd_diff)} & {num(100 * b2.M_benchmark)} \\\\")
    L += [r"\addlinespace",
          r"\multicolumn{3}{l}{\textit{B. Relative magnitudes: post change $\le \bar M \times$ largest pre change}} \\"]
    for Mb in [0, 0.5, 1, 2]:
        r1, r2 = rm1.loc[Mb], rm2.loc[Mb]
        L.append(f"$\\bar M = {Mb:g}$ & {ci(r1.ci_lo_approx, r1.ci_hi_approx)} & {ci(r2.ci_lo_approx, r2.ci_hi_approx)} \\\\")
    L += [r"\addlinespace",
          f"Estimate vs reference year & {est(b1.naive_theta, b1.naive_se)} & {est(b2.naive_theta, b2.naive_se)} \\\\",
          f" & {sep(b1.naive_se)} & {sep(b2.naive_se)} \\\\"]
    L += foot("95\\% intervals for the average effect in the two years after BNG (2024 Q3--2026 Q2), per SD of "
              r"intensity, $\log(1+\text{dwelling decisions})\times 100$, relative to the year before BNG "
              "(2022 Q4--2023 Q3). Panel A: fixed-length confidence intervals (Armstrong and Kolesar, 2018); $M = 0$ "
              "extrapolates a linear pre-trend. Panel B: identified set widened by 1.96 standard errors, treating the "
              "largest pre-period change as known (approximate). Column (2) is the triple difference of Table "
              r"\ref{tab:supply_ddd}, with the transition year kept as its own event year.")
    write("tab_supply_bounds.tex", L)


# ---------------------------------------------------------------------------
# 3 Supply mechanisms
# ---------------------------------------------------------------------------

def supply_mechanisms():
    a = pd.read_csv(P / "supply_mechanisms" / "ddd_results.csv").set_index("test")
    mm = a.loc["A decisions: minor vs major (DDD)"]
    ext = a.loc["B1 extension share: minor vs householder (DDD)"]
    late = pd.read_csv(P / "major_delays" / "ddd_main.csv").iloc[0]
    dr = pd.read_csv(P / "dwelling_hh_ddd" / "dose_response_tests.csv").iloc[0]
    L = head("Supply mechanisms: small sites, dose-response and decision times", "tab:supply_mech", "l c c c c")
    L += [r" & (1) & (2) & (3) & (4) \\",
          r" & Minor $-$ major & Dose slope & Extensions & Late, major \\", r"\midrule",
          f"Effect per SD of intensity & {est(mm.beta, mm.se)} & {est(dr.slope_per_sd, dr.slope_se)} & "
          f"{est(ext.beta, ext.se)} & {est(late.beta, late.se)} \\\\",
          f" & {sep(mm.se)} & {sep(dr.slope_se)} & {sep(ext.se)} & {sep(late.se)} \\\\",
          f"95\\% CI & {ci(mm.ci95_lo, mm.ci95_hi)} & {ci(dr.slope_per_sd - 1.96 * dr.slope_se, dr.slope_per_sd + 1.96 * dr.slope_se)} & "
          f"{ci(ext.ci95_lo, ext.ci95_hi)} & {ci(late.ci95_lo, late.ci95_hi)} \\\\", r"\addlinespace",
          f"Pre-trend test, $p$ & {num(mm.pretrend_p)} & -- & {num(ext.pretrend_p)} & {num(late.pretrend_p, 3)} \\\\",
          f"Placebo 2021--23 & {est(mm.placebo_beta, mm.placebo_se)} & {est(dr.placebo_slope_per_sd, dr.placebo_slope_se)} & "
          f"{est(ext.placebo_beta, ext.placebo_se)} & {est(late.placebo_beta, late.placebo_se)} \\\\",
          f" & {sep(mm.placebo_se)} & {sep(dr.placebo_slope_se)} & {sep(ext.placebo_se)} & {sep(late.placebo_se)} \\\\",
          f"Without NN councils & {est(mm.drop_nn_beta, mm.drop_nn_se)} & -- & {est(ext.drop_nn_beta, ext.drop_nn_se)} & "
          f"{est(late.drop_nn_beta, late.drop_nn_se)} \\\\",
          f" & {sep(mm.drop_nn_se)} & & {sep(ext.drop_nn_se)} & {sep(late.drop_nn_se)} \\\\", r"\addlinespace",
          f"Holm-adjusted $p$ & {num(mm.p_holm)} & -- & {num(ext.p_holm)} & -- \\\\",
          f"Observations & {int(mm.n_obs):,} & {int(a.iloc[0].n_obs):,} & {int(ext.n_obs):,} & {int(late.n_obs):,} \\\\"]
    L += foot(r"Triple differences with council $\times$ quarter, council $\times$ type and type $\times$ quarter fixed "
              "effects; 205 councils; standard errors clustered by council. (1) $\\log(1+\\text{decisions})$, minor vs major "
              "dwellings ($\\times 100$). (2) Slope of the dwelling-minus-householder effect across intensity quintiles "
              "(GLS through the lowest quintile; placebo = same on 2021--23). (3) Share of minor-dwelling decisions made "
              "under an extension of time, minus householder (pp). (4) Share of major-dwelling decisions not made in "
              "time (13 weeks or the agreed extension), minus householder (pp); a confirmatory test of an exploratory "
              "result. Holm correction across the two main tests, (1) and (3).")
    write("tab_supply_mechanisms.tex", L)


# ---------------------------------------------------------------------------
# 4 Demand: prices near gain sites
# ---------------------------------------------------------------------------

def demand_prices():
    t1 = pd.read_csv(G / f"t1_ring_did_{TAG}.csv").iloc[0]
    t2 = pd.read_csv(G / f"t2_stacked_{TAG}.csv").set_index("spec")
    t4 = pd.read_csv(G / f"t4_sdid_{TAG}.csv").iloc[0]
    t5 = pd.read_csv(G / f"t5_epc_{TAG}.csv").set_index("spec")
    rp = pd.read_csv(G / f"repeat_sales_{TAG}.csv").set_index("check").loc["1 main"]
    rs = pd.read_csv(G / f"repeat_sales_posthoc_nodrift_{TAG}.csv").set_index("diag").loc["no drift: main"]
    me = pd.read_csv(G / f"mechanisms_{TAG}.csv").query("drift == False and version == 'main'").set_index(["split", "group"])
    wb = pd.read_csv(G / f"mechanisms_S2_wildboot_{TAG}.csv").iloc[0]
    sdid_se = float(np.hypot(t4.se, t4.tau_sd_40_draws))

    def eq(b, s):
        return "Yes" if (b - 1.645 * s > -0.03 and b + 1.645 * s < 0.03) else "No"

    a = t2.iloc[0]
    f = t2.loc[t2.index.str.startswith("1f")].iloc[0]
    e2 = t5.loc[t5.index.str.startswith("2a-ii")].iloc[0]
    pm = t5.loc[t5.index.str.startswith("2b")].iloc[0]
    rows = [("\\textit{A. Price level designs}", None),
            ("Ring DiD, urban fringe", (t1.beta, t1.se, f"{int(t1.sites)}")),
            ("Stacked DiD, later sites as controls", (a.beta, a.se, f"{int(a.treated_sites)}")),
            ("\\quad Works start as the date", (f.beta, f.se, f"{int(f.treated_sites)}")),
            ("Synthetic DiD, mean of 40 draws", (t4.tau_mean_40_draws, sdid_se, f"{int(t4.n_treated)}")),
            ("EPC housing controls", (e2.beta, e2.se, f"{int(e2.sites)}")),
            ("Price per m$^2$", (pm.beta, pm.se, f"{int(pm.sites)}")),
            ("\\textit{B. Repeat sales (same home)}", None),
            ("Preferred", (rs.beta, rs.se, f"{int(rs.sites_with_treated)}")),
            ("\\quad Pre-specified (placebo fails)", (rp.beta, rp.se, f"{int(rp.sites_with_treated)}")),
            ("\\quad Sites of 20 ha or more", (me.loc[("S1", "large"), "beta"], me.loc[("S1", "large"), "se"],
                                                f"{int(me.loc[('S1', 'large'), 'sites_with_treated'])}")),
            ("\\quad Woodland, heath or wetland", (wb.beta, None, f"{int(wb.treated_clusters)}")),
            ("\\quad Homes within 250 m", (me.loc[("S5", "b0"), "beta"], me.loc[("S5", "b0"), "se"],
                                           f"{int(me.loc[('S5', 'b0'), 'sites_with_treated'])}"))]
    L = head("House prices near registered gain sites", "tab:demand_prices", "l c c c c")
    L += [r" & Estimate & 95\% CI & Within $\pm3\%$ & Sites \\", r"\midrule"]
    for lab, v in rows:
        if v is None:
            L.append(f"\\multicolumn{{5}}{{l}}{{{lab}}} \\\\")
            continue
        b, s, n = v
        if s is None:                                    # wild cluster bootstrap interval
            L.append(f"{lab} & ${100 * b:.1f}$ & {ci(wb.ci95_lo, wb.ci95_hi)} & "
                     f"{'Yes' if wb.tost_3pct_wcr else 'No'} & {n} \\\\")
            continue
        L.append(f"{lab} & {est(b, s)} & {ci(b - 1.96 * s, b + 1.96 * s)} & {eq(b, s)} & {n} \\\\")
        L.append(f" & {sep(s)} & & & \\\\")
    L += foot("Effect of gain-site registration on the price of homes within 1 km (\\%, log points $\\times 100$), "
              "against 2--4 km from the same site (Panel A, ring and stacked designs) or never-treated donors (synthetic "
              "DiD). Panel B compares the change in price of the same home between two sales straddling registration; "
              "the preferred specification drops the ring-specific trend after the pre-specified placebo failed. "
              "Within $\\pm3\\%$: 90\\% CI inside $\\pm3\\%$ (two one-sided tests). Woodland, heath or wetland: wild "
              "cluster bootstrap interval (18 treated sites). Sites: sites contributing treated observations. "
              "Standard errors clustered by site in parentheses.")
    write("tab_demand_prices.tex", L)


# ---------------------------------------------------------------------------
# 5 Demand mechanisms: land cover and the new-build premium
# ---------------------------------------------------------------------------

def demand_mechanisms():
    lc = pd.read_csv(P / "landcover" / "landcover_results.csv")
    lc = lc[lc["sample"] == "main: registered by Jun 2025"]
    site, ring = lc[lc.area == "site"].set_index("outcome"), lc[lc.area != "site"].set_index("outcome")
    nb = pd.read_csv(P / "newbuild_ddd" / "results.csv").set_index("check")
    ev = pd.read_csv(P / "newbuild_ddd" / "event_study.csv").query("e == 1").iloc[0]
    names = {"O2_habitat_gain": "Farmland to habitat", "O1_any_change": "Any change of type",
             "O3_woodland_gain": "Gain of woodland", "O4_loss": "Loss of semi-natural"}
    L = head("Did gain sites change, and were BNG costs passed to buyers?", "tab:demand_mech", "l c c c c")
    L += [r" & Gain sites & Controls & Difference & 95\% CI \\", r"\midrule",
          r"\multicolumn{5}{l}{\textit{A. Land cover change 2021--2025, \% of area (112 sites)}} \\"]
    for k, lab in names.items():
        r = site.loc[k]
        L.append(f"{lab} & ${100 * r.site_mean:.1f}$ & ${100 * r.control_mean:.1f}$ & {est(r['diff'], r.se)} & "
                 f"{ci(r.ci95_lo, r.ci95_hi)} \\\\")
        L.append(f" & & & {sep(r.se)} & \\\\")
    r = ring.loc["O2_habitat_gain"]
    L.append(f"Placebo: ring 250--750 m & ${100 * r.site_mean:.1f}$ & ${100 * r.control_mean:.1f}$ & "
             f"{est(r['diff'], r.se)} & {ci(r.ci95_lo, r.ci95_hi)} \\\\")
    L += [r"\addlinespace", r"\multicolumn{5}{l}{\textit{B. New-build premium per SD of intensity, \%}} \\"]
    m = nb.loc["main (end 2025 Q2)"]
    for lab, b, s in [("Post vs all pre-BNG years", m.beta, m.se), ("Post vs the year before BNG", ev.beta, ev.se),
                      ("Placebo 2021--23", nb.loc["placebo 2021-23 (pre-BNG sales)", "beta"],
                       nb.loc["placebo 2021-23 (pre-BNG sales)", "se"]),
                      ("Sample ending 2024 Q4", nb.loc["end 2024 Q4", "beta"], nb.loc["end 2024 Q4", "se"])]:
        L.append(f"{lab} & -- & -- & {est(b, s)} & {ci(b - 1.96 * s, b + 1.96 * s)} \\\\")
        L.append(f" & & & {sep(s)} & \\\\")
    L.append(f"Pre-trend test, $p$ & & & {num(m.pretrend_p, 3)} & \\\\")
    L += foot("Panel A: UKCEH Land Cover Map 2021 and 2025 (25 m). Each gain site (registered by June 2025) is a disc of "
              "its registered area; controls are 20 discs of the same size 2--10 km away with the same main 2021 land "
              "cover. Farmland to habitat: arable or improved grassland becoming woodland, semi-natural grassland, fen, "
              "heath, bog or water. Standard errors across sites. Panel B: Price Paid sales in 205 councils, "
              "2018--2025 Q2 (new-build registration lag); triple difference of log price with council $\\times$ "
              "quarter, council $\\times$ new-build, new-build $\\times$ quarter and property-type fixed effects; "
              "standard errors clustered by council.")
    write("tab_demand_mechanisms.tex", L)


if __name__ == "__main__":
    supply_ddd()
    supply_bounds()
    supply_mechanisms()
    demand_prices()
    demand_mechanisms()
