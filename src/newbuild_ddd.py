"""New builds vs existing homes, by BNG intensity: did the new-build premium change where BNG costs more?

Run from the Pipeline folder (after hedonic_base.py):
    python src/newbuild_ddd.py

Specification, data issue (registration lag) and reading rules: notes/newbuild_ddd.md.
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
from intensity_robustness import fit_hand  # noqa: E402

OUT = config.PROCESSED_DIR / "newbuild_ddd"
END = "2025 Q2"
DROP = ["2023 Q4", "2024 Q1", "2024 Q2"]
FE = "lad^Quarter + lad^new + new^Quarter + htn"


def load(end=END):
    d = pd.read_parquet(config.WORK_ROOT / "gainsites" / "sales_resid.parquet",
                        columns=["date", "lad", "new", "ptype", "tenure", "lp"])
    r = pd.read_csv(config.PROCESSED_DIR / "intensity" / "intensity_lpa2025.csv")
    r = r[r.main_sample.astype(bool)][["code", "intensity"]]
    r["I"] = (r.intensity - r.intensity.mean()) / r.intensity.std()
    nn = pd.read_csv(config.PROCESSED_DIR / "planning" / "nutrient_neutrality_lpa2025.csv")[["code", "nn"]]
    d = d.merge(r.merge(nn, on="code", how="left").rename(columns={"code": "lad"}), on="lad", how="inner")
    d["Quarter"] = d.date.dt.year.astype(str) + " Q" + d.date.dt.quarter.astype(str)
    d = d[(d.Quarter <= end) & ~d.Quarter.isin(DROP)].copy()
    d["post"] = (d.Quarter >= "2024 Q3").astype(int)
    d["e"] = d.Quarter.map(event_year)
    d["htn"] = d.ptype + "_" + d.tenure + "_" + d.new.astype(str)
    d["IxP"] = d.I * d.post
    d["IxPxN"] = d.IxP * d.new
    return d.reset_index(drop=True)


def result(m, name):
    b, se = float(m.coef()[name]), float(m.se()[name])
    return {"beta": b, "se": se, "p": 2 * (1 - norm.cdf(abs(b / se))), "ci95_lo": b - 1.96 * se,
            "ci95_hi": b + 1.96 * se, "mde": 2.8 * se, "n_obs": int(m._N)}


def ddd(d):
    return result(pf.feols(f"lp ~ IxPxN | {FE}", data=d, vcov={"CRV1": "lad"}), "IxPxN")


def event_study(d):
    x = d.copy()
    names = []
    for e in EVENTS:
        if e != REF and (x.e == e).any():
            nm = f"ev{e}".replace("-", "m")
            x[nm] = x.I * (x.e == e) * x.new
            names.append(nm)
    m = pf.feols(f"lp ~ {' + '.join(names)} | {FE}", data=x, vcov={"CRV1": "lad"})
    pre = [n for n in names if n.startswith("evm")]
    b = m.coef()[pre].to_numpy()
    order = list(m.coef().index)
    V = np.asarray(m._vcov)[np.ix_([order.index(n) for n in pre], [order.index(n) for n in pre])]
    p = 1 - chi2.cdf(float(b @ np.linalg.solve(V, b)), len(pre))
    es = pd.DataFrame({"e": [int(n[2:].replace("m", "-")) for n in names], "beta": m.coef()[names].values,
                       "se": m.se()[names].values})
    return pd.concat([es, pd.DataFrame({"e": [REF], "beta": [0.0], "se": [0.0]})]).sort_values("e"), p


def placebo(d):
    x = d[d.Quarter <= "2023 Q3"].copy()
    x["IxPxN"] = x.I * (x.Quarter >= "2021 Q1") * x.new
    return ddd(x)


def verify(d):
    # V1 fully type-specific FE: stacked beta = new-build DiD - existing DiD
    fe_int = "lad^new + new^Quarter + htn"
    b_st = float(pf.feols(f"lp ~ IxP + IxPxN | {fe_int}", data=d).coef()["IxPxN"])
    b_new = float(pf.feols("lp ~ IxP | lad + Quarter + htn", data=d[d.new == 1]).coef()["IxP"])
    b_old = float(pf.feols("lp ~ IxP | lad + Quarter + htn", data=d[d.new == 0]).coef()["IxP"])
    assert abs(b_st - (b_new - b_old)) < 1e-8, (b_st, b_new - b_old)
    # V2 hand FWL on a 10% subsample of councils
    rng = np.random.default_rng(config.SEED)
    lads = rng.choice(d.lad.unique(), size=max(20, d.lad.nunique() // 10), replace=False)
    x = d[d.lad.isin(lads)].rename(columns={"lad": "code"}).reset_index(drop=True)
    m0 = pf.feols("lp ~ IxPxN | code^Quarter + code^new + new^Quarter + htn", data=x, vcov={"CRV1": "code"},
                  ssc=pf.ssc(k_adj=False), fixef_rm="none")
    b_h, se_h = fit_hand(x, "lp", None, ["code^Quarter", "code^new", "new^Quarter", "htn"], ["IxPxN"], k=1)
    assert abs(b_h - float(m0.coef()["IxPxN"])) < 1e-7 and abs(se_h - float(m0.se()["IxPxN"])) < 1e-7
    # V3 injected effect
    b0 = float(pf.feols(f"lp ~ IxPxN | {FE}", data=d).coef()["IxPxN"])
    b1 = float(pf.feols(f"lp ~ IxPxN | {FE}", data=d.assign(lp=d.lp + 0.05 * d.IxPxN)).coef()["IxPxN"])
    assert abs((b1 - b0) - 0.05) < 1e-8
    return {"V1 new - existing": round(b_new - b_old, 8), "V2 hand (10% councils)": round(b_h, 8),
            "V3": round(b1 - b0, 10)}


def share_did(d):
    c = d.groupby(["lad", "Quarter", "I", "post"], as_index=False).agg(n=("new", "size"), share=("new", "mean"))
    c["IxP"] = c.I * c.post
    return result(pf.feols("share ~ IxP | lad + Quarter", data=c, weights="n", vcov={"CRV1": "lad"}), "IxP")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    print(f"sales {len(d):,} in {d.lad.nunique()} councils; new builds {d.new.mean():.3f}; "
          f"post-period sales {int(d.post.sum()):,}")
    print("verification:", verify(d))
    main_r = ddd(d)
    es, p_pre = event_study(d)
    rows = [{"check": "main (end 2025 Q2)", **main_r, "pretrend_p": p_pre},
            {"check": "placebo 2021-23 (pre-BNG sales)", **placebo(d)},
            {"check": "end 2024 Q4", **ddd(load(end="2024 Q4"))},
            {"check": "drop nutrient-neutrality councils", **ddd(d[d.nn == 0])},
            {"check": "new-build share of sales (DiD, descriptive)", **share_did(d)}]
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "results.csv", index=False)
    es.to_csv(OUT / "event_study.csv", index=False)
    pd.set_option("display.width", 220)
    print("\n" + t.round(4).to_string(index=False))
    print("\nevent study:\n" + es.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
