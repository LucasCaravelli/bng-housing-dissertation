# Did gain sites change on the ground? Land cover 2021 vs 2025

Script (to write): `src/gainsite_landcover.py`.

## Part A: pre-specification (written 1 Dec 2026, before reading the rasters)

**Why.** Prices near gain sites do not move (repeat sales +0.03%, SE 0.58%). The model's amenity
channel needs a habitat change residents can see (eta) that is actually delivered (rho). This is
the first stage: did the land inside registered gain sites change type between 2021 and 2025,
relative to similar land nearby that is not a gain site? If not, the price null is expected
mechanically (nothing to capitalise yet); if it did, the null says buyers do not value the change.

**Data.** UKCEH Land Cover Map 2021 and 2025, 25 m rasters, Great Britain (21 target classes:
1 broadleaved woodland, 2 coniferous woodland, 3 arable, 4 improved grassland, 5 neutral, 6 calcareous,
7 acid grassland, 8 fen/marsh/swamp, 9 heather, 10 heather grassland, 11 bog, 12 inland rock, 13 saltwater,
14 freshwater, 15-19 coastal, 20 urban, 21 suburban; checked against the product documentation before
use). Copied once to `~/Diss Data/landcover/` (work files, not in git).

**Sites (fixed).**
- Main sample: registered sites with a grid reference to 100 m or better (6+ digits; the two located to
  1 km are dropped) and a **reference date on or before 30 Jun 2025**. Works start a median ~11 months
  before the reference date, so these sites had at least one growing season of works before the 2025
  imagery. Dose groups: reference date 2024 (earliest) vs Jan-Jun 2025.
- Later sites (reference date Jul 2025 onwards) are reported separately: less time since works began,
  so a smaller change is expected.
- Geometry: a disc of radius r = sqrt(area / pi) around the grid reference (the register has no
  boundaries); a 25 m pixel counts if its centre lies in the disc.

**Control discs (fixed).** For each site, 20 discs of the same radius centred on random points 2-10 km
away (seed = config.SEED), accepted only if (i) no registered gain site lies within 1 km of the centre,
(ii) the disc's dominant 2021 class equals the site disc's dominant 2021 class, and (iii) under 20% of
the disc is urban, suburban or water in 2021. Up to 2,000 draws per site; sites with fewer than 5
accepted controls are dropped (count reported).

**Outcomes (share of the disc's pixels).**
- O1 any change of class, 2021 to 2025;
- **O2 habitat gain [main]:** pixels arable or improved grassland in 2021 (classes 3, 4) that are
  woodland, semi-natural grassland, fen, heath, bog or freshwater in 2025 (classes 1, 2, 5-11, 14);
- O3 woodland gain: non-woodland in 2021 to woodland (1, 2) in 2025;
- O4 loss: semi-natural in 2021 to arable, improved grassland, urban or suburban in 2025.

**Estimate.** For each site, outcome minus the mean of its controls; the average over sites with a
95% CI from the site-level standard deviation (and a site bootstrap, 999 draws, seed = config.SEED).
Also: the same comparison for a ring 250-750 m outside each site edge (placebo: the surrounding land
should not change more than its controls), and by dose group.

**Verification.** V1 raster metadata: British National Grid, 25 m pixels, class codes within 1-21;
pixel counts in three discs checked by an independent route (rasterio window vs a mask on a
vector disc). V2 control draws reproducible with the seed, and every accepted control meets
rules (i)-(iii). V3 the mean difference equals a regression of the outcome on a site indicator with
site-group fixed effects.

**Reading rules (fixed now).**
- *Visible change delivered* if O2 for the main sample exceeds controls and the 95% CI excludes 0.
  Its size is reported as the share of site area converted (and in hectares).
- *Little visible change* if the 95% CI upper bound for O2 is below 10% of site area.
- The ring placebo must show no difference (CI includes 0); otherwise the controls are not comparable
  and the result is reported as such.
- A null means no change of **land-cover type** visible at 25 m; it does not rule out enhancement within a
  type (e.g. a better-condition grassland), which the map cannot see. Year-to-year classification noise in
  the maps is the reason for using controls; it adds noise, not bias, if it is the same for sites and
  controls.

## Part B: results (1 Dec 2026)

**Data and sample.** Both rasters on the same 25 m British National Grid; 3 bands each, band 1 = class
(values 0-21 checked). Sites with a 100 m or finer grid reference: 421 (2024: 46; Jan-Jun 2025: 68; later:
307). 13 sites dropped with fewer than 5 controls; main sample 112. Site discs in 2021 were mostly
improved grassland (185) or arable (178).

**Verification.** V1 pixel counts equal a vector-disc mask within 1%; class codes within 0-21. V2 every
control meets rules (i)-(iii); the draws reproduce with the seed. V3 the mean difference equals the
regression with site-group FE (0.00915071).

**Pre-specified results (site minus its controls, % of disc area, 95% CI).**

| Sample | Any change | **Farmland to habitat (main)** | Woodland gain | Loss of semi-natural |
|---|---|---|---|---|
| Main, registered by Jun 2025 (112) | +4.2 [-0.2, +8.6] | **+1.0 [-0.7, +2.7]** | -0.2 [-1.0, +0.6] | +0.4 [-0.9, +1.7] |
| Registered 2024 (46) | **+8.0 [+0.2, +15.9]** | +1.5 [-2.2, +5.2] | -0.4 [-0.8, +0.1] | -0.7 [-3.2, +1.7] |
| Registered Jan-Jun 2025 (66) | +1.5 [-3.6, +6.7] | +0.6 [-0.8, +1.9] | -0.1 [-1.4, +1.2] | +1.2 [-0.1, +2.5] |
| Later, Jul 2025 on (295) | +3.4 [+0.6, +6.2] | +0.9 [-0.3, +2.0] | +0.2 [-0.6, +1.0] | -0.1 [-1.3, +1.2] |

Ring 250-750 m (placebo), main sample: any change -0.1 [-1.7, +1.6]; farmland to habitat +0.3 [-0.3, +0.9]:
**passes**. (Later sites: the ring shows +1.1 [+0.0, +2.2] any change, so their controls fit less well.)

**Reading (rules from Part A).**
- **Little visible change**: on the main outcome, farmland turning into woodland, semi-natural grassland,
  fen, heath or water, gain sites differ from controls by +1.0% of their area, with a 95% upper bound of
  2.7%, far below the 10% threshold. No woodland gain at all.
- The ring placebo passes, so the controls are comparable for the main sample.

**Post-hoc (not pre-specified): which transitions?** Site minus controls, % of area (SE):

| Transition | Registered 2024 | Jan-Jun 2025 | Main |
|---|---|---|---|
| Arable to improved grassland | +6.2 (3.5) | +0.3 (2.0) | +2.7 (1.8) |
| Improved to neutral grassland | +1.6 (1.8) | +0.0 (0.1) | +0.7 (0.7) |
| Improved grassland to arable | +1.5 (1.8) | -0.3 (1.3) | +0.4 (1.1) |
| To woodland | -0.4 (0.2) | -0.1 (0.7) | -0.2 (0.4) |
| To built land | -0.6 (0.2) | +0.8 (1.4) | +0.2 (0.8) |

The extra change on the earliest sites is mainly arable land put down to grass (+6 pp, 10.4% of site area
vs 4.2% on controls; not significant at 5%), the first step of grassland creation. That is a field changing
from crop to grass, not a new woodland or wetland.

**Implication for the model and the price null.** By 2025, registered gain sites look like farmland that is
at most partly grassed over: there is little visible new habitat for nearby residents to value (eta small
for now), consistent with Rampling et al.'s finding that half of units take more than 5 years to mature.
The price null is therefore what the model predicts at this stage; it is not yet a test of whether mature
habitat would be valued. Limits: point-and-radius discs (no boundaries), 25 m classes cannot see grassland
enhancement within a class, and only two map years.
