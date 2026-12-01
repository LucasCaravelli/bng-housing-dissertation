# Was there a rush of applications before BNG became mandatory?

Script: `src/anticipation.py`.

## Part A: pre-specification (written 30 Nov 2026, before counting)

**Why.** BNG applies to applications made from 12 Feb 2024 (major) and 2 Apr 2024 (small sites).
Developers had an incentive to submit before then. A rush matters for the designs: it
inflates decisions in 2024 (pre-BNG applications decided late), and it would mean the
cost was large enough to move behaviour (the toy model's cost channel, through anticipation).
The pilot found no rush in *decisions*; this checks *applications*. Known confounder: the
English planning-fee rise of 6 Dec 2023 (+35% majors, +25% others), which also invites a rush,
in the same weeks. The April 2025 householder fee rise is a positive control (a rush there
shows the method can detect one).

**Three checks**
- A *National (PS1, quarterly):* applications received, England, 2019 Q1-2026 Q2, year-on-year
  change by quarter. Rush if 2023 Q4 or 2024 Q1 growth exceeds the 2019-2023 mean year-on-year
  growth (excluding 2020-21) by more than 2 SD. Cannot separate BNG from the fee rise.
- B *By intensity (PS1, council x quarter, main sample):* event study of log(1 + applications
  received) on intensity (per SD) x quarter, LPA and quarter FE, reference 2023 Q2, SE by LPA.
  The fee rise hits all councils alike, so it is differenced out. A BNG rush predicts positive
  coefficients in 2023 Q4-2024 Q1 and a dip after. Rush if the 2023 Q4 or 2024 Q1 coefficient is
  positive and significant at 5%. (Received counts all application types, including exempt
  householder, so this is diluted towards zero.)
- C *Weekly (PlanIt, application level):* Northumberland and Cumberland (England) vs Scottish
  Borders (no BNG), non-householder applications by week of start date. Excess = count in the
  4 weeks before 12 Feb 2024 (and before 2 Apr 2024) relative to the mean of the preceding 8
  weeks; compared with the same calendar weeks in 2023 and 2025, and with Scottish Borders.
  Rush if the English excess before 12 Feb 2024 is above every comparison (2023, 2025, Scotland).
  Descriptive, two English councils only.

**Reading.** BNG rush supported only if B or C indicates it (A alone is confounded by the fees).

## Part B: results (30 Nov 2026)

**A National (PS1).** Baseline year-on-year growth in applications received (2019-23, excluding
2020-21): mean -10.0%, SD 4.6.

| Quarter | Received | Year on year | z | Rush? |
|---|---|---|---|---|
| 2023 Q4 (fee rise, 6 Dec) | 84,683 | -9.1% | +0.2 | no |
| 2024 Q1 (BNG majors, 12 Feb) | 85,692 | -10.9% | -0.2 | no |
| 2024 Q2 (BNG small sites, 2 Apr) | 84,333 | -8.8% | +0.3 | no |
| **2025 Q1 (positive control: householder fee doubled 1 Apr 2025)** | 88,654 | **+3.5%** | **+2.9** | **yes** |

**B By intensity (205 councils, ref 2023 Q2).** Intensity x quarter on log(1 + received):
2023 Q4 -0.004 (SE 0.010), 2024 Q1 +0.003 (0.010), 2024 Q2 +0.002 (0.011), 2024 Q3 +0.010 (0.012);
none significant. High-intensity councils show no extra rush.

**C Weekly (PlanIt).** Non-householder applications in the 4 weeks before each deadline relative
to the 8 weeks before (1.0 = no change):

| Area | Deadline | 2023 | **2024** | 2025 |
|---|---|---|---|---|
| England (Northumberland + Cumberland) | 12 Feb | 1.22 | **1.19** | 1.76 |
| England | 2 Apr | 1.30 | **1.22** | 0.86 |
| Scottish Borders (no BNG) | 12 Feb | 1.36 | **1.03** | 1.59 |
| Scottish Borders | 2 Apr | 1.09 | **1.17** | 0.91 |

The usual January-February rise after the Christmas lull shows every year; the 2024 English
ratio is not above the same weeks in 2023 (or 2025). By the rule: no rush. Data caveat: the
PlanIt England file has only 3,021 applications in 2025 (6,000-7,500 in other years), a likely
scraping gap, so the 2025 column is unreliable; the 2023 comparison alone already rules out a rush.

**Reading.** No evidence of a rush of applications before BNG became mandatory: not nationally
(the fee-rise positive control in 2025 Q1 shows the method detects a rush when there is one),
not differentially in high-intensity councils, and not week by week in two English councils.
Implications: (i) no anticipation bias in the 2024 decisions used by the designs; (ii)
consistent with BNG's expected cost being small relative to development margins (toy model:
a small Delta tau), or with the policy being anticipated since 2021 (Environment Act) and its
start date known and repeatedly delayed, leaving little to gain from bringing applications
forward. Descriptive; the December 2023 fee rise would, if anything, have added to a rush.
