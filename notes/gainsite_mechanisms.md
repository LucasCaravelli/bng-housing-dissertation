# Gain sites and nearby prices: where should an amenity effect show up?

Script (to write): `src/gainsite_mechanisms.py`, built on `src/gainsite_repeat.py`.

## Part A: pre-specification (written 1 Dec 2026, before any estimate)

**Why.** The pooled repeat-sales estimate is a precise null (+0.03%, SE 0.58%). A pooled null
can hide an effect that exists only where the model says it should. The toy model's amenity
channel works through eta (how much of a habitat change residents experience) and rho
(credible delivery): it predicts a price rise only where the change is **visible, valued and
reachable**. So test the subgroups where the model predicts an effect. A null *there* is much
stronger evidence that eta is close to zero than a pooled null.

**Base design (fixed).** The repeat-sales DiD of `notes/gainsite_repeat_sales.md`: same pairs,
filters, 225 sites registered 2024-25, inner 0-1 km vs outer 2-4 km, straddle = registration
between the two sales, FE site x ring, site x straddle, site x first-sale quarter, site x
second-sale quarter, SE by site. **Main version: no ring drift** (the preferred specification
after the recorded deviation); the with-drift version is reported alongside each split.

**Splits (site-level, all fixed before registration; each estimated in one regression with
Inner x Straddle x group terms, so the groups share the comparison structure).**

| Split | Predicted to show an effect | Comparison group | Source |
|---|---|---|---|
| S1 Size | site area >= 20 ha (about the median) | < 20 ha | register `siteSize` |
| S2 Habitat valued by buyers | main created habitat is woodland, heathland, wetland or individual trees | grassland (and urban) | register, `main_habitat` |
| S3 Visible change: creation vs enhancement | **creation**: >= 50% of the created-or-enhanced area is a different broad habitat type from the site's main baseline habitat | **enhancement**: < 50% (condition uplift of the same habitat) | register habitat blocks (Baseline vs CreatedOrEnhanced) |
| S4 Public access | a public right of way crosses or touches the site (point + radius) | no right of way | **new data needed** (see below) |
| S5 Distance gradient | 0-250 m > 250-500 m > 500-750 m > 750 m-1 km | outer 2-4 km | rings as in the base design |

- S3 rule: the Defra metric records creation as a change of habitat type and enhancement as an
  uplift in condition or distinctiveness of the same broad type; the register lists baseline
  and created-or-enhanced habitats separately, so the share of post-intervention area whose
  broad type differs from the site's largest baseline type measures visible change. Linear
  habitats (hedgerows, rivers) are not used. Field names are checked against the raw records
  before running; if the register does not give broad types for both blocks, S3 is reported
  as not feasible and not replaced by another rule.
- S4 needs a rights-of-way layer, which is not in the raw data. Candidate: county public
  rights-of-way data compiled nationally (licence and coverage to be checked). S4 runs only if
  the data are acquired; otherwise it is reported as not done.

**Tests and reading rules (fixed now).**
- For each split: beta for each group with 95% CI, MDE (2.8 x SE), and the difference between
  the predicted group and the comparison group.
- The amenity channel is **supported** by a split only if (i) the predicted group's beta is
  positive and significant at 5% after a Holm correction across the four difference tests
  (S1-S4), and (ii) its difference from the comparison group is positive and significant.
- **Evidence against** the amenity channel in a split: the predicted group's 90% CI lies inside
  +/-3% (TOST). If the group's MDE exceeds 3%, the split is reported as **uninformative**, not as
  a null.
- S5: the gradient is read from the four band estimates; an amenity effect predicts the
  largest effect closest to the site. Reported descriptively (no Holm adjustment).
- Each split also gets the base placebo (fake date g - 8 quarters, pairs before registration)
  by group; a split whose predicted group fails the placebo at 5% is reported as not identified.

**Power, stated now.** The pooled design has 1,327 treated pairs at 125 sites (SE 0.58%). Halving
the sample raises the SE by about 1.4x, to roughly 0.8% (MDE ~2.3%) for S1. S2 (about 33 of
225 sites non-grassland) and S4 will have few treated pairs; expect MDEs above 3% there, which
the rules above already classify as uninformative.

**Verification (before reading results).**
- V1 group assignment: hand check of 10 sites per split against the register fields.
- V2 the interacted regression reproduces the pooled beta when the groups are merged
  (beta_pooled = treated-pair-weighted combination only approximately; instead check: with a
  single group, the interacted code returns the base beta exactly).
- V3 injected +0.05 in one group only moves that group's beta by 0.05 and leaves the other's
  unchanged (to 1e-8).

## Part B: results for S1, S2 and S5 (1 Dec 2026)

S3 waits for the raw register file (OneDrive timeouts); S4 needs a rights-of-way layer. Holm
adjustments use m = 4 planned tests, as specified, although only two ran.

**Verification.** V1 group assignment matches the register fields (10 sites per split). V2 a
single all-sites group returns the base beta exactly (+0.000299). V3 +0.05 injected into one
group moves only that group's beta, by 0.05.

**Results (main = no ring drift; with-drift and placebos in `mechanisms_2026-11-06_sites.csv`).**

| Split | Group | beta (SE) | MDE | Treated pairs / sites | Placebo g-8 | Reading |
|---|---|---|---|---|---|---|
| S1 size | **>= 20 ha (predicted)** | **-0.21% (0.87)** | 2.4% | 667 / 57 | -1.2% (0.9) | evidence against (TOST pass) |
| | < 20 ha | +0.26% (0.76) | 2.1% | 660 / 68 | -0.2% (0.9) | |
| | difference | -0.48% (1.15) | | | | Holm p = 1.00 |
| S2 habitat | **woodland, heath, wetland, trees (predicted)** | **+0.16% (0.61)**; WCR bootstrap p = 0.79, 90% CI [-0.5%, +3.5%] | | 215 / **18** | -1.6% (1.2) | **uninformative** (WCR TOST fails) |
| | grassland, urban | -0.00% (0.71) | 2.0% | 1,112 / 107 | -0.4% (0.7) | |
| | difference | +0.16% (0.94) | | | | Holm p = 1.00 |
| S5 distance | 0-250 m | +1.36% (2.11) | 5.9% | 100 / 34 | +1.1% | uninformative |
| | 250-500 m | -1.41% (1.30) | 3.6% | 246 / 53 | -1.0% | uninformative |
| | 500-750 m | +0.54% (0.83) | 2.3% | 411 / 70 | -0.7% | TOST pass |
| | 750 m-1 km | -0.09% (0.94) | 2.6% | 570 / 97 | -0.5% | TOST pass |

All no-drift placebos are insignificant. With the ring drift, placebos again lean negative
(S1 large -2.3%, p = 0.04; S2 valued -2.8%, p = 0.04), as in the pooled design.

**Addition (not pre-specified): wild cluster bootstrap for S2.** Only 18 sites carry treated
pairs in the predicted group, so clustered SEs are unreliable with so few treated clusters. Wild
cluster restricted bootstrap-t, Webb weights, clusters = sites, B = 999 per grid point, CI by
test inversion over -6% to +6% (step 0.25 pp). Exact shortcut: every fixed-effect group lies
within one site, so site-constant weights commute with the FE projection (asserted). Hand
beta = pyfixest beta. Result: p = 0.79 at zero; 90% CI [-0.5%, +3.5%], 95% CI [-4.75%, +5.0%].
The intervals are irregular (the p-value surface is not smooth with 18 treated clusters), but
the conclusion is clear: the CRV1 SE (0.61%) understates uncertainty, and S2 cannot exclude a
3% effect. Reported as **uninformative**, as expected in Part A.

**Reading (rules from Part A).**
- *The amenity channel is not supported in any split*: no predicted group is positive and
  significant, and no difference is significant (Holm p = 1.00 for both).
- *Evidence against it for large sites*: homes near sites of 20 ha or more show no change,
  with 90% CI inside +/-3% (-1.6% to +1.2%). Size was the split with power; it was the one
  most likely to show a visible landscape change.
- *Valued habitats and the closest homes are uninformative*, not null: 18 woodland/heath/wetland
  sites, and only 100 treated pairs within 250 m, are too few.
- *No distance gradient*: estimates do not rise towards the site (+1.4, -1.4, +0.5, -0.1%),
  but the inner bands are imprecise.
- Implication for the toy model: consistent with eta close to zero for registered gain sites
  as delivered (mostly grassland enhancement); the test of eta where it should be largest
  (creation of woodland or wetland next to homes) needs S3, more sites, or both.
