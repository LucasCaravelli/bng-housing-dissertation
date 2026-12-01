# Intensity DiD with Green Belt controls (post-2024 confounder)

Script: `src/greenbelt_controls.py`. Baseline design: `notes/intensity_did.md`.

## Part A: pre-specification (written 30 Nov 2026, before any estimate)

**Why.** High-intensity councils may also be Green Belt councils. The December 2024 NPPF
introduced "grey belt" release of lower-quality Green Belt land for housing, inside the BNG
post period. If Green Belt councils approved more (or more readily) after 2024 for that reason,
and Green Belt correlates with intensity, the BNG coefficient picks it up. Model link: the
control isolates the BNG cost channel (*b*) from a contemporaneous supply shock (an increase
in developable land, i.e. a fall in *c*).

**Input.** `RawData-Planning/2026-11-06_GreenBelt/green-belt.geojson` (MHCLG via
planning.data.gov.uk, 181 district polygons, a snapshot of current boundaries), reprojected to
British National Grid and rasterised on the 50 m grid of the intensity score.

**Exposure measures (fixed per council, before treatment)**
- **GB_share** (main): share of the council's land in Green Belt.
- **GB_fringe** (alternative): share of the developable 0-500 m settlement fringe zone (the
  intensity zone) in Green Belt; grey belt is mostly fringe land, so this is the closer measure.

**Timing.** NPPF published 12 December 2024. PostNPPF = 2025 Q1 onwards (decisions; the
first full quarter). The BNG Post window (2024 Q3+) is unchanged.

**Specifications** (main sample, 205 councils; quarters 2015 Q1-2026 Q2 excluding 2023 Q4-2024 Q2;
the three outcomes of the baseline; SE clustered by LPA; beta = intensity (per SD) x Post):
- G0 baseline (for reference).
- G1 + GB_share x PostNPPF.
- G2 + GB_share x quarter dummies (fully flexible; first quarter omitted, collinear with LPA FE).
- G3 region x quarter FE + GB_share x quarter.
- G4 GB_fringe x quarter instead of GB_share.
- G5 drop councils with GB_share >= 10% (a sample with little Green Belt exposure).

**Also reported.** Correlation of intensity with GB_share and GB_fringe (how bundled they are);
number of main-sample councils with any Green Belt; the G1 coefficient on GB_share x PostNPPF
(descriptive).

**Verification.** pyfixest vs the hand-coded demeaning route (extra regressors partialled out),
beta to 1e-8; Green Belt area check: rasterised Green Belt area within 1% of the polygon area.

**Reading rule (fixed now).** For each outcome, the Green Belt confounding concern is supported
if beta moves by more than one baseline SE in G2 or G3 relative to G0 (or changes sign);
otherwise the baseline is robust to Green Belt. The grant-rate result keeps its "fragile"
label unless it is significant at 5% in G2.

## Part B: results (30 Nov 2026)

**Checks.** Green Belt raster area 1,632,785 ha vs polygon 1,632,743 ha (ratio 1.0000); pyfixest =
hand route for every beta (1e-8). No deviations from Part A.

**Bundling.** 134 of the 205 main-sample councils contain Green Belt; 101 have >= 10% of their
land in it. Correlation with intensity: GB_share +0.29, GB_fringe +0.33. So high-intensity
councils are more often Green Belt councils, as feared.

beta per SD of intensity x Post (SE), and the shift from G0 in baseline SEs:

| Spec | Dwelling decisions (log) | Dwelling grant rate | Householder (placebo) |
|---|---|---|---|
| G0 baseline | +0.036 (0.018) p=0.04 | +0.008 (0.006) p=0.20 | +0.010 (0.007) p=0.16 |
| G1 + GB_share x PostNPPF | +0.029 (0.019) p=0.12 [-0.4] | +0.006 (0.006) p=0.31 [-0.3] | +0.011 (0.008) p=0.15 [+0.1] |
| G2 + GB_share x quarter | +0.025 (0.019) p=0.19 [-0.6] | +0.005 (0.006) p=0.35 [-0.4] | +0.012 (0.008) p=0.14 [+0.1] |
| G3 region x quarter + GB_share x quarter | +0.023 (0.026) p=0.38 [-0.7] | **+0.014 (0.007) p=0.05 [+1.1]** | +0.008 (0.009) p=0.41 [-0.4] |
| G4 + GB_fringe x quarter | +0.022 (0.019) p=0.25 [-0.8] | +0.006 (0.006) p=0.34 [-0.3] | +0.011 (0.008) p=0.17 [+0.1] |
| G5 drop councils with GB_share >= 10% (104 councils) | +0.037 (0.027) p=0.17 [+0.1] | +0.004 (0.007) p=0.55 [-0.6] | +0.009 (0.011) p=0.44 [-0.2] |

G1, coefficient on GB_share x PostNPPF (descriptive): dwelling decisions **+0.105 (SE 0.055)**,
grant rate +0.023 (0.020), householder -0.010 (0.020).

**Reading (rule from Part A).**
- *Dwelling decisions:* the intensity coefficient shrinks by 20-40% once Green Belt paths are
  controlled (0.036 -> 0.022-0.029) and is no longer significant; the shift stays under one
  baseline SE, so by the rule the baseline is robust to Green Belt. But part of the positive
  baseline was Green Belt: councils with more Green Belt decided about 10% more dwellings per
  unit of Green Belt share after the NPPF (p about 0.06), the grey-belt mechanism. Without
  Green Belt councils (G5) the coefficient is unchanged but less precise. Conclusion
  unchanged and strengthened: no evidence that BNG reduced dwelling decisions, and the
  positive association is partly a Green Belt effect, not BNG.
- *Grant rate:* the rule is literally triggered in G3 (+1.1 SE), but the movement comes from the
  region x quarter effects (check 4 alone gave +0.0175); adding Green Belt controls *lowers* it
  (0.0175 -> 0.0140). With Green Belt controls and no region effects (G2) it is +0.005,
  p = 0.35. By the rule it stays **fragile**: it appears only when regional shocks are absorbed.
- *Placebo:* stable in every specification.
