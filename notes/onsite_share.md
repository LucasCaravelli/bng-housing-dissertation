# How much BNG is delivered on site, and how local is off-site delivery? (parameter s)

Script: `src/onsite_share.py`. Inputs: register allocations and sites (6 Nov 2026, from
`register.py`), PS1/PS2 grants, the 50 m unit raster, ONSPD.

## Part A: pre-specification (written 27 Nov 2026)

**What has been seen before writing this.** Feasibility counts only: 2,977 distinct developments
in the allocation table (3,437 rows); about 64,300 major and minor *dwelling* permissions
granted 2024 Q2-2026 Q2; 1,196 developments (40%) with a valid English postcode in the project
name; 298 of 318 allocating-authority names match the 306 planning units exactly. No ratio,
share or distance below has been computed.

**Model link (FINDINGS 2).** In the toy model *s* is the share of BNG units delivered locally:
on site, or off site close enough to be felt as amenity near the homes. As *s* -> 0 BNG is a
pure cost locally (P3). Mancini et al. (2024) assume the status quo is mostly on site, from
zu Ermgassen et al. (2021: ~95% on developer land, early adopters, before mandation). This
design gives the first post-2024 evidence, in two parts.

### Part 1: how common is buying registered off-site units?

- Numerator *N_off*: distinct developments (developer reference) in the allocation table,
  6 Nov 2026.
- Denominator *N_perm*: permissions granted for **all major and minor development** in England
  (PS2 "major total (all)" + "minor total (all)"; householder and other categories excluded),
  in the window below.
- Window: main = decisions 2024 Q3-2026 Q2 (the supply design's post window; decisions in
  2024 Q1-Q2 mostly concern applications made before BNG). Sensitivity: 2024 Q2-2026 Q2 and
  2025 Q1-2026 Q2.
- **Reading: o_low = N_off / N_perm is a lower bound on the share of BNG-liable permissions
  that use registered off-site units.** The numerator is too small (units are bought when the
  BNG condition is discharged, often months after permission; statutory credits are not in
  the register), and the denominator is too large (it includes exempt permissions: de minimis,
  self-build, and applications made before 12 Feb / 2 Apr 2024). So the share relying wholly on
  site is **at most** 1 - o_low. No two-sided bound on *s* is claimed: an upper bound on
  off-site use needs counts of exempt permissions and of credit purchases, which are not
  available (stated as a limitation).
- Also, per planning unit (main sample, 205 councils): o_low_j and its association with BNG
  intensity (Spearman correlation and a weighted OLS of o_low_j on intensity, weights =
  N_perm_j). Model prediction: where fringe habitat is valuable (high *b*), on-site delivery is
  harder, so off-site buying is higher. Descriptive association, not causal.

### Part 2: how local is off-site delivery?

- Unit: allocation row (development x gain site), 3,437 rows. Gain-site authority = the planning
  unit containing the site point (unit raster; nearest unit within 1 km if the point falls
  off the coast; the Internally Removed site has no point and is excluded).
- Allocating authority: name in the allocation, mapped to the 306 units. Rules: drop the " LPA"
  suffix; repair text encoding (e.g. "Kingâ€™s Lynn" -> "King's Lynn"); pre-merger names via
  the PS2 name history and the merger table; **county councils and development corporations
  are their own category** (they decide their own schemes and have no single unit), reported
  separately and excluded from the same-authority share.
- **Same-authority share** = gain site in the allocating unit; **neighbouring share** = units that
  share a boundary (LAD/park polygons touching); otherwise "further". Reported weighted by
  allocation rows and by biodiversity units (area + hedgerow + watercourse units).
- **Distance** (subset with a postcode in the project name): development postcode centroid to
  the gain-site point, km. Kept only if the postcode lies inside the allocating unit (guards
  against applicant addresses). Report median, IQR, and shares within 5, 10 and 20 km,
  row- and unit-weighted.
- Comparison with Duffus et al. (2025): 38% same LPA, 26% neighbouring (their sample; TODO:
  verify the figures and definitions against the paper).

**Checks.**
- S1 Allocation rows 3,437 and developments 2,977 reproduced from the register file.
- S2 Every allocating name either maps to one unit or is in the county/corporation category;
  the list of mapped non-exact names is printed and inspected.
- S3 Every gain site with a point gets a unit; sites assigned by the nearest-unit rule listed.
- S4 Distances computed two ways: British National Grid Euclidean vs geodesic from
  latitude/longitude (pyproj), agreeing within 0.5%.
- S5 Postcode-in-LPA filter: share kept reported; results also shown without the filter.

**Reading rules (fixed now).**
- o_low is reported as a lower bound, never as "the share using off-site".
- Locality: if most units are delivered outside the buying authority, Mancini et al.'s
  "mostly local" assumption fails for the off-site part; if most are within ~10 km, off-site
  delivery is still plausibly local amenity.
- The intensity association is read as supporting the cost mechanism only if positive and
  significant at 5%; otherwise "no evidence".

## Part B: results (27 Nov 2026)

**Checks.** S1 3,437 rows / 2,977 developments. S2 318 allocating names: 302 mapped to units
(non-exact: King's Lynn after the encoding repair, Ryedale -> North Yorkshire, Carlisle ->
Cumberland, Hull City Council -> Kingston upon Hull), 15 county councils, 1 development
corporation. S3 all 261 gain sites with allocations lie inside a unit. S4 grid vs geodesic
distance: median relative difference 0.03%, max 0.17%. S5 98% of project-name postcodes lie in
the allocating unit (1,355 of 1,385); results with and without the filter are the same.
*Deviation (code, found before reading results):* "Hull City Council" was first classed as a
county council; it is a unitary authority under another name. Fixed with an explicit alias;
it moved one allocation and changed no share by more than 0.1 pp.

### Part 1: how common is buying registered off-site units?

| Window (decisions) | Developments with registered off-site units | Major + minor permissions | Lower bound on off-site use | At most wholly on site |
|---|---|---|---|---|
| **2024 Q3-2026 Q2 (main)** | 2,977 | 153,480 | **1.9%** | **98.1%** |
| 2024 Q2-2026 Q2 | 2,977 | 174,383 | 1.7% | 98.3% |
| 2025 Q1-2026 Q2 | 2,977 | 113,613 | 2.6% | 97.4% |

By council (205, main window): median 2.1% (10th-90th percentile 1.0-4.1%). **No association
with BNG intensity** (Spearman rho 0.05, p = 0.46; WLS +0.09 pp per SD, SE 0.09, p = 0.35).

### Part 2: how local is off-site delivery?

| Where the gain site is, relative to the buying authority | % of allocations | % of biodiversity units |
|---|---|---|
| Same authority | 21.3 | **39.2** |
| Neighbouring authority | 29.2 | 29.4 |
| Further away | **49.4** | 31.4 |

(Authorities located; 1.9% of rows, 1.4% of units, are county-council or corporation schemes.)

| Distance, development postcode -> gain site (1,355 allocations) | Rows | Units |
|---|---|---|
| Median | **40 km** | **26 km** |
| Interquartile range | 19-96 km | 15-52 km |
| Within 5 km | 1.8% | 1.2% |
| Within 10 km | 9.2% | 15.1% |
| Within 20 km | 27.0% | 41.2% |

**Reading (rules from Part A).**
- *Off-site use is rare, as a lower bound.* At least 1.9% of major and minor permissions decided
  since mid-2024 bought registered off-site units; at most 98% relied wholly on site (or on
  credits, or had not yet discharged the condition). This is consistent with zu Ermgassen et al.'s
  ~95% on developer land, but it is a one-sided bound: exemptions and unregistered routes are
  not observed.
- *Off-site delivery is mostly not local.* Half of the developments buying off-site units buy
  them outside their own and neighbouring authorities, and the median distance is 40 km;
  only 9% of purchases are within 10 km. Larger purchases are more local (39% of units in the
  same authority, median 26 km), close to Duffus et al.'s 38% same-LPA figure (TODO: verify
  their definition).
- *For the toy model.* On-site delivery dominates, so for most developments *s* is high and
  the habitat stays near the homes. Where BNG is met off site, *s* is effectively close to
  zero locally: the habitat is usually tens of kilometres away, so that part is a pure cost
  locally (P3). This is consistent with the near-zero price effects near gain sites: the homes
  near a gain site are rarely the homes whose BNG it offsets. Mancini et al.'s "mostly local"
  status quo holds for on-site delivery but not for the off-site market.
- *Intensity:* no evidence that councils with more valuable fringe habitat buy more off site
  (reading rule: "no evidence").
- *Limits.* Allocation dates are not published, so timing cannot be matched; the numerator
  misses statutory credits and undischarged conditions; the denominator includes exempt
  permissions; distances cover the 39% of allocations (1,355 of 3,437) with a usable postcode.
