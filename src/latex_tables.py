"""LaTeX tables for the write-up, built from the saved results (no number is typed by hand).

Run from the Pipeline folder, after src/anticipation.py and src/sdid.py:
    python src/latex_tables.py

Outputs (output/tables/): tab_anticipation.tex, tab_wales_sdid.tex
Each table needs \\usepackage{booktabs, threeparttable} in the preamble.
Stars: * p<0.10, ** p<0.05, *** p<0.01 (two-sided).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

P = config.PROCESSED_DIR
OUT = config.REPO_ROOT / "output" / "tables"


def stars(p):
    return "^{***}" if p < 0.01 else "^{**}" if p < 0.05 else "^{*}" if p < 0.10 else ""


def coef(b, p, digits=2):
    """Coefficient in maths mode with stars, e.g. $-0.36$ or $2.91^{***}$."""
    return f"${b:.{digits}f}{stars(p)}$"


def se(s, digits=2):
    return f"$({s:.{digits}f})$"


def write(name, lines):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT / name}")


# ---------------------------------------------------------------------------
# Anticipation: was there a rush of applications before BNG?
# ---------------------------------------------------------------------------

def intensity_event_study():
    """Re-estimate check B to report N, clusters and R^2 alongside the coefficients."""
    from intensity_robustness import load, standardise
    p = load()
    d = p[p.main_sample].dropna(subset=["received_total"]).copy()
    d["lrec"] = np.log1p(d.received_total)
    d["I"] = standardise(d, "intensity")
    names = []
    for q in sorted(d.Quarter.unique()):
        if q != "2023 Q2":
            nm = "e" + q.replace(" ", "")
            d[nm] = d.I * (d.Quarter == q)
            names.append(nm)
    m = pf.feols(f"lrec ~ {' + '.join(names)} | code + Quarter", data=d, vcov={"CRV1": "code"})
    return m, d


def anticipation_table():
    nat = pd.read_csv(P / "anticipation" / "a_national_bootstrap.csv").set_index("quarter")
    m, d = intensity_event_study()
    # short labels (dates in the notes) keep the table within an A4 text width
    rows = [("2023 Q4", "Planning fee rise"),
            ("2024 Q1", "BNG, major sites"),
            ("2024 Q2", "BNG, small sites"),
            ("2024 Q3", "First quarter after BNG"),
            ("2025 Q1", "Householder fee doubled")]
    base = nat[nat.index.to_series().between("2019 Q1", "2023 Q3") & ~nat.index.str.startswith(("2020", "2021"))]
    mu, sd = base["yoy_%"].mean(), base["yoy_%"].std()

    L = [r"\begin{table}[htbp]", r"\centering", r"\begin{threeparttable}",
         r"\caption{Planning applications before mandatory BNG}", r"\label{tab:anticipation}",
         r"\footnotesize", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{l l c c c c}", r"\toprule",
         r" & & \multicolumn{2}{c}{(1) England, year on year} & \multicolumn{2}{c}{(2) Per SD of intensity} \\",
         r"\cmidrule(lr){3-4} \cmidrule(lr){5-6}",
         r"Quarter & Event & Change (\%) & $z$ & Coef. (\%) & 95\% CI \\", r"\midrule"]
    coefs, ses, pvals = m.coef(), m.se(), m.pvalue()
    for q, label in rows:
        r = nat.loc[q]
        z = (r["yoy_%"] - mu) / sd
        p_z = 2 * (1 - norm.cdf(abs(z)))
        nm = "e" + q.replace(" ", "")
        b, s, pv = 100 * coefs[nm], 100 * ses[nm], pvals[nm]
        L.append(f"{q} & {label} & {coef(r['yoy_%'], 1)} & {coef(z, p_z)} & {coef(b, pv)} & "
                 f"$[{b - 1.96 * s:.2f},\\ {b + 1.96 * s:.2f}]$ \\\\")
        L.append(f" & & {se(r['se_boot'], 1)} & & {se(s)} & \\\\")
    r2 = getattr(m, "_r2", np.nan)
    r2w = getattr(m, "_r2_within", np.nan)
    L += [r"\midrule",
          f"\\multicolumn{{2}}{{l}}{{Normal range, 2019--23}} & \\multicolumn{{2}}{{c}}{{${mu:.1f}$\\% (SD ${sd:.1f}$)}} & & \\\\",
          r"\multicolumn{2}{l}{Council and quarter FE} & \multicolumn{2}{c}{--} & \multicolumn{2}{c}{Yes} \\",
          f"\\multicolumn{{2}}{{l}}{{Councils}} & \\multicolumn{{2}}{{c}}{{306}} & \\multicolumn{{2}}{{c}}{{{d.code.nunique()}}} \\\\",
          f"\\multicolumn{{2}}{{l}}{{Observations}} & \\multicolumn{{2}}{{c}}{{--}} & \\multicolumn{{2}}{{c}}{{{int(m._N):,}}} \\\\",
          f"\\multicolumn{{2}}{{l}}{{$R^2$ (within)}} & \\multicolumn{{2}}{{c}}{{--}} & \\multicolumn{{2}}{{c}}{{${r2:.3f}$ (${r2w:.3f}$)}} \\\\",
          r"\bottomrule", r"\end{tabular}",
          r"\begin{tablenotes}[flushleft]\footnotesize",
          r"\item \textit{Notes:} Events: planning fee rise 6 Dec 2023; BNG mandatory for major sites 12 Feb 2024 and "
          r"small sites 2 Apr 2024; householder fee doubled 1 Apr 2025. "
          r"Column (1): MHCLG PS1 applications received (all types), England; bootstrap standard "
          r"errors in parentheses (306 planning authorities resampled, 999 draws). $z$ = deviation from the 2019--23 mean "
          r"year-on-year change (excluding 2020--21) in units of its standard deviation; stars refer to $|z|$. "
          r"Column (2): event study of $\log(1+\text{applications received})$ on BNG intensity (standardised across "
          r"councils) $\times$ quarter, reference quarter 2023 Q2, 205 councils in the main sample; coefficients "
          r"$\times 100$; standard errors clustered by council in parentheses. A rush caused by BNG would show as "
          r"positive coefficients in 2023 Q4--2024 Q2.",
          r"\item $^{*}$ $p<0.10$, $^{**}$ $p<0.05$, $^{***}$ $p<0.01$.",
          r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}"]
    write("tab_anticipation.tex", L)


# ---------------------------------------------------------------------------
# England vs Wales, synthetic DiD
# ---------------------------------------------------------------------------

def wales_table():
    t = pd.read_csv(P / "sdid" / "sdid_table.csv")
    # short headers and a small font keep the table within an A4 text width (about 11 cm)
    outcomes = [("dwelling grant rate [primary]", "Grant\\\\rate", 100),
                ("minor dwelling grant rate", "Minor\\\\grant rate", 100),
                ("log(1+dwelling decisions)", "Decisions\\\\(log)", 100),
                ("householder grant rate [placebo]", "Grant\\\\rate", 100),
                ("log(1+householder decisions) [placebo]", "Decisions\\\\(log)", 100)]
    checks = [("1 main", "A. Main (post 2024 Q3--2026 Q1)"),
              ("2 placebo in time (fake post 2021 Q1-2023 Q3)", "B. Placebo: fake post 2021 Q1--2023 Q3"),
              ("3 drop interpolated councils", "C. Dropping interpolated Welsh councils")]
    g = t.set_index(["check", "outcome"])
    head = " & ".join(f"\\shortstack{{({i + 1})\\\\{lab}}}" for i, (_, lab, _) in enumerate(outcomes))
    L = [r"\begin{table}[htbp]", r"\centering", r"\begin{threeparttable}",
         r"\caption{England versus Welsh councils: synthetic difference-in-differences}",
         r"\label{tab:wales_sdid}", r"\footnotesize", r"\setlength{\tabcolsep}{3pt}",
         r"\begin{tabular}{l c c c c c}", r"\toprule",
         r" & \multicolumn{3}{c}{Dwellings (BNG-liable)} & \multicolumn{2}{c}{Householder (exempt)} \\",
         r"\cmidrule(lr){2-4} \cmidrule(lr){5-6}", f" & {head} \\\\", r"\midrule"]
    for key, title in checks:
        L.append(f"\\multicolumn{{6}}{{l}}{{\\textit{{{title}}}}} \\\\")
        cells, ses, dids = [], [], []
        for o, _, k in outcomes:
            r = g.loc[(key, o)]
            p = 2 * (1 - norm.cdf(abs(r.tau / r.se)))
            cells.append(coef(k * r.tau, p))
            ses.append(se(k * r.se))
            dids.append(f"${k * r.tau_did:.2f}$")
        L.append("SDID $\\hat\\tau$ & " + " & ".join(cells) + r" \\")
        L.append(" & " + " & ".join(ses) + r" \\")
        L.append("Plain DiD & " + " & ".join(dids) + r" \\")
        if key == "1 main":
            rm = [g.loc[(key, o)] for o, _, _ in outcomes]
            L.append("RMSE, SDID & " + " & ".join(
                f"${k * r.rmse_sdid:.2f}$" for r, (_, _, k) in zip(rm, outcomes)) + r" \\")
            L.append("RMSE, DiD & " + " & ".join(
                f"${k * r.rmse_did:.2f}$" for r, (_, _, k) in zip(rm, outcomes)) + r" \\")
            L.append("Effective donors & " + " & ".join(f"${r.eff_donors:.1f}$" for r in rm) + r" \\")
            L.append("Councils, W / E & " + " & ".join(f"{int(r.n_wales)}/{int(r.n_england)}" for r in rm) + r" \\")
        L.append(r"\addlinespace")
    L[-1] = r"\bottomrule"
    L += [r"\end{tabular}", r"\begin{tablenotes}[flushleft]\footnotesize",
          r"\item \textit{Notes:} Synthetic difference-in-differences (Arkhangelsky et al., 2021): English councils "
          r"outside London (treated) against Welsh councils (donors), quarterly, 2016 Q1--2026 Q1, dropping 2023 Q4--2024 Q2. "
          r"Grant rates in percentage points; log outcomes $\times 100$ (approximately \%). Jackknife standard errors over "
          r"councils in parentheses. W / E: Welsh / English councils. Denbighshire is dropped (no data after 2024 Q1); four Welsh councils have isolated "
          r"pre-period gaps filled by linear interpolation (Panel C drops them). RMSE: pre-period root mean squared gap "
          r"between England and the (synthetic) Welsh comparison before 2023 Q4, after level matching. "
          r"\textbf{The comparison is not valid:} for both grant rates the placebo in time (Panel B) is larger than the "
          r"main estimate and significant at 1\%, the exempt householder outcomes also move, and reweighting barely improves "
          r"the pre-period fit, so the insignificant main estimates cannot be read as evidence that BNG had no effect. Treatment is assigned by country, so the jackknife understates uncertainty from country-level shocks.",
          r"\item $^{*}$ $p<0.10$, $^{**}$ $p<0.05$, $^{***}$ $p<0.01$ (normal approximation).",
          r"\end{tablenotes}", r"\end{threeparttable}", r"\end{table}"]
    write("tab_wales_sdid.tex", L)


if __name__ == "__main__":
    anticipation_table()
    wales_table()
