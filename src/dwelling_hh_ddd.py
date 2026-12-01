"""Dwellings (BNG-liable) vs householder (exempt) decisions: triple difference by BNG intensity.

Run from the Pipeline folder:
    python src/dwelling_hh_ddd.py

Council x quarter fixed effects absorb every shock that hits a council's whole planning system.
Specification, checks and reading rules: notes/dwelling_hh_ddd.md.
"""

import sys
from pathlib import Path

import pandas as pd
import pyfixest as pf

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
import supply_mechanisms as SM  # noqa: E402
from intensity_robustness import fit_hand  # noqa: E402

OUT = config.PROCESSED_DIR / "dwelling_hh_ddd"


def panel():
    d = SM.base_panel()
    for c in ("dec", "grant", "pa"):
        d[f"{c}_dw"] = d[f"{c}_minor"] + d[f"{c}_major"]
    return d


def verify(s):
    x = s.dropna(subset=["ldec"])
    m0 = pf.feols(f"ldec ~ IxPxT | {SM.DDD_FE}", data=x, vcov={"CRV1": "code"},
                  ssc=pf.ssc(k_adj=False), fixef_rm="none")
    b_h, se_h = fit_hand(x, "ldec", None, ["code^Quarter", "code^type", "type^Quarter"], ["IxPxT"], k=1)
    assert abs(b_h - float(m0.coef()["IxPxT"])) < 1e-8 and abs(se_h - float(m0.se()["IxPxT"])) < 1e-8
    m2 = pf.feols("ldec ~ IxP + IxPxT | code^type + type^Quarter", data=x)
    b_dw = float(pf.feols("ldec ~ IxP | code + Quarter", data=x[x.type == "dw"]).coef()["IxP"])
    b_hh = float(pf.feols("ldec ~ IxP | code + Quarter", data=x[x.type == "hh"]).coef()["IxP"])
    assert abs(float(m2.coef()["IxPxT"]) - (b_dw - b_hh)) < 1e-8
    b0 = float(pf.feols(f"ldec ~ IxPxT | {SM.DDD_FE}", data=x).coef()["IxPxT"])
    b1 = float(pf.feols(f"ldec ~ IxPxT | {SM.DDD_FE}", data=x.assign(ldec=x.ldec + 0.05 * x.IxPxT)).coef()["IxPxT"])
    assert abs((b1 - b0) - 0.05) < 1e-8
    return {"V1 beta hand": b_h, "V2 dwelling - householder": b_dw - b_hh, "V3": round(b1 - b0, 10)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = panel()
    s = SM.stack(d.assign(**{f"dec26to52_dw": 0, "dec52plus_dw": 0}), ["dw", "hh"])
    print(f"councils {d.code.nunique()}, quarters {d.Quarter.nunique()}")
    print("verification:", verify(s))
    rows, studies = [], []
    for name, y, w in [("log(1 + decisions), dwellings vs householder", "ldec", None),
                       ("grant rate, dwellings vs householder", "grate", "dec")]:
        r, _ = SM.ddd(s, y, w)
        es, p_pre = SM.event_study(s, y, w)
        pl = SM.placebo(s, y, w)
        nn = SM.ddd(s[s.nn == 0], y, w)[0]
        rows.append({"test": name, **r, "pretrend_p": p_pre, "placebo_beta": pl["beta"], "placebo_se": pl["se"],
                     "placebo_p": pl["p"], "drop_nn_beta": nn["beta"], "drop_nn_se": nn["se"]})
        studies.append(es.assign(test=name))
    sep = pd.DataFrame([{"type": t, "outcome": y, **SM.did(s, t, y, w)}
                        for t in ("dw", "hh") for y, w in (("ldec", None), ("grate", "dec"))])
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "ddd_results.csv", index=False)
    pd.concat(studies).to_csv(OUT / "event_studies.csv", index=False)
    sep.to_csv(OUT / "separate_dids.csv", index=False)
    pd.set_option("display.width", 250)
    print("\n" + t.round(4).to_string(index=False))
    print("\n" + pd.concat(studies).round(4).to_string(index=False))
    print("\nseparate DiDs:\n" + sep.round(4).to_string(index=False))


# ---------------------------------------------------------------------------
# Dose-response by intensity quintile (addition, notes Part A of 1 Dec 2026)
# ---------------------------------------------------------------------------

def quintile_fit(s):
    """beta_k for quintiles 2-5 vs the lowest; slope through the origin on mean intensity (GLS)."""
    import numpy as np
    from scipy.stats import chi2, norm
    x = s.dropna(subset=["ldec"]).copy()
    q = x.groupby("code").I.first()
    quint = pd.qcut(q, 5, labels=False) + 1
    x["Q"] = x.code.map(quint)
    names = []
    for k in range(2, 6):
        nm = f"q{k}"
        x[nm] = (x.Q == k) * x.post * x.treat_type
        names.append(nm)
    m = pf.feols(f"ldec ~ {' + '.join(names)} | {SM.DDD_FE}", data=x, vcov={"CRV1": "code"})
    b = m.coef()[names].to_numpy()
    idx = [list(m.coef().index).index(n) for n in names]
    V = np.asarray(m._vcov)[np.ix_(idx, idx)]
    meanI = q.groupby(quint).mean()
    dx = (meanI.loc[2:5] - meanI.loc[1]).to_numpy()
    Vi = np.linalg.inv(V)
    slope_var = 1 / (dx @ Vi @ dx)
    slope = slope_var * (dx @ Vi @ b)
    joint = float(b @ Vi @ b)
    tab = pd.DataFrame({"quintile": range(1, 6), "mean_I_sd": meanI.values,
                        "beta": np.r_[0.0, b], "se": np.r_[0.0, np.sqrt(np.diag(V))],
                        "councils": quint.value_counts().sort_index().values})
    return tab, {"slope_per_sd": slope, "slope_se": np.sqrt(slope_var),
                 "slope_p": 2 * (1 - norm.cdf(abs(slope / np.sqrt(slope_var)))),
                 "joint_p": 1 - chi2.cdf(joint, len(b))}


def dose_response():
    d = panel()
    s = SM.stack(d.assign(dec26to52_dw=0, dec52plus_dw=0), ["dw", "hh"])
    tab, stats = quintile_fit(s)
    pre = s[s.Quarter <= "2023 Q3"].copy()
    pre["post"] = (pre.Quarter >= "2021 Q1").astype(int)
    ptab, pstats = quintile_fit(pre)
    main_beta = pd.read_csv(OUT / "ddd_results.csv").set_index("test").loc[
        "log(1 + decisions), dwellings vs householder", "beta"]
    tab["linear_prediction"] = main_beta * (tab.mean_I_sd - tab.mean_I_sd.iloc[0])
    tab = tab.merge(ptab[["quintile", "beta", "se"]].rename(columns={"beta": "placebo_beta", "se": "placebo_se"}),
                    on="quintile")
    tab.to_csv(OUT / "dose_response.csv", index=False)
    pd.DataFrame([{**stats, **{f"placebo_{k}": v for k, v in pstats.items()}}]).to_csv(
        OUT / "dose_response_tests.csv", index=False)
    print(tab.round(4).to_string(index=False))
    print("main:", {k: round(v, 4) for k, v in stats.items()})
    print("placebo:", {k: round(v, 4) for k, v in pstats.items()})


# ---------------------------------------------------------------------------
# Robustness R1-R3 (addition, notes Part A of 1 Dec 2026)
# ---------------------------------------------------------------------------

def panel_all_quarters():
    """As panel(), but keeping 2023 Q4-2024 Q2 (event year 0) for equally spaced event years."""
    from intensity_robustness import POST_START, load, standardise
    from honestdid import event_year
    p = load()
    d = p[p.main_sample].copy()
    d["I"] = standardise(d, "intensity")
    d["post"] = (d.Quarter >= POST_START).astype(int)
    d["e"] = d.Quarter.map(event_year)
    for c in ("dec", "grant", "pa"):
        d[f"{c}_dw"] = d[f"{c}_minor"] + d[f"{c}_major"]
    return d.assign(dec26to52_dw=0, dec52plus_dw=0)


def ddd_event_coefs(s):
    """Triple-difference event-year coefficients in honestdid's order (-9..-2, 0, 1, 2) and covariance."""
    import numpy as np
    import honestdid as H
    x = s.dropna(subset=["ldec"]).copy()
    names = []
    for e in H.EVENTS:
        if e != H.REF:
            nm = f"ev{e}".replace("-", "m")
            x[nm] = x.I * (x.e == e) * x.treat_type
            names.append(nm)
    m = pf.feols(f"ldec ~ {' + '.join(names)} | {SM.DDD_FE}", data=x, vcov={"CRV1": "code"})
    order = list(m.coef().index)
    idx = [order.index(n) for n in names]
    return m.coef().values[idx], np.asarray(m._vcov)[np.ix_(idx, idx)]


def robustness():
    import numpy as np
    import honestdid as H
    # R1 HonestDiD
    s_all = SM.stack(panel_all_quarters(), ["dw", "hh"])
    beta, V = ddd_event_coefs(s_all)
    est0, _, _, sd0, _ = H.flci(beta, V, 0)
    g_est, g_se = H.gls_linear(beta, V)
    assert abs(est0 - g_est) < 1e-7 and abs(sd0 - g_se) < 1e-7          # FLCI at M = 0 = GLS
    pre = np.r_[beta[:len(H.PRE)], 0.0]
    bench = float(np.abs(np.diff(pre, 2)).max())
    sd_rows = []
    for M in H.M_GRID:
        est, half, bb, sd, _ = H.flci(beta, V, M)
        sd_rows.append({"M": M, "estimate": est, "lb": est - half, "ub": est + half, "max_bias": bb})
    rm_rows = []
    for Mb in H.MBAR_GRID:
        naive, nse, D, lo, hi, clo, chi = H.rm_bounds(beta, V, Mb)
        rm_rows.append({"Mbar": Mb, "naive": naive, "naive_se": nse, "max_pre_change": D,
                        "ci_lo_approx": clo, "ci_hi_approx": chi})
    lv = np.r_[np.zeros(len(H.PRE)), H.L_POST]
    naive, nse = float(lv @ beta), float(np.sqrt(lv @ V @ lv))
    D = rm_rows[0]["max_pre_change"]
    width_per_mbar = D * float(H.L_POST @ (np.array(H.POST) + 1))
    summ = {"naive_theta": naive, "naive_se": nse, "M_benchmark": bench,
            "SD_breakdown_M_fall_0.8pct": H.breakdown(beta, V, -0.008),
            "SD_breakdown_M_fall_2pct": H.breakdown(beta, V, -0.02),
            "SD_breakdown_M_fall_5pct": H.breakdown(beta, V, -0.05),
            "RM_breakdown_Mbar_fall_2pct": max(0.0, (naive - 1.96 * nse + 0.02) / width_per_mbar),
            "RM_breakdown_Mbar_fall_5pct": max(0.0, (naive - 1.96 * nse + 0.05) / width_per_mbar)}
    ev = pd.DataFrame({"e": [e for e in H.EVENTS if e != H.REF], "beta": beta, "se": np.sqrt(np.diag(V))})
    # R2 short post-period
    s = SM.stack(panel().assign(dec26to52_dw=0, dec52plus_dw=0), ["dw", "hh"])
    short, _ = SM.ddd(s[s.Quarter <= "2024 Q4"], "ldec")
    # R3 each type on its own, by event year
    sep = []
    for t in ("dw", "hh"):
        x = s_all[s_all.type == t].dropna(subset=["ldec"]).copy()
        names = []
        for e in H.EVENTS:
            if e != H.REF:
                nm = f"ev{e}".replace("-", "m")
                x[nm] = x.I * (x.e == e)
                names.append(nm)
        m = pf.feols(f"ldec ~ {' + '.join(names)} | code + Quarter", data=x, vcov={"CRV1": "code"})
        sep += [{"type": t, "e": int(n[2:].replace("m", "-")), "beta": float(m.coef()[n]), "se": float(m.se()[n])}
                for n in names] + [{"type": t, "e": H.REF, "beta": 0.0, "se": 0.0}]
    pd.DataFrame(sd_rows).to_csv(OUT / "honest_sd.csv", index=False)
    pd.DataFrame(rm_rows).to_csv(OUT / "honest_rm.csv", index=False)
    pd.DataFrame([summ]).to_csv(OUT / "honest_summary.csv", index=False)
    ev.to_csv(OUT / "honest_event_study.csv", index=False)
    pd.DataFrame([short]).to_csv(OUT / "short_post.csv", index=False)
    pd.DataFrame(sep).sort_values(["type", "e"]).to_csv(OUT / "event_by_type.csv", index=False)
    pd.set_option("display.width", 220)
    print(f"R1 verification: FLCI(M=0) {est0:.6f} = GLS {g_est:.6f}; sd {sd0:.6f} = {g_se:.6f}")
    print("event-year coefficients:", " ".join(f"{e:+d}:{b:+.3f}({s_:.3f})" for e, b, s_ in zip(ev.e, ev.beta, ev.se)))
    print(pd.DataFrame(sd_rows).round(4).to_string(index=False))
    print(pd.DataFrame(rm_rows).round(4).to_string(index=False))
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in summ.items()})
    print("R2 short post:", {k: round(v, 4) for k, v in short.items()})
    print(pd.DataFrame(sep).pivot(index="e", columns="type", values="beta").round(4).to_string())


if __name__ == "__main__":
    {"dose": dose_response, "robust": robustness}.get((sys.argv[1:] or ["main"])[0], main)()
