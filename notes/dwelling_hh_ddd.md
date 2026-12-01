# Dwellings vs householder: triple difference by BNG intensity

Script: `src/dwelling_hh_ddd.py` (reuses the estimators in `src/supply_mechanisms.py`).

## Part A: pre-specification (written 1 Dec 2026, before any estimate)

**Why.** The main intensity DiD compares councils over 2015-2026 and fails on pre-existing
convergence (high-intensity councils catching up in 2015-23), and council-wide shocks that line up
with intensity (nutrient neutrality, Green Belt and NPPF changes, staffing) cannot be separated from
BNG. A triple difference compares dwelling decisions (BNG-liable) with householder decisions
(exempt) *within the same council and quarter*: council x quarter fixed effects absorb everything
that hits a council's whole planning system. The minor-vs-major version of this structure passed
its pre-trend (p = 0.49). Model link: the cost channel predicts fewer dwelling decisions, relative
to exempt householder decisions, where BNG costs more (beta < 0).

**Design (fixed).** Main sample, 205 councils; 2015 Q1-2026 Q2; 2023 Q4-2024 Q2 dropped; post from
2024 Q3; I = intensity per SD; SE clustered by council. Stacked by type j in {dwellings (minor +
major), householder}:
y_ijt = beta (I_i x Post_t x Dwelling_j) + FE(council x quarter) + FE(council x type)
        + FE(type x quarter) + e_ijt.
- Main outcome: log(1 + decisions of type j).
- Secondary: grant rate of type j (weighted by decisions).
- Also: the separate DiDs for dwellings and householder.

**Checks.** (1) event study by event year (reference 2022 Q4-2023 Q3), joint pre-period test;
(2) placebo in time, fake post 2021 Q1-2023 Q3 on pre-BNG quarters; (3) drop nutrient-neutrality
councils.

**Known risk, written now.** Householder applications boomed in 2020-21 (lockdown home
improvements); if the boom differed by intensity (rural vs urban), the pre-period test will show it.

**Verification.** V1 hand FWL = pyfixest; V2 without council x quarter FE, stacked beta = dwelling
DiD - householder DiD exactly; V3 injected +0.05 recovered.

**Reading rules (fixed now).** Cost channel supported if beta < 0 and significant at 5%, the
pre-period coefficients are jointly insignificant (p > 0.10) and the placebo is insignificant at 5%.
If the pre-period test fails, the estimate is not identified and is reported as such. Otherwise a
null is reported with its 95% CI and MDE (2.8 x SE).

## Part B: results (1 Dec 2026)

**Verification.** V1 hand FWL = pyfixest (beta 0.0256318, SE to 1e-8). V2 without council x quarter
FE, stacked beta = dwelling DiD - householder DiD exactly (0.0256318). V3 injected +0.05 recovered.
The dwelling DiD reproduces the main intensity estimate (+0.0361, SE 0.0175). No deviations.

| Outcome | Triple difference (per SD) | 95% CI | Pre-trend p | Placebo 2021-23 | Drop NN councils |
|---|---|---|---|---|---|
| **log(1 + decisions)** | **+2.6% (1.7), p = 0.13** | -0.8% to +5.9% | **0.57 (passes)** | +1.1% (1.4), p = 0.43 (passes) | +2.2% (1.9) |
| grant rate | +0.2 pp (0.4), p = 0.70 | -0.7 to +1.1 pp | 0.13 (passes) | **-0.7 pp (0.4), p = 0.04 (fails)** | -0.2 pp (0.6) |

Separate DiDs: dwelling decisions +3.6% (1.8), householder +1.0% (0.7); dwelling grant rate +0.8 pp
(0.6), householder +0.6 pp (0.3).

**Reading (rules from Part A).**
- **Decisions: identified, and a null.** Pre-trend and placebo both pass. No evidence that BNG
  reduced dwelling decisions relative to exempt householder decisions in the same council and
  quarter; the 95% CI rules out reductions larger than 0.8% per SD of intensity. Comparing within
  council x quarter removes the council-wide shocks (nutrient neutrality, Green Belt and NPPF
  changes, staffing) that the plain intensity DiD could not separate from BNG. This is the
  best-identified supply estimate so far.
- Householder decisions absorb about a third of the plain DiD's +3.6%, which was partly a
  council-wide rise in high-intensity councils, not specific to dwellings.
- Caution: the pre-period point estimates still dip by 2-3% in 2019-21 and recover by 2022-23, the
  same shape as the catch-up, but with SEs of ~2% they are jointly insignificant; a pre-test passing
  does not prove trends were parallel (Roth 2022). The HonestDiD-style bounds could be rerun on this
  event study.
- **Grant rate: not identified** (placebo fails), consistent with the earlier finding that the grant
  rate result is fragile.

## Addition: dose-response by intensity quintile

### Part A (written 1 Dec 2026, before estimating)

**Why.** The main estimate assumes the effect grows linearly with intensity (one coefficient per SD).
A cost channel predicts the effect should be largest where BNG costs most: decisions falling
progressively across intensity quintiles. A linear fit could hide an effect concentrated in the
top quintile, or be driven by one group.

**Design (fixed).** Same triple difference and sample, with Post x Dwelling interacted with
intensity quintile dummies (quintiles across the 205 councils, 41 each; lowest quintile = reference):
y = sum_k beta_k (Q_k x Post x Dwelling), k = 2..5, + the same fixed effects. Outcome log(1 + decisions).
Each beta_k = the change in dwelling relative to householder decisions in quintile k, relative to the
lowest quintile.

**Reported.** beta_2..beta_5 with 95% CIs, against the mean intensity of each quintile; the linear
prediction from the main estimate (beta x difference in mean standardised intensity from Q1); a joint
test that beta_2..beta_5 = 0; a test that they lie on the linear prediction (Wald, 4 restrictions after
fixing the line at the main estimate is not valid, so instead: the slope of beta_k on mean intensity,
weighted by inverse variance, with its SE from the full covariance); and the same model on the
placebo window (fake post 2021 Q1-2023 Q3).

**Reading rules.** A cost channel predicts beta_5 < 0 and a negative slope across quintiles. Dose-response
supported only if the slope is negative and significant at 5% and the placebo slope is not. A flat
profile with all CIs including 0 is read as no dose-response.

### Part B (1 Dec 2026)

Dwelling minus householder decisions after BNG, relative to the lowest intensity quintile (41
councils per quintile; SE in brackets):

| Quintile (mean intensity, SD) | After BNG | Placebo 2021-23 | Linear prediction |
|---|---|---|---|
| Q2 (-0.7) | +0.8% (4.5) | -2.9% (4.0) | +1.2% |
| Q3 (-0.2) | +6.1% (4.7) | -1.1% (4.0) | +2.6% |
| Q4 (+0.5) | +2.9% (5.0) | +4.1% (4.9) | +4.3% |
| Q5 (+1.5) | +7.2% (5.1) | -0.1% (4.2) | +7.0% |

Slope across quintiles (GLS through the reference): **+2.5% per SD (SE 1.7), p = 0.14**; joint test of
Q2-Q5 = 0: p = 0.51. Placebo slope +0.7% (1.4), p = 0.61; joint p = 0.71.

**Reading (rules above).** No dose-response in the direction of a cost channel: the top quintile,
where BNG costs most, shows no fall (+7.2%, 95% CI -2.8% to +17.2%), and the slope is positive and
insignificant. The quintile profile matches the linear estimate (+2.5% vs +2.6% per SD), so the main
result is not driven by one group or hiding a top-quintile effect. Each quintile alone is imprecise
(SE ~5%): the slope, not the individual quintiles, is the informative estimate.

## Addition: robustness of the decisions triple difference

### Part A (written 1 Dec 2026, before estimating)

**R1 HonestDiD bounds (as notes/honestdid.md).** Event study of the triple-difference term by event year
(e = -9 ... +2, reference 2022 Q4-2023 Q3), **including the transition year e = 0 (2023 Q4-2024 Q2) as its
own bin** so that event years are equally spaced (the R-R smoothness restriction needs this); full
cluster-robust covariance. Target theta = mean of e = +1 and +2. Smoothness Delta^SD(M), FLCI, grid
M in {0, 0.0025, 0.005, 0.01, 0.015, 0.02, 0.03}; relative magnitudes Delta^RM(Mbar), approximate,
Mbar in {0, 0.25, 0.5, 0.75, 1, 1.5, 2}. Reported: the interval at each value; the largest M (and Mbar)
at which a fall of 2% and of 5% is still ruled out; benchmark = largest absolute second difference of the
pre-period coefficients. Same code and checks as `src/honestdid.py` (FLCI at M = 0 equals GLS).

**R2 Short post-period.** Post = 2024 Q3-2024 Q4 only (sample ends 2024 Q4), before the December 2024
planning framework (new housing targets) could affect decisions and before the April 2025 householder
fee rise. Same triple difference.

**R3 Each type on its own.** Event study by event year of BNG intensity x event year for dwelling
decisions and for householder decisions separately (council and quarter FE). Question: is the 2019-21
dip in the triple difference driven by a householder boom in high-intensity councils (positive
householder coefficients in e = -5 to -3) or by dwellings?

**Not run now:** control for the change in each council's housing target under the December 2024
standard method (needs an MHCLG table not yet downloaded).

**Reading rules.** R1: the "no fall larger than 0.8% per SD" claim is robust to a violation of size M
if the FLCI lower bound at M stays above -0.008; report the breakdown values honestly. R2: the
estimate should be similar to the full-period one; a much smaller value would point to the
post-December 2024 policies. R3 is descriptive.

### Part B: robustness (1 Dec 2026)

**R1 HonestDiD (verification: FLCI at M = 0 = GLS, +0.019407 / SD 0.018106 both routes).**
Event-year triple-difference coefficients: -9 to -2: -0.6, -2.1, -1.4, -1.5, -2.1, -3.4, -3.2, -0.9%;
e = 0: +1.3%; e = +1: +1.5%; e = +2: +0.2%. Naive theta (mean of +1, +2 vs the reference year) **+0.9%
(SE 1.7)**: smaller than the pooled +2.6%, because the reference year is after the 2019-21 dip.

| M (pp per year^2) | 95% FLCI |
|---|---|
| 0 (linear pre-trend) | +1.9% [-1.6, +5.5] |
| 0.25 | +0.3% [-5.7, +6.3] |
| 0.5 | -1.8% [-9.9, +6.3] |
| 1.0 | -2.7% [-13.8, +8.4] |
| benchmark: pre-BNG curvature 2.3 | about [-20, +15] |

Relative magnitudes (approximate): Mbar = 0 [-2.4, +4.1]; Mbar = 0.5 [-5.3, +7.0]; Mbar = 1 [-8.2, +9.9].
Breakdown: a 2% fall is excluded only at M = 0 (and not even at Mbar = 0); a 5% fall up to M = 0.2 pp
or Mbar = 0.45. The pooled claim "no fall larger than 0.8% per SD" does **not** survive: it relies on
the 2015-23 average as the baseline; against the reference year with a linear pre-trend, falls up to
1.6% per SD are inside the interval.

**R2 short post-period (2024 Q3-Q4 only):** +2.3% (SE 1.7), 95% CI -1.1 to +5.6%; close to the full-period
+2.6%, so the December 2024 planning framework and the April 2025 householder fee rise do not drive it.

**R3 each type alone (per SD, reference year):** dwellings -2.0, -2.8, -3.1, -2.5, -3.6, -4.6, -4.4, -2.2%
before BNG, then +0.5, +1.6, -0.1%; householder about -0.7 to -1.7% in every pre-BNG year, then -0.8,
+0.1, -0.3%. **The 2019-21 dip comes from dwellings, not from a householder boom:** it is the same
catch-up as in the main intensity design. Householder decisions show a small, flat level difference
before BNG, which the triple difference removes.

**Reading.**
- The triple difference passed its pre-test because its pre-period coefficients are noisy, not because
  the catch-up is absent: the dwelling catch-up of 2019-23 is still in it.
- Robust conclusion: **no evidence that BNG reduced dwelling decisions under any restriction**, and
  falls of 5% or more per SD are excluded if the trend would have stayed close to linear (M <= 0.2 pp
  per year^2). Falls of 1-2% cannot be excluded once the catch-up is allowed to bend.
- The December 2024 policies are not behind the result (R2). Nutrient neutrality is not either
  (dropping those councils: +2.2%).
- In the write-up: report the pooled estimate with the R1 table, and describe the claim as "no
  detectable fall; large falls excluded under near-linear trends", not "falls above 0.8% excluded".
