"""Was there a rush of planning applications before BNG became mandatory?

Run from the Pipeline folder, after the planning panel and intensity score:
    python src/anticipation.py

A national quarterly applications received (PS1), year-on-year growth
B intensity x quarter event study of log(1 + applications received), main sample
C weekly non-householder applications (PlanIt): Northumberland and Cumberland vs Scottish Borders
Specification and reading rules: notes/anticipation.md.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from intensity_robustness import load, standardise  # noqa: E402
from planning_panel import load_england  # noqa: E402

PLANIT = config.RAW_ROOT / "RawData-Planning" / "2026-10-29_PlanIt"
OUT = config.PROCESSED_DIR / "anticipation"
DEADLINES = {"majors 12 Feb": "02-12", "small sites 2 Apr": "04-02"}


def check_a():
    raw = load_england()
    nat = raw.groupby("Quarter").received_total.sum().sort_index()
    yoy = (100 * (nat / nat.shift(4) - 1)).dropna()
    base = yoy[(yoy.index >= "2019 Q1") & (yoy.index <= "2023 Q3") & ~yoy.index.str.startswith(("2020", "2021"))]
    mu, sd = base.mean(), base.std()
    print(f"A national applications received, year-on-year %: baseline 2019-23 (excl. 2020-21) mean {mu:+.1f}, SD {sd:.1f}")
    rows = []
    for q in ["2023 Q3", "2023 Q4", "2024 Q1", "2024 Q2", "2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2"]:
        z = (yoy[q] - mu) / sd
        rows.append({"quarter": q, "received": int(nat[q]), "yoy_%": yoy[q], "z": z, "rush_flag": z > 2})
    t = pd.DataFrame(rows)
    print(t.round(2).to_string(index=False))
    return t


def national_yoy_ci(reps=999):
    """Year-on-year % change in applications received, England, with a 95% interval from a
    bootstrap over councils (306 planning units resampled with replacement, seed in config)."""
    p = pd.read_csv(config.PROCESSED_DIR / "planning" / "panel_england_lpa2025_quarter.csv")
    m = p.pivot(index="code", columns="Quarter", values="received_total").fillna(0)
    quarters = list(m.columns)
    M = m.to_numpy()
    rng = np.random.default_rng(config.SEED)

    def yoy(totals):
        return 100 * (totals[4:] / totals[:-4] - 1)

    point = yoy(M.sum(axis=0))
    draws = np.array([yoy(np.bincount(rng.integers(0, len(M), len(M)), minlength=len(M)) @ M)
                      for _ in range(reps)])
    out = pd.DataFrame({"quarter": quarters[4:], "yoy_%": point,
                        "ci95_lo": np.percentile(draws, 2.5, axis=0), "ci95_hi": np.percentile(draws, 97.5, axis=0),
                        "se_boot": draws.std(axis=0, ddof=1)})
    base = out[out.quarter.between("2019 Q1", "2023 Q3") & ~out.quarter.str.startswith(("2020", "2021"))]
    out["z_vs_2019_23"] = (out["yoy_%"] - base["yoy_%"].mean()) / base["yoy_%"].std()
    out.attrs["baseline_mean"], out.attrs["baseline_sd"] = base["yoy_%"].mean(), base["yoy_%"].std()
    return out


def check_b():
    p = load()
    d = p[p.main_sample].dropna(subset=["received_total"]).copy()
    d["lrec"] = np.log1p(d.received_total)
    d["I"] = standardise(d, "intensity")
    ref = "2023 Q2"
    names = []
    for q in sorted(d.Quarter.unique()):
        if q != ref:
            nm = "e" + q.replace(" ", "")
            d[nm] = d.I * (d.Quarter == q)
            names.append(nm)
    m = pf.feols(f"lrec ~ {' + '.join(names)} | code + Quarter", data=d, vcov={"CRV1": "code"})
    es = pd.DataFrame({"quarter": [n[1:5] + " " + n[5:] for n in names], "beta": m.coef()[names].values,
                       "se": m.se()[names].values, "p": m.pvalue()[names].values})
    show = es[es.quarter.between("2023 Q1", "2025 Q2")]
    print(f"\nB intensity x quarter, log(1 + applications received), {d.code.nunique()} councils, ref {ref}:")
    print(show.round(4).to_string(index=False))
    return es


def planit(name):
    rows = []
    with open(PLANIT / f"planit_{name}.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            rows.append({"date": (r.get("start_date") or "")[:10], "type": r.get("app_type"),
                         "size": r.get("app_size")})
    d = pd.DataFrame(rows)
    d["date"] = pd.to_datetime(d.date, errors="coerce")
    return d.dropna(subset=["date"])


def excess(dates, deadline):
    """Applications in the 4 weeks before the deadline / (4 x mean weekly count in the 8 weeks before)."""
    d = pd.Timestamp(deadline)
    last4 = ((dates >= d - pd.Timedelta(weeks=4)) & (dates < d)).sum()
    prev8 = ((dates >= d - pd.Timedelta(weeks=12)) & (dates < d - pd.Timedelta(weeks=4))).sum()
    return last4 / (prev8 / 2) if prev8 else np.nan


def check_c():
    eng = pd.concat([planit("northumberland"), planit("cumberland")])
    sco = planit("scottish-borders")
    print("\nC PlanIt application types (top):", eng.type.value_counts().head(8).to_dict())
    print("   applications per year, England pair:", eng.date.dt.year.value_counts().sort_index().to_dict())
    rows = []
    for label, frame in [("England (Northumberland + Cumberland)", eng), ("Scottish Borders (no BNG)", sco)]:
        nh = frame[~frame.type.fillna("").str.lower().str.contains("householder")]
        for dl, md in DEADLINES.items():
            for yr in (2023, 2024, 2025):
                rows.append({"area": label, "deadline": dl, "year": yr,
                             "excess_ratio": excess(nh.date, f"{yr}-{md}"),
                             "last4_weeks": int(((nh.date >= pd.Timestamp(f"{yr}-{md}") - pd.Timedelta(weeks=4))
                                                 & (nh.date < pd.Timestamp(f"{yr}-{md}"))).sum())})
    t = pd.DataFrame(rows)
    print("\n   excess ratio (4 weeks before deadline vs the 8 weeks before; 1.0 = no change):")
    print(t.pivot_table(index=["area", "deadline"], columns="year", values="excess_ratio").round(2).to_string())
    return t


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    check_a().to_csv(OUT / "a_national.csv", index=False)
    ci = national_yoy_ci()
    ci.to_csv(OUT / "a_national_bootstrap.csv", index=False)
    print(f"bootstrap baseline: mean {ci.attrs['baseline_mean']:+.2f}, SD {ci.attrs['baseline_sd']:.2f}")
    check_b().to_csv(OUT / "b_intensity_event_study.csv", index=False)
    check_c().to_csv(OUT / "c_weekly_planit.csv", index=False)


if __name__ == "__main__":
    main()
