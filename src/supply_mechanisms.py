"""Supply mechanisms: did BNG hit small sites harder, and did it slow decisions?

Run from the Pipeline folder:
    python src/supply_mechanisms.py

Test A: minor vs major dwelling decisions, triple difference by BNG intensity.
Test B: share of decisions needing an extension of time (minor dwellings vs exempt householder),
        and the share decided after 26 weeks without one.
Specification, checks and reading rules: notes/supply_mechanisms.md.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.stats import chi2, norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from honestdid import EVENTS, REF, event_year  # noqa: E402
from intensity_robustness import DROP_QUARTERS, POST_START, fit_hand, load, standardise  # noqa: E402

OUT = config.PROCESSED_DIR / "supply_mechanisms"
DDD_FE = "code^Quarter + code^type + type^Quarter"


def base_panel():
    p = load()
    d = p[p.main_sample & ~p.Quarter.isin(DROP_QUARTERS)].copy()
    d["I"] = standardise(d, "intensity")
    d["post"] = (d.Quarter >= POST_START).astype(int)
    d["e"] = d.Quarter.map(event_year)
    return d


def stack(d, types):
    """Long panel: council x quarter x application type, with every outcome by type."""
    parts = []
    for t in types:
        dec, grant, pa = d[f"dec_{t}"], d[f"grant_{t}"], d[f"pa_{t}"]
        x = d[["code", "Quarter", "I", "post", "e", "nn"]].copy()
        x["type"] = t
        x["ldec"] = np.log1p(dec)
        x["dec"] = dec
        x["grate"] = grant / dec.where(dec > 0)
        x["ext"] = pa / dec.where(dec > 0)
        if t != "hh":
            nonpa = dec - pa
            x["slow"] = (d[f"dec26to52_{t}"] + d[f"dec52plus_{t}"]) / nonpa.where(nonpa > 0)
            x["nonpa"] = nonpa
        parts.append(x)
    s = pd.concat(parts, ignore_index=True)
    s["treat_type"] = (s.type == types[0]).astype(int)       # minor = 1
    s["IxP"] = s.I * s.post
    s["IxPxT"] = s.IxP * s.treat_type
    return s


def result(m, name):
    b, se = float(m.coef()[name]), float(m.se()[name])
    return {"beta": b, "se": se, "p": 2 * (1 - norm.cdf(abs(b / se))), "ci95_lo": b - 1.96 * se,
            "ci95_hi": b + 1.96 * se, "mde": 2.8 * se, "n_obs": int(m._N)}


def ddd(s, y, w=None):
    x = s.dropna(subset=[y])
    m = pf.feols(f"{y} ~ IxPxT | {DDD_FE}", data=x, weights=w, vcov={"CRV1": "code"})
    return result(m, "IxPxT"), m


def did(s, t, y, w=None):
    x = s[s.type == t].dropna(subset=[y])
    m = pf.feols(f"{y} ~ IxP | code + Quarter", data=x, weights=w, vcov={"CRV1": "code"})
    return result(m, "IxP")


def event_study(s, y, w=None):
    x = s.dropna(subset=[y]).copy()
    names = []
    for e in EVENTS:
        if e != REF and (x.e == e).any():          # e = 0 (2023 Q4-2024 Q2) is dropped as transition
            nm = f"ev{e}".replace("-", "m")
            x[nm] = x.I * (x.e == e) * x.treat_type
            names.append(nm)
    m = pf.feols(f"{y} ~ {' + '.join(names)} | {DDD_FE}", data=x, weights=w, vcov={"CRV1": "code"})
    pre = [n for n in names if n.startswith("evm")]
    b = m.coef()[pre].to_numpy()
    V = np.asarray(m._vcov)[np.ix_([names.index(n) for n in pre], [names.index(n) for n in pre])]
    stat = float(b @ np.linalg.solve(V, b))
    es = pd.DataFrame({"e": [int(n[2:].replace("m", "-")) for n in names], "beta": m.coef()[names].values,
                       "se": m.se()[names].values})
    es = pd.concat([es, pd.DataFrame({"e": [REF], "beta": [0.0], "se": [0.0]})]).sort_values("e")
    return es, 1 - chi2.cdf(stat, len(pre))


def placebo(s, y, w=None):
    x = s[s.Quarter <= "2023 Q3"].copy()
    x["IxPxT"] = x.I * (x.Quarter >= "2021 Q1") * x.treat_type
    return ddd(x, y, w)[0]


def verify(s):
    # V1 hand FWL route for the decisions triple difference (no singleton removal, no k factor)
    x = s.dropna(subset=["ldec"])
    m0 = pf.feols(f"ldec ~ IxPxT | {DDD_FE}", data=x, vcov={"CRV1": "code"},
                  ssc=pf.ssc(k_adj=False), fixef_rm="none")
    b_h, se_h = fit_hand(x, "ldec", None, ["code^Quarter", "code^type", "type^Quarter"], ["IxPxT"], k=1)
    assert abs(b_h - float(m0.coef()["IxPxT"])) < 1e-8 and abs(se_h - float(m0.se()["IxPxT"])) < 1e-8
    # V2 without council x quarter FE the stacked beta = minor DiD - major DiD (unweighted, balanced)
    m2 = pf.feols("ldec ~ IxP + IxPxT | code^type + type^Quarter", data=x)
    b_min = float(pf.feols("ldec ~ IxP | code + Quarter", data=x[x.type == "minor"]).coef()["IxP"])
    b_maj = float(pf.feols("ldec ~ IxP | code + Quarter", data=x[x.type == "major"]).coef()["IxP"])
    assert abs(float(m2.coef()["IxPxT"]) - (b_min - b_maj)) < 1e-8, (m2.coef()["IxPxT"], b_min - b_maj)
    # V3 injected effect
    b0 = float(pf.feols(f"ldec ~ IxPxT | {DDD_FE}", data=x).coef()["IxPxT"])
    y = x.ldec + 0.05 * x.IxPxT
    b1 = float(pf.feols(f"ldec ~ IxPxT | {DDD_FE}", data=x.assign(ldec=y)).coef()["IxPxT"])
    assert abs((b1 - b0) - 0.05) < 1e-8
    return {"V1 beta hand": b_h, "V2 minor-major": b_min - b_maj, "V3": round(b1 - b0, 10)}


def holm(ps):
    order = np.argsort(ps)
    adj, run = np.empty(len(ps)), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = base_panel()
    sA = stack(d, ["minor", "major"])
    sB = stack(d, ["minor", "hh"])
    print(f"councils {d.code.nunique()}, quarters {d.Quarter.nunique()}")
    print("verification:", verify(sA))

    rows, studies = [], []
    specs = [("A decisions: minor vs major (DDD)", sA, "ldec", None),
             ("A grant rate: minor vs major (DDD)", sA, "grate", "dec"),
             ("B1 extension share: minor vs householder (DDD)", sB, "ext", "dec"),
             ("B1 extension share: major vs householder (DDD)", stack(d, ["major", "hh"]), "ext", "dec"),
             ("B2 slow share: minor vs major (DDD)", sA, "slow", "nonpa")]
    for name, s, y, w in specs:
        r, _ = ddd(s, y, w)
        es, p_pre = event_study(s, y, w)
        pl = placebo(s, y, w)
        nn = ddd(s[s.nn == 0], y, w)[0]
        rows.append({"test": name, **r, "pretrend_p": p_pre, "placebo_beta": pl["beta"],
                     "placebo_se": pl["se"], "placebo_p": pl["p"], "drop_nn_beta": nn["beta"],
                     "drop_nn_se": nn["se"]})
        studies.append(es.assign(test=name))
    t = pd.DataFrame(rows)
    main_tests = t.test.isin(["A decisions: minor vs major (DDD)", "B1 extension share: minor vs householder (DDD)"])
    t.loc[main_tests, "p_holm"] = holm(t.loc[main_tests, "p"].to_numpy())

    sep = []
    for s, t_, y, w in [(sA, "minor", "ldec", None), (sA, "major", "ldec", None),
                        (sA, "minor", "ext", "dec"), (sA, "major", "ext", "dec"), (sB, "hh", "ext", "dec"),
                        (sA, "minor", "slow", "nonpa"), (sA, "major", "slow", "nonpa")]:
        sep.append({"type": t_, "outcome": y, **did(s, t_, y, w)})
    sep = pd.DataFrame(sep)

    t.to_csv(OUT / "ddd_results.csv", index=False)
    sep.to_csv(OUT / "separate_dids.csv", index=False)
    pd.concat(studies).to_csv(OUT / "event_studies.csv", index=False)
    pd.set_option("display.width", 250)
    print("\n" + t.drop(columns=["ci95_lo", "ci95_hi"]).round(4).to_string(index=False))
    print("\nseparate DiDs:\n" + sep.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
