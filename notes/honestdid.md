# HonestDiD sensitivity: how far can pre-trends break before the intensity result changes?

Script: `src/honestdid.py`.

## Part A: pre-specification (written 30 Nov 2026, before any estimate)

**Why.** The intensity DiD (+0.036 per SD, SE 0.018, log dwelling decisions) assumes high- and
low-intensity councils would have moved in parallel after 2024 without BNG. The event study shows
they did not move in parallel before: high-intensity councils were 2-4% behind in 2019-22 and
caught up by 2023. Rambachan and Roth (2023) replace exact parallel trends with a bound on how
much the post-period trend may differ from the pre-period one, and report the effects consistent
with the data under each bound. Model link: the cost channel predicts beta < 0 (fewer decisions
where BNG costs more); the question is how large a reduction the data can rule out, and under what
assumption about trends.

**Event study (fixed).** Main sample (205 councils), LPA and quarter FE, SE clustered by LPA,
intensity standardised per SD across councils. Quarterly coefficients are too noisy (SE ~0.03) for
bounds based on their changes, so quarters are grouped into **event years** aligned to BNG:
e = -9 (2015 Q1-Q3), e = -8 (2015 Q4-2016 Q3), ..., **e = -1 (2022 Q4-2023 Q3, reference)**,
e = 0 (2023 Q4-2024 Q2, transition), e = +1 (2024 Q3-2025 Q2), e = +2 (2025 Q3-2026 Q2).
Regressors: intensity x 1[event year = e] for every e except -1; the full cluster-robust covariance
matrix of the 11 coefficients is used.

**Target.** theta = average effect in e = +1 and e = +2 (weights 0, 0.5, 0.5 on e = 0, 1, 2), the
same post period as the main DiD.

**Restrictions on the post-period bias delta (delta_-1 = 0, delta_pre = the pre-period coefficients).**
1. *Smoothness, Delta^SD(M)* [primary]: the trend may bend by at most M per year per year,
   |(delta_t+1 - delta_t) - (delta_t - delta_t-1)| <= M. M = 0 is a linear extrapolation of the
   pre-trend. Grid M in {0, 0.0025, 0.005, 0.01, 0.015, 0.02, 0.03} (log points per year^2).
   Inference: fixed-length confidence interval (FLCI; Armstrong and Kolesar 2018, as in RR
   section 4): theta_hat = v'beta_hat with v chosen to minimise the 95% half-length
   sd(v) x cv(max bias(v) / sd(v)), cv(t) the 95% quantile of |N(t, 1)|.
2. *Relative magnitudes, Delta^RM(Mbar)* [secondary]: each post-period year-on-year change in delta
   is at most Mbar times the largest pre-period year-on-year change. Grid Mbar in {0, 0.25, 0.5,
   0.75, 1, 1.5, 2}. Reported as the identified set at the estimated coefficients, widened by
   1.96 x SE of the naive estimate. **Approximate:** it treats the largest pre-period change as
   known; RR's conditional (ARP) interval would be wider. Not implemented: R is not installed and
   no new dependency is added.

**Benchmarks for M.** (a) the largest absolute second difference among the pre-period coefficients
(inflated by noise, so an upper benchmark); (b) Mbar = 1 (post changes no larger than the worst
pre-period change), RR's usual reference point.

**Outcomes.** log(1 + dwelling decisions) [main]; dwelling grant rate (weighted by dwelling
decisions) [secondary]; log(1 + householder decisions) [placebo: should include 0 throughout].

**Verification (before reading results).**
- V0 binned event-study coefficients: pyfixest = hand FWL route (`fit_hand`).
- V1 FLCI at M = 0 = the GLS estimate and SE under an exactly linear pre-trend (Gauss-Markov).
- V2 worst-case bias: closed form = linear program over delta (scipy linprog), for each M.
- V3 Monte Carlo: with delta at the worst case for the chosen v, coverage of the 95% FLCI is
  ~95% (and >= 95% at a random delta in the set); 20,000 draws, seed = config.SEED.

**Reading rules (fixed now).**
- *Large reductions ruled out* (decisions) at a given M if the 95% lower bound > -0.05 (a 5%
  reduction per SD of intensity, larger than the whole 2019-22 pre-period gap). Report the
  **breakdown M**: the largest M at which this still holds; compare it with benchmark (a).
- *BNG reduced decisions* only if the 95% upper bound < 0 at M = 0 and stays below 0 up to
  benchmark (a).
- Grant rate: same with -0.02 (2 pp). Householder: the interval should include 0 at every M;
  if not, the trend restriction is doing the work and is reported as such.
- The causal reading at any M rests on that M being a credible bound on how much trends could
  change; that is a judgement, stated in the write-up, not a test result.

## Part B: results (30 Nov 2026)

**Verification.** V0 binned coefficients: pyfixest = hand FWL (to 1e-8). V1 FLCI at M = 0 = GLS
under a linear trend (+0.010981, SD 0.018201 by both routes). V2 worst-case bias: closed form = LP
over delta at M = 0.005 and 0.02. V3 coverage of the 95% FLCI (M = 0.01, 20,000 draws): 95.1% at
the worst-case delta, 99.9% at a random delta in the set. No deviations from Part A.

**Event-year coefficients (log dwelling decisions, per SD of intensity, ref e = -1 = 2022 Q4-2023 Q3).**
-9 to -2: -0.020, -0.028, -0.031, -0.025, -0.036, -0.046, -0.044, -0.022 (SE 0.014-0.026);
e = 0: +0.005; **+1: +0.016 (0.018); +2: -0.001 (0.020)**. Naive theta (mean of +1, +2) = **+0.008
(SE 0.018)**. Compared with the main DiD (+0.036), the binned estimate is smaller because the
reference year is after the catch-up, whereas the DiD averages over the whole 2015-23 pre-period.

**Smoothness, Delta^SD(M): 95% FLCI for theta.**

| M (per year^2) | Log dwelling decisions | Dwelling grant rate | Householder (placebo) |
|---|---|---|---|
| 0 (linear trend) | +0.011 [-0.025, +0.047] | +0.011 [-0.001, +0.024] | -0.000 [-0.018, +0.017] |
| 0.0025 | -0.019 [-0.078, +0.039] | +0.003 [-0.028, +0.033] | -0.009 [-0.048, +0.029] |
| 0.005 | -0.037 [-0.115, +0.041] | +0.001 [-0.043, +0.046] | -0.010 [-0.067, +0.047] |
| 0.01 | -0.047 [-0.156, +0.063] | +0.002 [-0.069, +0.072] | -0.015 [-0.105, +0.076] |
| 0.02 | -0.047 [-0.210, +0.115] | +0.002 [-0.114, +0.117] | -0.023 [-0.169, +0.123] |
| benchmark (a): max pre 2nd difference | 0.0185 | 0.0135 | 0.0175 |

**Relative magnitudes, Delta^RM(Mbar) (approximate 95% interval).** Largest pre-period change:
0.022 (decisions), 0.010 (grant rate). Decisions: Mbar = 0.5 [-0.055, +0.070]; **Mbar = 1
[-0.083, +0.098]**. Grant rate: Mbar = 1 [-0.027, +0.047]. Householder: Mbar = 1 [-0.052, +0.050].

**Breakdown values (rules from Part A).**
- Decisions: a 5% reduction is ruled out only for M <= 0.001 (benchmark 0.0185) or Mbar <= 0.41.
- Grant rate: a 2 pp reduction is ruled out only for M <= 0.001 (benchmark 0.0135) or Mbar <= 0.73.
- Significantly negative: never (not even at M = 0). Householder includes 0 at every M and Mbar.

**Reading.**
- *No evidence that BNG reduced decisions under any restriction:* every interval includes 0.
- *But large reductions cannot be ruled out* unless trends are assumed almost exactly linear
  (M <= 0.001, about a twentieth of the curvature seen before BNG) or post-BNG trend changes are
  assumed less than half the largest pre-BNG change (Mbar <= 0.41). At the natural benchmarks
  (M at the pre-period curvature, Mbar = 1) the 95% intervals run from about -8% to +10% (RM) and
  -20% to +11% (SD) per SD of intensity: uninformative.
- *Why the SD point estimate turns negative for M > 0:* the FLCI then leans on the most recent
  pre-period slope, the 2022-23 catch-up (+2.2% a year). Extrapolating that catch-up says
  high-intensity councils "should" have kept gaining, so observed post-BNG flatness reads as a
  shortfall (about -5%). Whether the catch-up would have continued is exactly what the data cannot
  tell; the 2023 Q2-2024 Q2 flat gap (earlier result) suggests it had already ended, which favours
  the small-M end of the table.
- *Implication for the write-up:* the intensity design supports "no detectable effect, with a 95%
  interval of roughly -2.5% to +4.7% per SD if the pre-trend is linear"; any stronger claim rests on
  assuming trends would have stayed close to linear. The placebo (householder) behaves as
  required, so the restriction is not manufacturing results. The triple difference (option 1)
  addresses the same threat from a different direction (it does not rely on trend extrapolation).
