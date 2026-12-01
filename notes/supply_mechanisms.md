# Supply mechanisms: small sites and decision delays

Script: `src/supply_mechanisms.py`. Motivated by Rampling et al. (2024, Conservation Biology
38:e14198): in six early-adopter councils, small developments were the main buyers of off-site
units (large ones met BNG on site), and one in five BNG calculations had basic errors, half of
them approved anyway (under-resourced councils).

## Part A: pre-specification (written 1 Dec 2026, before any estimate)

**Model link.** Per-dwelling compliance cost tau = (1+theta) b p_B + f. For small sites both
parts are larger per home: the fixed cost f (ecologist, metric, legal agreement) is spread over
fewer homes, and small sites cannot meet the gain on site, so they buy units (p_B). Prediction
A: BNG reduces minor-dwelling decisions more than major ones where BNG costs more. Time is part
of f: if councils lack ecologists, BNG lengthens determination. Prediction B: more decisions
need an agreed extension of time (or exceed 26 weeks) where BNG costs more, for dwellings but
not for BNG-exempt householder applications.

**Common setup (as the main intensity DiD).** Main sample, 205 councils; quarters 2015 Q1-2026 Q2;
2023 Q4-2024 Q2 dropped (transition); post = 2024 Q3 on; I = BNG intensity standardised per SD
across councils; SE clustered by council.

**Test A: minor vs major dwellings (stacked by application type j in {minor, major}).**
- Outcome: log(1 + decisions of type j).
- Main: triple difference
  y_ijt = beta_A (I_i x Post_t x Minor_j) + FE(council x quarter) + FE(council x type)
          + FE(type x quarter) + e_ijt.
  Council x quarter effects absorb everything that hits a council's whole planning system in a
  quarter (staffing, nutrient neutrality, Green Belt and NPPF changes, fee rises). beta_A < 0
  means minor decisions fell relative to major ones where BNG costs more.
- Also reported: the two separate DiDs (minor; major) with council and quarter FE; and the
  triple difference for grant rates (weights = decisions of the type).

**Test B: extensions of time and slow decisions.**
- Outcomes (shares, weighted by decisions of the type):
  B1 extension share = decisions under a performance agreement or extension / all decisions;
  B2 slow share = decisions after 26 weeks without an extension / decisions without an
  extension.
- Main: triple difference of B1 for **minor dwellings vs householder** (exempt), stacked, with
  the same FE structure as Test A; beta_B > 0 = more extensions for dwellings where BNG costs
  more. Majors are reported separately but are near a ceiling (about 80% of major decisions
  already use extensions), so they cannot rise much.
- Also reported: separate DiDs of B1 for minor, major and householder (placebo) and of B2 for
  minor and major (householder B2 is not published).

**Checks for every main estimate.**
1. Event study by event year (as in notes/honestdid.md: e = -9 ... +2, reference 2022 Q4-2023 Q3)
   of the triple-difference term; joint test of the pre-period coefficients.
2. Placebo in time: pre-BNG quarters only, fake post 2021 Q1-2023 Q3.
3. Drop councils with any nutrient-neutrality catchment.

**Verification (before reading results).**
- V1 triple-difference beta and SE: pyfixest = hand FWL route.
- V2 with FE council x type and type x quarter only (no council x quarter), unweighted, the
  stacked beta equals beta_minor - beta_major from the two separate DiDs exactly.
- V3 injected +0.05 on minor rows x I x Post is recovered exactly.

**Reading rules (fixed now).**
- Prediction A supported if beta_A < 0 and significant at 5% (Holm across the two main tests),
  the pre-period event-year coefficients are jointly insignificant (p > 0.10) and the placebo in
  time is insignificant at 5%.
- Prediction B supported if beta_B > 0 under the same conditions.
- Otherwise: report the 95% CI and MDE (2.8 x SE); a null is "no detectable effect", with the
  CI giving the largest effect consistent with the data.
- The householder separate DiD must show no effect on B1 for any dwelling result to be read as
  BNG.

**Caveats written now.** Small sites became liable on 2 Apr 2024 and majors on 12 Feb 2024; both
are before the post period, so timing does not separate them. "Minor" includes brownfield
infill with little habitat, which dilutes Test A towards zero. Extension use was rising
nationally before BNG (minor 24% in 2015 to 61% in 2023); council x quarter effects absorb
council-wide trends only if householder and dwelling trends move together, which check 1 tests.

## Part B: results (1 Dec 2026)

**Verification.** V1 hand FWL = pyfixest (beta 0.0460450, SE to 1e-8). V2 without council x
quarter FE, stacked beta = minor DiD - major DiD exactly (0.0460450). V3 injected +0.05
recovered (0.0500000). Deviation (code only): event year 0 (2023 Q4-2024 Q2) has no
coefficient because those quarters are dropped as transition; the event study skips it.

**Triple differences (per SD of intensity; council x quarter, council x type, type x quarter FE).**

| Test | beta (SE) | p (Holm) | Pre-trend p | Placebo 2021-23 | Drop NN councils |
|---|---|---|---|---|---|
| **A decisions, minor vs major** | **+4.6% (2.3)** | 0.046 (0.09) | 0.49 | +1.4% (1.7) | +6.1% (2.5) |
| A grant rate, minor vs major | +0.8 pp (0.8) | 0.33 | 0.12 | +1.3 pp (0.7), p = 0.06 | +0.3 pp (0.9) |
| **B1 extension share, minor vs householder** | **+0.5 pp (1.0)** | 0.61 (0.61) | **0.02 (fails)** | -0.2 pp (0.7) | -0.7 pp (0.9) |
| B1 extension share, major vs householder | +1.8 pp (1.3) | 0.17 | 0.29 | +0.5 pp (1.1) | +1.8 pp (1.5) |
| B2 over 26 weeks, minor vs major | -3.4 pp (1.2) | 0.003 | 0.07 | -0.1 pp (1.5) | -3.4 pp (1.1) |

**Separate DiDs (council and quarter FE).** Decisions: minor +4.9% (1.9), major +0.3% (2.0).
Extension share: minor +0.7 pp (1.2), major +1.3 pp (1.0), householder +0.4 pp (1.2).
Over 26 weeks without an extension: minor -0.2 pp (0.6), major **+2.6 pp (1.3), p = 0.04**.

**Reading (rules from Part A).**
- *Prediction A (small sites hit harder) is not supported; the sign is the opposite.* Minor
  decisions rose relative to major ones in high-intensity councils (+4.6%, 95% CI +0.1% to
  +9.1%); not significant after Holm (p = 0.09), with a clean pre-trend and placebo. A
  differential fall in small-site decisions is ruled out at 95% (unadjusted). The positive
  overall intensity estimate (+3.6%) comes from minor dwellings (+4.9%); majors are flat (+0.3%).
  Possible reasons, not tested: small sites' habitat losses are often tiny or exempt (de minimis
  < 25 m2, self-build), so their real cost is small; or a type-specific shock correlated with
  intensity. Council-wide shocks are absorbed by the council x quarter effects.
- *Prediction B (BNG slowed decisions) is not supported for its main test:* the extension share
  for minor dwellings vs householder is +0.5 pp (CI -1.4 to +2.4) and its pre-trend fails
  (p = 0.02), so by the rule it is not identified either way. Householder extensions show no
  effect (+0.4 pp), as required.
- *Exploratory (not a main test):* major-dwelling decisions taken after 26 weeks without an
  extension rose by 2.6 pp per SD (p = 0.04), and the minor-vs-major triple difference agrees
  (-3.4 pp, p = 0.003; placebo clean; pre-trend p = 0.07, borderline). It covers only the ~20% of
  major decisions without an extension, and it is one of several outcomes, so it is a lead, not
  a finding: a pre-specified follow-up on major-site delays would be needed.
- *Model link:* no sign that BNG's per-dwelling cost bites harder on small sites (consistent
  with a small tau overall); the only delay signal is for major sites, where Rampling et al. find
  liabilities are met on site, i.e. through design work rather than unit purchases.

Outputs: `data/processed/supply_mechanisms/`; figure `output/figures/fig_m1_supply_mechanisms`.
