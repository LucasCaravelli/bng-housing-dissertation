# Did BNG delay decisions on major housing sites? (confirmatory test)

Script (to write): `src/major_delays.py`.

## Part A: pre-specification (written 1 Dec 2026, before any estimate)

**Where this comes from (stated openly).** In `notes/supply_mechanisms.md` an outcome that was not
a main test showed that, per SD of BNG intensity, major-dwelling decisions taken after 26 weeks
*without* an extension of time rose by 2.6 pp (SE 1.3, p = 0.04) after BNG. That outcome covers only
the ~20% of major decisions made without an extension, and it was one of several outcomes. This
note tests the hypothesis on measures not yet examined. It is not independent of the first result
(same source, councils and period), so the hold-out test below is the cleanest confirmation.

**Model link.** Time is part of the fixed compliance cost f in tau = (1+theta) b p_B + f.
Rampling et al. (2024) find large developments meet BNG on site, through layout and habitat design
negotiated with under-resourced councils; that predicts longer determination for majors, not for
BNG-exempt householder applications.

**Outcomes (PS2, all not yet examined in this project).**
- **D1 late share [main]:** share of major-dwelling decisions *not* made in time, where in time =
  within 13 weeks (no extension) or within the agreed extension (performance agreement / extension
  of time). This is MHCLG's own timeliness measure and covers all major decisions.
  D1 = 1 - (decided within maximum time, excluding PAs + PA decisions in time) / all decisions.
- D2 late share among decisions *with* an extension: 1 - PA decisions in time / PA decisions.
- D3 average weeks to decision among decisions without an extension, from the PS2 time bands
  (midpoints 4, 10.5, 14.5, 21, 39 and 60 weeks for <8, 8-13, 13-16, 16-26, 26-52 and >52).
- Householder (exempt) counterparts of D1 (statutory period 8 weeks) as the comparison.

**Data step.** The extra PS2 columns are aggregated to the 2025 council units with the same rules
as `planning_panel.py` (successor mapping, sums within unit). Check: major and householder
decision totals from this extraction equal the panel's `dec_major` and `dec_hh` exactly.

**Design (as the supply mechanisms tests).** Main sample, 205 councils; 2015 Q1-2026 Q2; 2023 Q4-2024 Q2
dropped; post from 2024 Q3; I = BNG intensity per SD; SE clustered by council; shares weighted by the
number of decisions in the denominator.
- **Main estimate:** triple difference of D1, **major dwellings vs householder**, stacked by type,
  with council x quarter, council x type and type x quarter fixed effects; beta > 0 = majors more
  often late, relative to householder, where BNG costs more.
- Also: separate DiDs of D1 for majors, minors and householder; DiDs of D2 and D3 for majors.

**Checks.** (1) event study by event year with a joint pre-period test; (2) placebo in time, fake
post 2021 Q1-2023 Q3 on pre-BNG quarters; (3) drop nutrient-neutrality councils; (4) drop councils
designated or at risk of designation for poor performance is not possible with the data in hand and
is not done.

**Hold-out confirmation (fixed now, run when published).** The exploratory outcome (major decisions
after 26 weeks without an extension) and D1 are re-estimated on quarters published after this note
(2026 Q3 onwards), as post-period quarters not used anywhere so far: the DiD with the post period
restricted to the new quarters, same specification. Run once at least two new quarters exist.

**Verification.** V1 the data-step totals check above; V2 hand FWL = pyfixest for the main beta;
V3 injected +0.05 on major rows x I x Post recovered exactly.

**Reading rules (fixed now).**
- *Major-site delay supported* if the main beta > 0 and significant at 5%, the pre-period
  coefficients are jointly insignificant (p > 0.10), the placebo is insignificant at 5% and the
  householder DiD of D1 shows no effect (95% CI includes 0).
- If the main beta is insignificant: report the 95% CI and MDE; the exploratory result is then
  read as not confirmed.
- D2, D3 and minors are supporting evidence only, never a substitute for the main test.
- The hold-out result is reported whatever it shows; a supported main test with a hold-out of the
  opposite sign is reported as fragile.

## Deviation (1 Dec 2026, data only, before any estimate was seen)

The PS2 column "Total decided within maximum time (excluding PAs)" exists only for 2018 Q1-2020 Q3
and is zero in every row (never populated). D1 therefore counts decisions within the statutory
period from the PS2 time bands: within 13 weeks for major dwellings (< 8 weeks + 8-13 weeks) and
within 8 weeks for minor dwellings and householder applications, plus extension decisions made
in time. This is the statutory definition the published column was meant to hold; nothing else
changes.

## Part B: results (1 Dec 2026)

**Verification.** V1 major, minor and householder decision totals and extension counts equal the
panel's exactly; the time bands sum exactly to decisions without an extension (gap 0). V2 hand FWL =
pyfixest (beta 0.0138232). V3 injected +0.05 recovered. Deviation: in-time counts rebuilt from the
time bands (above).

**Late share (main sample).** Majors 13-16% late in 2018-22, 10-12% in 2024-26; householder 7-14%.

**Main estimate (triple difference, major vs householder, per SD of intensity):**
**+1.4 pp (SE 0.7), p = 0.053**, 95% CI -0.0 to +2.8 pp, MDE 2.0 pp.
- Pre-period event-year coefficients **jointly significant (p < 0.001): fails.** Majors in
  high-intensity councils ran ~2 pp later than usual in 2018-21 (event years -5 to -3), then fell
  back to the reference year; the post-BNG values (+1.6, +2.3 pp) return to that earlier level.
- Placebo in time: +0.5 pp (0.8), p = 0.55: passes. Without nutrient-neutrality councils:
  +1.1 pp (0.8).

**Separate DiDs.** Late share: major +0.5 pp (0.7), minor -1.0 pp (0.7), householder -0.4 pp (0.5).
Late on an extension, major: +0.15 pp (0.7). Weeks to decision without an extension, major: +0.9
weeks (0.6), householder -0.1 (0.1). None significant.

**Reading (rules from Part A).**
- **Major-site delay not supported, and the exploratory result is not confirmed.** The main
  estimate is not significant at 5% and its pre-trend fails, so it is not identified either way.
- For majors alone the late share rose by at most about 1.9 pp per SD of intensity (95% CI upper
  bound, separate DiD), against a 2024-26 late share of ~10%: any BNG delay on major sites is small.
- The earlier signal (decisions after 26 weeks without an extension) is consistent with the same
  pre-BNG pattern rather than a BNG effect: the post-BNG gap is no larger than in 2018-21.
- Hold-out: to run when 2026 Q3 and Q4 are published (not yet).
