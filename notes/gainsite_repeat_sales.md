# Gain sites and nearby prices: repeat-sales difference-in-differences

Script: `src/gainsite_repeat.py`.

## Part A: pre-specification (written 1 Dec 2026, before any estimate)

**Why.** The ring and stacked designs compare the *level* of prices near and far from a site.
Before BNG, homes within 500 m of future gain sites already sold for about 6% more than
comparable homes in the same council, so sites are selected. Hedonic controls only partly deal
with that. A repeat-sales design compares the *same home's* price change across two sales, so
anything fixed about the home and its location (size, view, school catchment, the selection
premium) drops out. Model link: the amenity channel (eta, rho, s) predicts prices up near a
site after registration; "signal of development" predicts down; the evidence so far points to
eta close to zero.

**Pairs (fixed).**
- Sales: Price Paid category A, Jan 2018 - Jun 2026, price >= GBP 20,000, English postcodes
  (`sales_resid.parquet`, the same sales and first stage as every other price design).
- A home = the address key `postcode|PAON|SAON` (upper case). Pairs = *consecutive* sales of
  the same home.
- Kept only if: neither sale is a new build; property type and tenure are the same at both
  sales (a change signals a data error or redevelopment); the sales are at least 6 months
  apart (flips and re-registrations); and the change in quality-adjusted price is not in the
  top or bottom 0.5% of all pairs (gross errors and major works).
- Outcome: dU = u2 - u1, the change in the first-stage residual (log price net of council x
  quarter effects and type x tenure x new-build effects). Council-wide price movements are
  therefore already removed.

**Sites and exposure (fixed).**
- Sites: the 423 registered sites (6 Nov 2026 register). **Treated cohorts: reference date in
  2024 Q1-2025 Q4** (225 sites; 2026 sites have at most two quarters of post-period and are
  left out). Treatment date g = quarter of the reference date (application submission).
- Rings by distance from the site edge (postcode centroid, as in the other designs): inner
  0-1 km, outer 2-4 km; 1-2 km dropped as a buffer. A pair is attached to every site within
  4 km (stacked by site); clustering handles the repetition.
- Straddle = first sale before g and second sale in or after g (q1 < g <= q2).

**Estimating equation (pair i, site s).**

dU_is = beta (Inner_i x Straddle_is) + a_{s x ring} + b_{s x straddle} + c_{s x q1} + d_{s x q2}
        + pi (Inner_i x years held_i) + e_is

- a: each ring of each site may appreciate differently on average; b: straddling pairs differ
  from others at each site; c, d: site-specific effects of the quarter of each sale (the local
  price path around each site, common to both rings); pi: a ring-specific drift per year held,
  so that slow appreciation trends near sites are not read as treatment.
- beta = the change in the price of homes within 1 km relative to homes 2-4 km away, for the
  same site and the same pair of sale dates, when registration falls between the two sales.
- Identifying assumption: without registration, the price growth of a home within 1 km would
  have matched that of a home 2-4 km from the same site sold on the same dates (after the
  ring-specific drift). Fixed differences between homes and locations are allowed.
- SE clustered by site; robustness: clustered by council (catches overlap between sites).

**Checks reported (all of them).**
1. Main (above).
2. Inner = 0-500 m only (stronger exposure).
3. Treatment date = works start where earlier than the reference date (as T3).
4. No ring-specific drift (pi = 0).
5. Placebo in time: only pairs with both sales before g, fake date g - 8 quarters.
6. Clustered by council instead of site.
And for comparison: the levels version of the same design on the same sites (sale level,
inner x post, site x ring and site x quarter FE), to show what differencing changes.

**Verification (before reading results).**
- V1 pair construction: by hand for a sample of addresses (count of sales, consecutive order,
  q1 < q2, filters); total pairs = sum over homes of (sales - 1) before filters.
- V2 beta and SE: pyfixest = hand FWL route (`fit_hand`, no singleton removal on both sides).
- V3 injected effect: add +0.05 to dU of inner straddling pairs; beta must rise by 0.05
  (to 1e-8; the design is linear).
- V4 sizes: pairs, homes, sites contributing treated pairs, treated pairs per site.

**Reading rules (fixed now).**
- Effect: beta with 95% CI; MDE = 2.8 x SE.
- Equivalence (TOST, as the other designs): "no effect larger than 3%" if the 90% CI lies
  inside +/-0.03.
- The placebo (check 5) must be insignificant at 5%; if not, the repeat-sales estimate is
  reported as not identified.
- If beta agrees with the levels designs (T1/T2, all within +/-1%), selection on fixed
  characteristics was not driving them; if it differs by more than one SE, the repeat-sales
  estimate is preferred, because it removes the selection premium.
- Known limits: homes that sell twice in 8.5 years are not a random sample (more flats,
  starter homes); works between sales are not observed (the trim removes only extreme cases).

## Part B: results (1 Dec 2026)

**Sample.** 828,290 consecutive repeat-sale pairs nationally; dropped: 103,787 involving a new
build, 13,118 with a change of type or tenure, 9,960 under 6 months apart, 7,016 trimmed
(dU outside [-0.445, +0.807]); 694,409 pairs kept (651,291 homes). Within 4 km of the 225 sites
registered in 2024-25: 70,773 pair-site rows; 55,487 in the inner or outer ring; **1,327
treated pairs (inner ring, straddling registration) at 125 sites**.

**Verification.** V1 pairs rebuilt by hand for 200 random homes: identical (sales, order,
filters, dU, quarters). V2 hand FWL = pyfixest (beta -0.0072974, SE 0.0064038, to 1e-8).
V3 injected +0.05 recovered exactly (0.0500000). V4 sizes above.

**Pre-specified results.**

| Check | beta | SE | 90% CI | TOST +/-3% |
|---|---|---|---|---|
| 1 main (with ring drift) | -0.0073 | 0.0064 | [-0.018, +0.003] | pass |
| 2 inner 0-500 m | -0.0126 | 0.0119 | [-0.032, +0.007] | fail (imprecise) |
| 3 works start as date | -0.0115 | 0.0056 | [-0.021, -0.002] | pass |
| 4 no ring drift | +0.0003 | 0.0058 | [-0.009, +0.010] | pass |
| **5 placebo, fake date g-8 quarters** | **-0.0181** | **0.0084** (p = 0.03) | | **fails** |
| 6 clustered by council | -0.0073 | 0.0070 | [-0.019, +0.004] | pass |

Ring drift (inner x years held): +0.0044 per year (SE 0.0019). Levels comparison on the same
sites: -0.0009 (0.0073), 473,783 sales; pre-period inner-minus-outer level gap -0.037.

**By the Part A rule, the main specification is not identified: its placebo fails.**

**Post-hoc diagnostics (not pre-specified; added after seeing the failed placebo).**
- Placebos at 4, 8 and 12 quarters: with the ring drift -0.012 (0.009), -0.018 (0.008),
  -0.009 (0.010), all negative; **without it -0.002 (0.008), -0.006 (0.007), +0.003 (0.009),
  all near zero**.
- Why: before registration, inner and outer homes appreciate alike for holds up to ~3 years,
  and inner homes gain ~1.5-2.8 pp more for holds of 3-6 years. A step, not a line: the linear
  drift term misfits it and pushes straddling pairs' residuals down.
- Without the drift (pre-specified check 4 and its variants): main +0.0003 (0.0058), council
  clusters +0.0003 (0.0059), inner 0-500 m -0.0044 (0.0112), works start -0.0023 (0.0050);
  every one passes TOST at +/-3%. MDE 1.6%.

**Deviation recorded.** The preferred repeat-sales estimate becomes check 4 (no ring drift),
**+0.03% (SE 0.58%), 90% CI -0.9% to +1.0%**, chosen *after* the pre-specified placebo failed.
It must be reported as such, with the failed pre-specified version alongside.

**Reading.**
- The null near gain sites survives removing fixed differences between homes: the same home's
  price change does not differ within 1 km and 2-4 km of a site when registration falls
  between its two sales. Effects larger than 3% are excluded in every specification, including
  the failed one, and larger than about 1% in the preferred one.
- The repeat-sales estimate is more precise than the levels design (SE 0.58% vs 0.73%) despite
  using an eighth of the sales, because differencing removes house-level noise.
- It agrees with the levels design (-0.1%): selection on fixed characteristics was not biasing
  the earlier estimates.
- Limits: the preferred specification was chosen after a failed check; homes that sell twice
  are not a random sample; 125 of the 225 sites contribute treated pairs.
