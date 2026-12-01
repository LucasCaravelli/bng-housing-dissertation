"""Sensitivity of the intensity DiD to violations of parallel trends (Rambachan and Roth 2023).

Run from the Pipeline folder, after the intensity score and planning panel:
    python src/honestdid.py

1 binned event study (event years aligned to BNG, reference 2022 Q4-2023 Q3) with its full
  cluster-robust covariance matrix
2 smoothness restriction Delta^SD(M): fixed-length confidence intervals (FLCI) for the average
  effect in the two post years, over a grid of M
3 relative magnitudes Delta^RM(Mbar): identified set (approximate interval, see notes)
4 verification V0-V3
Specification and reading rules: notes/honestdid.md.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.optimize import brentq, linprog, minimize
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from intensity_robustness import OUTCOMES, fit_hand, load, standardise  # noqa: E402

OUT = config.PROCESSED_DIR / "honestdid"
EVENTS = list(range(-9, 3))            # event years -9 ... +2
REF = -1
PRE = [e for e in EVENTS if e < REF]   # -9 ... -2 (estimated pre-period coefficients)
POST = [0, 1, 2]
L_POST = np.array([0.0, 0.5, 0.5])     # theta = mean of e = +1 and e = +2
M_GRID = [0, 0.0025, 0.005, 0.01, 0.015, 0.02, 0.03]
MBAR_GRID = [0, 0.25, 0.5, 0.75, 1, 1.5, 2]
LARGE = {"ly": -0.05, "grate": -0.02, "lhh": -0.05}   # "large reduction" thresholds (Part A)


def event_year(quarter):
    """Event year of a quarter: e = -1 is 2022 Q4-2023 Q3; e = 0 starts 2023 Q4."""
    y, q = int(quarter[:4]), int(quarter[-1])
    k = 4 * (y - 2023) + (q - 4)           # quarters since 2023 Q4 (0 = 2023 Q4)
    if 0 <= k <= 2:
        return 0                           # transition: 2023 Q4-2024 Q2
    if k >= 3:
        return 1 + (k - 3) // 4            # 2024 Q3-2025 Q2 -> +1, 2025 Q3-2026 Q2 -> +2
    return -1 - (-k - 1) // 4              # 2023 Q3 back to 2022 Q4 -> -1, 2022 Q3 ... -> -2, ...


# ---------------------------------------------------------------------------
# 1 Binned event study
# ---------------------------------------------------------------------------

def binned_event_study(y, w):
    p = load()
    d = p[p.main_sample].dropna(subset=[y]).copy()
    d["I"] = standardise(d, "intensity")
    d["e"] = d.Quarter.map(event_year)
    assert set(d.e.unique()) == set(EVENTS), sorted(d.e.unique())
    names = []
    for e in EVENTS:
        if e != REF:
            nm = f"ev{e}".replace("-", "m")
            d[nm] = d.I * (d.e == e)
            names.append(nm)
    m = pf.feols(f"{y} ~ {' + '.join(names)} | code + Quarter", data=d, weights=w,
                 vcov={"CRV1": "code"}, ssc=pf.ssc(k_fixef="nonnested"))
    order = list(m.coef().index)
    idx = [order.index(n) for n in names]
    beta = m.coef().values[idx]
    V = np.asarray(m._vcov)[np.ix_(idx, idx)]
    assert np.allclose(np.sqrt(np.diag(V)), m.se().values[idx])
    return d, names, beta, V


# ---------------------------------------------------------------------------
# 2 Smoothness restriction: worst-case bias and FLCI
# ---------------------------------------------------------------------------
# delta lives on the event years -9 ... +2 with delta_-1 = 0. It is pinned down by its slope
# s = delta_0 - delta_-1 and its second differences w_t = delta_t+1 - 2 delta_t + delta_t-1 at the
# interior years t = -8 ... +1. Delta^SD(M) = {|w_t| <= M}, s free.

INTERIOR = EVENTS[1:-1]


def delta_from(s, w):
    """delta on EVENTS from slope s and second differences w (dict t -> w_t)."""
    dl = {REF: 0.0, 0: s}
    for t in range(0, EVENTS[-1]):                   # forward: delta_t+1 = 2 delta_t - delta_t-1 + w_t
        dl[t + 1] = 2 * dl[t] - dl[t - 1] + w.get(t, 0.0)
    for t in range(REF, EVENTS[0], -1):              # backward: delta_t-1 = 2 delta_t - delta_t+1 + w_t
        dl[t - 1] = 2 * dl[t] - dl[t + 1] + w.get(t, 0.0)
    return np.array([dl[e] for e in EVENTS])


# delta = s * a_s + G @ w   (columns of G: one interior year each)
A_S = delta_from(1.0, {})
G = np.column_stack([delta_from(0.0, {t: 1.0}) for t in INTERIOR])
EST = [EVENTS.index(e) for e in EVENTS if e != REF]       # positions of the 11 coefficients


def full_v(v_pre):
    """Weights on the 11 estimated coefficients: free on the pre years, L_POST on the post years."""
    return np.r_[v_pre, L_POST]


def bias_terms(v):
    """theta_hat - theta = c_s * s + c_w @ w + noise."""
    c = np.zeros(len(EVENTS))
    c[EST] = v
    return c @ A_S, c @ G


def worst_bias(v, M):
    c_s, c_w = bias_terms(v)
    return np.inf if abs(c_s) > 1e-10 else M * np.abs(c_w).sum()


def cv(t, alpha=0.05):
    """1 - alpha quantile of |N(t, 1)|."""
    t = abs(t)
    f = lambda c: norm.cdf(c - t) - norm.cdf(-c - t) - (1 - alpha)  # noqa: E731
    return brentq(f, 0, t + 10)


def min_var_given_bias(V, M, b, v_start):
    """min v'Vv subject to c_s(v) = 0 and M * sum|c_w(v)| <= b. Variables (v_pre, u), u >= |c_w|."""
    n_pre, n_w = len(PRE), len(INTERIOR)
    Cs = np.array([bias_terms(full_v(e))[0] - bias_terms(full_v(np.zeros(n_pre)))[0]
                   for e in np.eye(n_pre)])
    cs0 = bias_terms(full_v(np.zeros(n_pre)))[0]
    Cw = np.array([bias_terms(full_v(e))[1] - bias_terms(full_v(np.zeros(n_pre)))[1]
                   for e in np.eye(n_pre)]).T                  # n_w x n_pre
    cw0 = bias_terms(full_v(np.zeros(n_pre)))[1]

    def obj(x):
        v = full_v(x[:n_pre])
        return v @ V @ v

    def grad(x):
        v = full_v(x[:n_pre])
        return np.r_[2 * (V @ v)[:n_pre], np.zeros(n_w)]

    cons = [{"type": "eq", "fun": lambda x: Cs @ x[:n_pre] + cs0, "jac": lambda x: np.r_[Cs, np.zeros(n_w)]},
            {"type": "ineq", "fun": lambda x: x[n_pre:] - (Cw @ x[:n_pre] + cw0),
             "jac": lambda x: np.c_[-Cw, np.eye(n_w)]},
            {"type": "ineq", "fun": lambda x: x[n_pre:] + (Cw @ x[:n_pre] + cw0),
             "jac": lambda x: np.c_[Cw, np.eye(n_w)]}]
    if M > 0:
        cons.append({"type": "ineq", "fun": lambda x: b - M * x[n_pre:].sum(),
                     "jac": lambda x: np.r_[np.zeros(n_pre), -M * np.ones(n_w)]})
    x0 = np.r_[v_start, np.abs(Cw @ v_start + cw0) + 1e-6]
    res = minimize(obj, x0, jac=grad, constraints=cons, method="SLSQP",
                   options={"ftol": 1e-15, "maxiter": 2000})
    return res.x[:n_pre]


def gls_linear(beta, V):
    """BLUE of theta when delta is exactly linear (M = 0): GLS on (slope, tau_0, tau_1, tau_2)."""
    X = np.zeros((len(EST), 1 + len(POST)))
    ev = [e for e in EVENTS if e != REF]
    for i, e in enumerate(ev):
        X[i, 0] = e + 1
        if e >= 0:
            X[i, 1 + POST.index(e)] = 1
    Vi = np.linalg.inv(V)
    cov = np.linalg.inv(X.T @ Vi @ X)
    g = cov @ X.T @ Vi @ beta
    lv = np.r_[0, L_POST]
    return lv @ g, np.sqrt(lv @ cov @ lv)


def flci(beta, V, M):
    """95% FLCI for theta under Delta^SD(M). Returns estimate, half-length, max bias, sd, v."""
    # M = 0: minimum variance among unbiased-under-linear-trend weights
    v0 = min_var_given_bias(V, 0, 0, np.zeros(len(PRE)))
    sd0 = np.sqrt(full_v(v0) @ V @ full_v(v0))
    if M == 0:
        v = full_v(v0)
        return v @ beta, 1.96 * sd0, 0.0, sd0, v
    # smallest achievable worst-case bias (LP), then search over the bias budget
    b_hi = worst_bias(full_v(v0), M)
    b_lo = lp_min_bias(M)
    best = None
    for b in np.linspace(b_lo * 1.0001 + 1e-12, b_hi, 41):
        vp = min_var_given_bias(V, M, b, v0)
        v = full_v(vp)
        sd, bb = np.sqrt(v @ V @ v), worst_bias(v, M)
        half = sd * cv(bb / sd)
        if best is None or half < best[1]:
            best = (v @ beta, half, bb, sd, v)
    return best


def lp_min_bias(M):
    """min over v_pre of M * sum|c_w| subject to c_s = 0 (LP)."""
    n_pre, n_w = len(PRE), len(INTERIOR)
    z = np.zeros(n_pre)
    cs0, cw0 = bias_terms(full_v(z))
    Cs = np.array([bias_terms(full_v(e))[0] - cs0 for e in np.eye(n_pre)])
    Cw = np.array([bias_terms(full_v(e))[1] - cw0 for e in np.eye(n_pre)]).T
    c = np.r_[np.zeros(n_pre), np.ones(n_w)]
    A_ub = np.r_[np.c_[Cw, -np.eye(n_w)], np.c_[-Cw, -np.eye(n_w)]]
    b_ub = np.r_[-cw0, cw0]
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=np.r_[Cs, np.zeros(n_w)][None], b_eq=[-cs0],
                  bounds=[(None, None)] * n_pre + [(0, None)] * n_w)
    return M * res.fun


# ---------------------------------------------------------------------------
# 3 Relative magnitudes: identified set
# ---------------------------------------------------------------------------

def rm_bounds(beta, V, Mbar):
    pre = np.r_[beta[:len(PRE)], 0.0]                  # e = -9 ... -1 (ref = 0)
    D = np.abs(np.diff(pre)).max()
    lv = np.r_[np.zeros(len(PRE)), L_POST]
    naive, se = lv @ beta, np.sqrt(lv @ V @ lv)
    # post steps delta_0 - delta_-1, delta_1 - delta_0, delta_2 - delta_1 each in [-Mbar D, Mbar D]:
    # max of L_POST @ delta_post = Mbar D * sum_t L_t (t + 1)
    width = Mbar * D * float(L_POST @ (np.array(POST) + 1))
    return naive, se, D, naive - width, naive + width, naive - width - 1.96 * se, naive + width + 1.96 * se


# ---------------------------------------------------------------------------
# 4 Verification
# ---------------------------------------------------------------------------

def verify(d, names, beta, V, y, w, rng):
    # V0 hand FWL for one pre and one post coefficient
    k = 1 + (d.code.nunique() - 1) + (d.Quarter.nunique() - 1) + len(names)
    for nm in ["evm5", "ev1"]:
        others = [n for n in names if n != nm]
        b_h, _ = fit_hand(d, y, w, ["code", "Quarter"], [nm] + others, k)
        assert abs(b_h - beta[names.index(nm)]) < 1e-8, (nm, b_h)
    # V1 FLCI at M = 0 equals GLS under a linear trend
    est0, _, _, sd0, _ = flci(beta, V, 0)
    g_est, g_se = gls_linear(beta, V)
    assert abs(est0 - g_est) < 1e-7 and abs(sd0 - g_se) < 1e-7, (est0, g_est, sd0, g_se)
    # V2 worst-case bias: closed form vs LP over delta, at a non-trivial v
    for M in [0.005, 0.02]:
        _, _, bb, _, v = flci(beta, V, M)
        c = np.zeros(len(EVENTS))
        c[EST] = v
        D2 = np.array([[1.0 if j == i - 1 or j == i + 1 else -2.0 if j == i else 0.0
                        for j in range(len(EVENTS))] for i in range(1, len(EVENTS) - 1)])
        res = linprog(-c, A_ub=np.r_[D2, -D2], b_ub=np.full(2 * len(D2), M),
                      A_eq=np.eye(len(EVENTS))[[EVENTS.index(REF)]], b_eq=[0],
                      bounds=[(None, None)] * len(EVENTS))
        assert abs(-res.fun - bb) < 1e-8, (M, -res.fun, bb)
    # V3 Monte Carlo coverage at the worst case and at a random delta in the set
    M = 0.01
    est, half, bb, sd, v = flci(beta, V, M)
    c_s, c_w = bias_terms(v)
    cover = {}
    for label, wv in [("worst", M * np.sign(c_w)), ("random", rng.uniform(-M, M, len(INTERIOR)))]:
        delta = 0.7 * A_S + G @ wv                       # any slope: bias does not depend on it
        mean = delta[EST]                                # tau = 0, so theta = 0
        draws = rng.multivariate_normal(mean, V, size=20_000)
        cover[label] = np.mean(np.abs(draws @ v - 0.0) <= half)
    assert 0.94 < cover["worst"] < 0.96 and cover["random"] >= 0.945, cover
    return {"V0": "ok", "V1 flci(M=0) vs GLS": f"{est0:.6f}/{g_est:.6f}, sd {sd0:.6f}/{g_se:.6f}",
            "V2": "ok", "V3 coverage": {k_: round(c_, 4) for k_, c_ in cover.items()}}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def breakdown(beta, V, thr, upper=False, grid=np.arange(0, 0.0401, 0.001)):
    """Largest M on the grid at which the FLCI lower bound stays above thr
    (upper=True: the upper bound stays below thr)."""
    last = None
    for M in grid:
        est, half = flci(beta, V, M)[:2]
        ok = (est + half < thr) if upper else (est - half > thr)
        if not ok:
            return last
        last = M
    return last


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(config.SEED)
    es_rows, sd_rows, rm_rows, summary = [], [], [], []
    for y, label, w in OUTCOMES:
        d, names, beta, V = binned_event_study(y, w)
        se = np.sqrt(np.diag(V))
        ev = [e for e in EVENTS if e != REF]
        es_rows += [{"outcome": label, "e": e, "beta": b, "se": s_} for e, b, s_ in zip(ev, beta, se)]
        es_rows.append({"outcome": label, "e": REF, "beta": 0.0, "se": 0.0})
        print(f"\n{label}: {d.code.nunique()} councils, {len(d)} obs")
        print("  event-year coefficients:", " ".join(f"{e:+d}:{b:+.3f}({s_:.3f})" for e, b, s_ in zip(ev, beta, se)))
        if y == "ly":
            print("  verification:", verify(d, names, beta, V, y, w, rng))
        pre = np.r_[beta[:len(PRE)], 0.0]
        m_bench = np.abs(np.diff(pre, 2)).max()
        for M in M_GRID:
            est, half, bb, sd, _ = flci(beta, V, M)
            sd_rows.append({"outcome": label, "M": M, "estimate": est, "lb": est - half, "ub": est + half,
                            "max_bias": bb, "sd": sd})
        for Mb in MBAR_GRID:
            naive, nse, D, lo, hi, clo, chi = rm_bounds(beta, V, Mb)
            rm_rows.append({"outcome": label, "Mbar": Mb, "naive": naive, "naive_se": nse, "max_pre_change": D,
                            "id_lo": lo, "id_hi": hi, "ci_lo_approx": clo, "ci_hi_approx": chi})
        bd_large = breakdown(beta, V, LARGE[y])
        bd_neg = breakdown(beta, V, 0.0, upper=True)
        lv = np.r_[np.zeros(len(PRE)), L_POST]
        naive, nse, D = rm_bounds(beta, V, 0)[:3]
        # relative magnitudes: largest Mbar at which the approximate lower bound stays above LARGE[y]
        mbar_large = max(0.0, (naive - 1.96 * nse - LARGE[y]) / (D * float(L_POST @ (np.array(POST) + 1))))
        summary.append({"outcome": label, "naive_theta": naive, "naive_se": nse,
                        "M_benchmark_max_pre_2nd_diff": m_bench, "large_threshold": LARGE[y],
                        "SD_breakdown_M_large_ruled_out": bd_large,
                        "SD_breakdown_M_significantly_negative": bd_neg if bd_neg is not None else "never (not at M=0)",
                        "RM_breakdown_Mbar_large_ruled_out_approx": mbar_large})
    es, sdt, rmt, summ = map(pd.DataFrame, (es_rows, sd_rows, rm_rows, summary))
    es.to_csv(OUT / "binned_event_study.csv", index=False)
    sdt.to_csv(OUT / "sd_flci.csv", index=False)
    rmt.to_csv(OUT / "rm_bounds.csv", index=False)
    summ.to_csv(OUT / "summary.csv", index=False)
    pd.set_option("display.width", 200)
    print("\nSmoothness (FLCI):\n" + sdt.round(4).to_string(index=False))
    print("\nRelative magnitudes:\n" + rmt.round(4).to_string(index=False))
    print("\nSummary:\n" + summ.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
