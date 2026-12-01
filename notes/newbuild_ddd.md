# New builds vs existing homes, by BNG intensity (cost channel on prices)

Script: `src/newbuild_ddd.py`.

## Part A: pre-specification (written 1 Dec 2026, before any estimate)

**Why and model link.** BNG adds a per-dwelling cost tau to *new* homes only. If developers can pass
part of it to buyers of new homes (differentiated product), the new-build premium should rise where BNG
costs more (beta > 0). Two reasons to expect little now: (i) grandfathering (P5): homes sold in 2024-25
were almost all permitted before BNG, so they carry no BNG cost; (ii) in the model new and existing homes
share one price, so any effect on prices runs through supply, which moves slowly. A null is therefore
the expected result at this stage; a positive beta would be evidence of pass-through or anticipation.

**Data issue found before estimating (recorded).** New-build sales enter Price Paid with a registration
lag: their share of sales in the main sample is 13.8% on average in 2018 Q1-2023 Q3, then 68% of that in
2024 Q3, 59% in 2025 Q1, 52% in 2025 Q3, 25% in 2025 Q4 and about 0% in 2026. **Rule:** the sample ends in the
last quarter before two consecutive quarters below 60% of the 2018-23 level: **2025 Q2**. Robustness: end in
2024 Q4. The lag may still select which new builds are observed late in the sample (for example, bulk
registrations by large builders); the new-build share outcome below shows whether recording differs by
intensity.

**Design (fixed).** Price Paid category A sales, Jan 2018-Jun 2025, price >= GBP 20,000, in the 205
main-sample councils. Quarters 2023 Q4-2024 Q2 dropped (transition); post = 2024 Q3-2025 Q2. I = BNG
intensity per SD across councils; SE clustered by council.
log price_i = beta (I x Post x New_i) + FE(council x quarter) + FE(council x new) + FE(new x quarter)
              + FE(property type x tenure x new) + e_i.
Council x quarter effects absorb local market movements common to new and existing homes; beta is the
change in the new-build premium where BNG costs more.
- Secondary (descriptive): new-build share of sales by council and quarter, DiD on I x Post (weights:
  sales), which mixes real supply with registration timing.

**Checks.** (1) Event study by event year (e = -6 ... +1; reference 2022 Q4-2023 Q3), joint pre-period test;
(2) placebo in time, pre-BNG sales only, fake post 2021 Q1-2023 Q3; (3) end in 2024 Q4; (4) drop
nutrient-neutrality councils.

**Verification.** V1 with fully type-specific FE (council x new, new x quarter, type x tenure x new) the
stacked beta equals beta(new builds) - beta(existing) from separate DiDs, exactly. V2 hand FWL = pyfixest
on a 10% random subsample of councils (seed = config.SEED). V3 injected +0.05 recovered.

**Reading rules (fixed now).** Pass-through supported if beta > 0 and significant at 5%, the pre-period
coefficients are jointly insignificant (p > 0.10) and the placebo is insignificant. If the pre-period test
fails, not identified. Otherwise a null with its 95% CI and MDE (2.8 x SE), read as consistent with
grandfathering, not as evidence that BNG costs are never passed on.

## Part B: results (1 Dec 2026)

**Sample.** 3,755,147 sales in 205 councils (13.2% new builds); 536,455 in the post-period
(2024 Q3-2025 Q2).

**Verification.** V1 with fully type-specific FE, stacked beta = new-build DiD - existing DiD
(0.01436751, exact). V2 hand FWL = pyfixest on a 10% subsample of councils (-0.01841428, to 1e-7). V3
injected +0.05 recovered. No deviations from Part A.

| Check | beta (SE), new-build premium per SD of intensity | 95% CI |
|---|---|---|
| Main (end 2025 Q2) | +1.45% (0.52), p = 0.005 | +0.4 to +2.5 |
| Pre-period event-year coefficients | **jointly significant, p = 0.001 (fails)** | |
| Placebo 2021-23 (pre-BNG sales) | +0.24% (0.43), p = 0.57 | |
| End 2024 Q4 | +1.32% (0.56) | |
| Drop nutrient-neutrality councils | +1.33% (0.61) | |
| New-build share of sales (DiD, descriptive) | -0.5 pp (0.3), p = 0.09 | |

Event study (reference 2022 Q4-2023 Q3): e = -6 -0.2%, -5 -1.4%, -4 -1.6%, -3 -1.9%, -2 -1.2% (SE ~0.4-0.6);
**e = +1 (post): +0.3% (0.5)**.

**Reading (rules from Part A).**
- **Not identified: the pre-trend fails.** In high-intensity councils the new-build premium was 1.2-1.9%
  lower in 2019-22 than in the year before BNG and had already risen to its 2023 level before BNG. The
  pooled +1.45% compares the post-period with that lower 2018-23 average; it is the pre-existing rise,
  not a post-BNG jump.
- Against the year just before BNG, the post-BNG change is **+0.3% (95% CI -0.6 to +1.2%)**: no jump in the
  new-build premium when BNG started. Under a straight-line continuation of the 2019-23 rise the post value
  would be even lower relative to trend, so nothing here points to pass-through of BNG costs to buyers.
- Consistent with grandfathering (P5): new homes sold in 2024-25 were permitted before BNG and carry no BNG
  cost. A real test of pass-through needs sales of homes permitted after Feb 2024, which will reach Price
  Paid from about 2026-27 (and later still, given the registration lag).
- The new-build share fell slightly in high-intensity councils (-0.5 pp, p = 0.09), but registration lags
  make this uninterpretable as supply.
