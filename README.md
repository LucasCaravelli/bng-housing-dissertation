# Biodiversity Net Gain and the English housing market

BSc Economics dissertation (University of Exeter). How did England's mandatory Biodiversity
Net Gain (BNG, from February 2024) affect housing **supply** (planning decisions), **demand**
(house prices near registered gain sites) and, as a check, **biodiversity** around gain sites?
A toy model, in which BNG is a cost on development and possibly a local amenity, frames every
test.

Results, models and tables: **[docs/REPORT.md](docs/REPORT.md)** (section 10 has the December 2026
designs). Background and open questions: [docs/FINDINGS.md](docs/FINDINGS.md).

## Main results (December 2026)

- **Supply:** no evidence that BNG reduced decisions on housing applications. Best-identified
  design (dwellings vs exempt householder applications, same council and quarter): +2.6% per SD of
  BNG intensity (95% CI -0.8 to +5.9%); pre-trend and placebo pass. Falls of 5% or more are excluded
  if trends would have stayed close to linear (Rambachan-Roth bounds); falls of 1-2% are not.
- **Demand:** no effect on prices of homes near registered gain sites. Repeat sales (same home):
  +0.03% (SE 0.58); every design excludes effects beyond +/-3%.
- **Mechanism:** by 2025 gain sites had barely changed on the ground (farmland to habitat on +1.0% of
  site area vs controls), off-site units are bought a median 40 km from the development, and new
  homes sold so far were permitted before BNG. BNG behaves like a small cost with no visible local
  amenity yet.

## Repository layout

| Folder | Contents |
|---|---|
| `src/` | the pipeline, one script per stage (inputs, designs, figures, tables) |
| `tests/` | unit tests: estimators on simulated data, grid and quarter conversions |
| `notes/` | one file per design: **Part A** pre-specification (written before running) and **Part B** results, including every deviation |
| `docs/` | the report and the background findings |
| `inputs/` | small hand-made tables the code depends on (habitat distinctiveness crosswalk) |
| `output/` | figures (PNG and PDF) and LaTeX tables (`output/tables/*.tex`); report figures are `fig_r*`, report tables `tab_*` |
| `config.py` | all paths and the random seed |

## Data (not included)

No data are in this repository: the files are large, and several licences forbid
redistribution (eBird, HM Land Registry CCOD). The scripts expect:

- raw data under `RAW_ROOT` (set in `config.py`): `RawData-BNG/`, `RawData-Planning/`,
  `RawData-Housing/`, the eBird Basic Dataset zip;
- large working files under `WORK_ROOT` (`~/Diss Data/`): the unzipped Living England
  GeoPackage and the 50 m rasters;
- processed outputs are written to `data/` (ignored by git).

Sources: Natural England Biodiversity Gain Site Register; MHCLG planning statistics (PS1/PS2);
Welsh Government DMQS; HM Land Registry Price Paid; ONS Postcode Directory; EPC open data;
Natural England Living England 2022-23; ONS LAD boundaries; nutrient-neutrality catchments;
English Indices of Deprivation 2025; eBird Basic Dataset (Cornell Lab of Ornithology).

## Environment

```
mamba env create -f environment.yml      # creates the 'bng-diss' environment
conda activate bng-diss
python -m pytest tests -p no:cacheprovider
```

Exact versions used are in `environment.lock.yml`.

## Running

From this folder, in the order listed in [docs/REPORT.md, section 9](docs/REPORT.md#9-reproducing-everything).
Each script prints its checks; a failed check stops the script.

Report outputs are built from the saved results only:
`python src/report_figures.py` (figures `fig_r1`-`fig_r6`), `python src/report_latex.py` and
`python src/latex_tables.py` (LaTeX tables; they need `booktabs`, `threeparttable` and `amsmath`,
and each is checked to fit a default A4 text width). Figures from December 2026 onwards follow
the style of Rampling et al. (2024, Conservation Biology).

## Conventions

- Every design is pre-specified in `notes/<design>.md` before it is run; changes after seeing
  results are recorded as deviations.
- Every estimator is checked against an independent route (a second package, a hand-coded
  version or simulated data).
- Raw data are never modified; random seeds are fixed in `config.py`.
- Every estimate is reported with its 95% confidence interval; designs that fail a pre-trend or
  placebo check are reported as not identified, not dropped.
