# Within-England synthetic DiD: high- vs low-intensity councils

Script: `src/england_sdid.py` (reuses the verified estimator in `src/sdid.py`).

## Part A: pre-specification (written 30 Nov 2026, before any estimate)

**Why.** The intensity event study shows high-intensity councils 2-5% below low-intensity ones in
2015-21, converging by 2023. Plain DiD compares the post period with that whole uneven pre-period,
so its estimate mixes catch-up with any BNG effect. Synthetic DiD (Arkhangelsky et al. 2021)
reweights donor councils so their pre-period path tracks the treated ones (unit weights) and
weights the pre-period quarters that best predict the post period (time weights). Unlike the
England-Wales version, every donor faces the same national policy (NPPF, fees, BNG itself,
differing only in dose). Model link: as the baseline, beta_H < 0 under the cost channel.

**Design (fixed)**
- Units: the 205 main-sample councils. **Treated: top tercile of intensity**; **donors: bottom
  tercile** (middle tercile dropped, as in robustness check 8). Terciles by council.
- Periods: quarters 2015 Q1-2026 Q2, dropping 2023 Q4-2024 Q2. Pre = 2015 Q1-2023 Q3 (35 quarters);
  post = 2024 Q3-2026 Q2 (8). One common treatment date (no staggering).
- Outcomes: log(1 + dwelling decisions) [main]; dwelling grant rate; log(1 + householder
  decisions) [placebo]. Councils with any undefined value in an outcome are dropped for that
  outcome (counts reported).
- Estimator: unit and time weights at their exact optimum (accelerated projected gradient,
  checked against SLSQP), penalties as in the paper (unit: (N_tr T_post)^(1/4) x sd of donor
  first differences; time: 1e-6 x that sd).
- Inference: jackknife over councils (Algorithm 3), valid with many treated units.

**Reported, all of them.** (1) main; (2) placebo in time: fake post 2021 Q1-2023 Q3 on pre-BNG
quarters only; (3) donors = bottom two terciles (top vs rest), with placebo SE (Algorithm 4,
200 reassignments, seed = config.SEED); (4) drop councils with >= 10% Green Belt. For each: SDID
tau, plain DiD on the same panel, pre-period fit (RMSE of the treated-minus-synthetic gap after
level matching, SDID vs DiD), effective donors.

**Verification.** V1 FISTA vs SLSQP weights (objective to 1e-8); V2 uniform weights = 2x2
means; V3 SDID tau = weighted two-way FE regression.

**Reading rules (fixed now).**
- SDID is read as dealing with the catch-up if its pre-period RMSE is clearly below DiD's
  (at least 20% lower) and the placebo in time is small (|placebo tau| < the main jackknife SE).
- If both hold: the SDID tau for dwelling decisions is the preferred within-England estimate
  of the BNG effect for high- vs low-intensity councils (causal under the SDID assumption).
  If the placebo fails, SDID does not rescue identification and is reported as such.
- Householder must show no effect (95% CI includes 0) for a dwelling result to be read as BNG.

## Part B: results (30 Nov 2026)

**Sample.** Top tercile 68 councils (intensity 0.47-0.89); bottom tercile 69 (0.03-0.28); one
council dropped from the grant-rate panel (a quarter with no dwelling decisions).

**Verification (dwelling decisions).** V1 FISTA = SLSQP (objectives equal, weights to 8e-9,
same tau); V2 uniform weights = 2x2 means = 0.0541 (the robustness check 8 value); V3 SDID tau =
weighted TWFE regression (0.04383831). No deviations from Part A.

| Spec | Outcome | SDID tau | SE (jackknife) | Plain DiD | Pre-fit RMSE cut vs DiD | Effective donors |
|---|---|---|---|---|---|---|
| **1 main: top vs bottom tercile** | **dwelling decisions (log)** | **+0.044** | 0.035 | +0.054 | 11.7% | 68.4 of 69 |
| 2 placebo in time (2021 Q1-2023 Q3) | dwelling decisions | **+0.063** | 0.030 | +0.048 | 10.4% | 68.6 |
| 3 donors = bottom two terciles | dwelling decisions | +0.025 | 0.031 (placebo 0.034) | +0.042 | 21.3% | 133.2 of 137 |
| 4 drop councils with >= 10% Green Belt | dwelling decisions | +0.096 | 0.060 | +0.064 | 13.3% | 44.8 of 46 |
| 1 main | grant rate | +0.010 | 0.013 | +0.008 | 5.9% | 68.7 |
| 2 placebo in time | grant rate | -0.003 | 0.009 | -0.009 | 6.0% | 68.9 |
| 3 donors = bottom two terciles | grant rate | +0.002 | 0.011 (placebo 0.012) | +0.007 | 10.5% | 135.5 |
| 4 drop >= 10% Green Belt | grant rate | +0.011 | 0.017 | -0.002 | 10.8% | 45.1 |
| 1 main | householder (placebo) | +0.001 | 0.016 | +0.009 | 4.2% | 68.9 |
| 2 placebo in time | householder | -0.012 | 0.013 | -0.010 | 4.6% | 68.8 |

**Reading (rules from Part A).**
- *The SDID does not rescue identification.* Both conditions fail for dwelling decisions: the
  pre-period fit improves by only 12% (rule: >= 20%), and the placebo in time is **+0.063**,
  larger than the main estimate and twice the main SE (rule: |placebo| < 0.035). For the grant
  rate the placebo is small (-0.003) but the fit barely improves (6%).
- *Why.* The unit weights stay almost uniform (68.4 effective donors of 69), as in the
  England-Wales version: the paper's ridge penalty is scaled by the noise in donors' quarterly
  changes, which is large for council-level counts, so the estimator cannot pick a donor
  subset that reproduces the treated councils' 2015-21 dip and catch-up. SDID then reduces to
  DiD with time weights.
- *What it shows instead.* The placebo confirms that, before BNG, high-intensity councils were
  already gaining on low-intensity ones at about the rate seen afterwards (+6% over 2021-23 vs
  +4% after BNG). The positive post-BNG estimates are the continuation of that convergence,
  not a BNG effect; and nothing here points to a reduction in decisions.
- *Grant rate:* +1.0 pp (SE 1.3), insignificant; placebo clean. Householder: zero (+0.001).
- *Implication.* Reweighting cannot separate BNG from the pre-existing convergence in these
  data. The natural next step is the HonestDiD-type sensitivity analysis (option 4): bound the
  effect allowing post-period trends like the pre-period ones, which is exactly the problem
  revealed here.
