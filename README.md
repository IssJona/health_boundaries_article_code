# Multiscale territorial base: mainland Portugal, Census 2021

(A Portuguese version of this file is in `LEIA-ME.md`)

This project builds a multiscale base for mainland Portugal (Census 2021). 
The finest units are the BGRI subsections and the 1 km grid. 
Above them sit sections, parishes, municipalities, ACES, ULS, NUTS III and districts. 
The variables cover demography, socioeconomics, housing, land use (COS) and health (SNS).

On this base the project runs two analyses:

- **A. Fragility to zoning.** How much does a value change when the grid is shifted?
- **B. Boundary strength.** Do administrative and health boundaries coincide with territorial discontinuities?

It also includes the robustness tests and the figures



## Folder structure

```
projeto_territorio/
├── projeto_territorio.Rproj        marks the project root for R (here package)
├── README.md / LEIA-ME.md
├── data/                           raw inputs (never modified by the scripts)
│   ├── caop_2021/                  Cont_AAD_CAOP2021.shp (parish, municipality, district boundaries)
│   ├── caop_troco_2021/            CAOP boundary segments (not used by the scripts)
│   ├── cos_2023/                   COS2023v1-S2.gpkg (or the .7z.001-.003 volumes)
│   ├── eurostat_census_grid_2021/  ESTAT_Census_2021_V3.parquet
│   ├── extras/                     geo_linkage_2024_v6.csv + SNS GeoJSON files
│   └── INE_2021/                   output.zip (BGRI 2021 + INE 1 km grid), FS 2021 Secção/SubSecção Tot.zip
├── scripts/
│   ├── py_analysis/                Python pipeline: builds the base, runs the analyses and Python figures
│   ├── R_figures_en/               R figures and maps (English labels)
│   └── R_figures/                  R figures and maps (Portuguese labels, older version)
├── resultados/                     everything produced by the scripts
│   ├── geopckg/                    GeoPackages
│   ├── tables/                     CSV tables
│   ├── figures_py/                 Python figures
│   ├── figures_R_en/               R figures (PNG 300 dpi + PDF)
│   └── intermediate/               temporary working files (parquet); can be deleted
└── manuscript/                     article drafts
```

All paths are relative to the project root, so the whole `projeto_territorio` folder can be moved or copied and everything still runs:

- **Python:** `scripts/py_analysis/paths.py` finds the root by walking up from the script location to the first folder that contains both `data/` and `resultados/`. To use another location, set the environment variable `PROJECT_ROOT`.
- **R:** the scripts use the `here` package (`here::i_am(...)`). R must be started anywhere inside `projeto_territorio`, e.g. by opening `projeto_territorio.Rproj` in RStudio.

## How to run

### Python (builds everything, conducts the analysis, outputs files fed to R, and quick figures)

```bash
pip install -r scripts/py_analysis/requirements.txt
python scripts/py_analysis/run_all.py          # all steps (1-6)
python scripts/py_analysis/run_all.py 4 5 6    # only some steps
```

| Step | Script | What it does | Main outputs |
|---|---|---|---|
| – | `paths.py` | Shared paths (inputs and outputs) | – |
| 1 | `01_prepare_inputs.py` | Extracts the BGRI and the INE grid from `output.zip`, converts the INE summary files (FS) to parquet, and checks the COS | `resultados/intermediate/` |
| 2 | `02_raster_pass.py` | Rasterizes the COS and the subsections at 10 m (EPSG:3035). Produces land-use areas by cell and by subsection, and the subsection × 1 km cell crosswalk | `resultados/intermediate/` |
| 3 | `03_build_base.py` | Builds every level and indicator, validates against the INE grid, and adds the SNS layers | `territorio_continente_2021*.gpkg`, `resumo_escalas.csv`, `validacao_grelha_ine.csv` |
| 4 | `04_boundaries_fragility.py` | Analyses A and B (uses `common_setup.py`) | `fronteiras_fragilidade_2021.gpkg`, `A_*.csv`, `B_*.csv`, `correlacoes_spearman.csv` |
| 5 | `05_robustness.py` | Sensitivity analyses | `R_*.csv` |
| 6 | `06_figures_py.py` | Python figures | `resultados/figures_py/` |


### R (figures and maps)

1. Open `projeto_territorio.Rproj` in RStudio. 
Alternatively, start R with any working directory inside `projeto_territorio`.

2. Install the packages once:

```r
install.packages(c("here", "sf", "ggplot2", "dplyr", "tidyr", "readr", "scales"))
```

3. Run all the figures:

```r
source("scripts/R_figures_en/correr_tudo.R")
```

The figures are saved to `resultados/figures_R_en/` as PNG at 300 dpi and as vector PDF.

- Colours, category names, level names and the theme are all set in `00_config.R`.
- `04_mapas.R` defines two reusable functions to create maps with any of the indicators avaliable at each level:
  - `mapa_fronteiras(nivel, categoria)` maps boundary strength for any level.
  - `mapa_multiescala(indicador, niveis)` shows the same indicator side by side at several levels.


## Outputs

**GeoPackages** (`resultados/geopckg/`), all in EPSG:3035 (ETRS89-LAEA):

- `territorio_continente_2021.gpkg`:
  - grids of 1, 2, 5 and 10 km;
  - section, parish, municipality, ACES, ULS, NUTS III and district;
  - hospital institutions (2021);
  - the `resumo_escalas` table.
- `territorio_continente_2021_subseccoes.gpkg`: BGRI 2021 subsections, about 203 000 polygons. It is a separate file because of its size.
- `fronteiras_fragilidade_2021.gpkg`: boundary segments with their strength (`fronteiras_<level>`) and 1 km cells with their fragility (`celulas_1km_fragilidade`).

All polygon layers have the same columns, so you can switch scale in QGIS and keep the same symbology.

**Column, layer and table names are in Portuguese.** They are the data schema, and the scripts depend on them. 

## Common terms and translations:

| Portuguese | English |
|---|---|
| grelha | grid |
| secção / subsecção | section / subsection |
| freguesia | parish |
| município | municipality |
| distrito | district |
| fronteira | boundary |
| força | strength |
| fragilidade | fragility |
| razão | ratio |
| ic95_inf / ic95_sup | 95% CI lower / upper |
| pares | pairs |
| demografia | demography |
| socioeconomia | socioeconomics |
| habitação | housing |
| uso_solo | land use |

## Sources

| Data | Source | Native level |
|---|---|---|
| Population, sex, age, employed persons, place of birth, residence one year before | Eurostat, Census 2021 grid (v3) | 1 km cell |
| Residents by sex and age, buildings (period of construction, condition), dwellings (vacant, rented), households | INE, Census 2021 summary file (Ficheiro Síntese) by subsection (**final data**) | Subsection |
| Education, unemployment, activity, sector, nationality, retirees, 75+ | INE, Census 2021 summary file by section (**final data**) | Section, allocated to subsections in proportion to residents |
| Subsection boundaries | INE, BGRI 2021 | – |
| Land use | DGT, COS2023 v1 (Series 2) | Polygons (minimum mapping unit 1 ha) |
| Parish, municipality and district boundaries | DGT, CAOP 2021 | – |
| NUTS III 2013, ACES, ULS 2024 | `geo_linkage_2024_v6.csv` | 2013 parish |
| Primary care (registered users, users with a family doctor) | SNS Transparency Portal, December 2021 | ACES |
| Emergency visits and beds, 2021 | SNS Transparency Portal | Institution (point) |

## Method

1. **Rasterization.** The COS and the subsections were rasterized on a 10 m grid (EPSG:3035). This gives the area of each land-use class per cell and per subsection, and a crosswalk between subsections and 1 km cells.
2. **Eurostat variables in subsections.** The population of each 1 km cell was split among the subsections that intersect it, in proportion to the BGRI residents in each piece. At the administrative levels these variables are therefore **estimates**, which is why they have decimals.
3. **BGRI variables in grid cells.** Each subsection was split among cells in proportion to its residential area (COS 1.1.x). On the grid these variables are estimates.
4. **Aggregation.** Higher levels sum the counts and compute the indicators only at the end. Totals match at every level: 9 871 565 inhabitants (Eurostat) and 9 855 909 residents (INE, official figure for the mainland).
5. **Validation.** The INE counts allocated to the grid were compared with the INE's native 1 km grid (`validacao_grelha_ine.csv`): R² ≥ 0.997, with 2.9–4.0% of the total assigned to a neighbouring cell.
6. **Missing ratios.**
   - Ratios are left empty when the denominator is below 20 people or below 5 buildings.
   - Grid-cell density is left empty when the land area is below 10% of the cell, which happens on the coast and at the border.
7. **Area.** The area (`area_ha`, `area_km2`) is the COS area excluding the ocean. It includes inland water.

## Indicators

**Demographic and housing indicators:**

- `dens_pop_km2`, `dens_alojamentos_km2`
- `pct_0_14`, `pct_65_mais`
- `indice_envelhecimento`: ageing index, 65+ / 0–14 × 100
- `indice_dependencia`: dependency ratio, (0–14 + 65+) / 15–64 × 100
- `racio_emprego_15_64`: employed / 15–64 × 100, an approximation to the employment rate
- `pct_nasc_estrangeiro`: % born abroad
- `pct_mudou_residencia_1ano`: % who changed residence in the previous year
- `racio_sexos_h100m`: men per 100 women
- `dim_media_agregado`: mean household size
- `aloj_por_edificio`: dwellings per building

**Socioeconomic indicators:**

- `pct_ensino_superior_15mais`: % with higher education, aged 15+
- `taxa_desemprego`: unemployment rate
- `pct_reformados`: % retirees
- `pct_nac_estrangeira`: % foreign nationality
- and others

**Land-use and distance indicators:**

- `pct_<COS class>`: % of area in each class
- `pct_artificializado`: sum of classes 1.x
- `verde_urbano_m2_hab`: COS 1.8.1.1 area per inhabitant
- `dist_inst_hospitalar_km`: straight-line distance to the nearest hospital institution point. Only available on the 1 km grid and in subsections.

**Health indicators (ACES):**

- `csp_dez2021_*`: SNS indicators
- `csp_inscritos_por_100_hab`: registered users / Census population × 100

## The `resumo_escalas` table

For each indicator and level it gives:

- the number of units;
- the distribution (minimum, p10, median, p90, maximum);
- the coefficient of variation;
- **`pct_variancia_1km_explicada`**, the share of the variance between 1 km cells that is retained after aggregation to that level. The lower it is, the more heterogeneity is hidden inside the units.

Weights are population for demographic indicators, and area for density and land use.

## Boundary and fragility analyses

### B. Boundary strength

1. For every pair of neighbouring 1 km cells (about 180 000 pairs), compute the difference between the percentiles of each indicator.
2. Average these differences within each category: demography, socioeconomics, housing and land use.
3. Compare pairs that cross the boundary of a level with interior pairs that belong to different sections. This keeps values repeated within a section from pulling the interior difference down.
4. Stratify the comparison by density.
5. Compute 95% confidence intervals with a spatial block bootstrap (50 × 50 km blocks, 500 replicates).

Outputs:

- `B_forca_fronteiras.csv`: boundary / interior ratio by level, category and indicator, with and without the section restriction.
- `B_regressao_efeito_marginal.csv`: the effect of each boundary type, with all types in one model.
- Layers `fronteiras_<level>`: each boundary segment between two units, with its strength (`forca_<category>`, `forca_global`; 1 = same as interior).

### A. Fragility to zoning

The 2, 5 and 10 km grids are shifted to every possible 1 km offset, giving 4, 25 and 100 versions. For each 1 km cell, fragility is the standard deviation of the value of its aggregated cell across versions, divided by the standard deviation between cells.

Outputs: the layer `celulas_1km_fragilidade` and the tables `A_fragilidade_por_*.csv`.

## Robustness (`resultados/tables/R_*.csv`)

- `R_robustez_forca_fronteiras.csv`: analysis B repeated in 8 variants:
  - main specification;
  - no density stratification;
  - excluding urban pairs;
  - without the section restriction;
  - 25 km and 100 km bootstrap blocks;
  - z-scores;
  - 2 km cells.
- `R_resumo_aces_uls.csv`: the largest deviation from 1 and the number of confidence intervals that include 1, for ACES and ULS.
- `R_robustez_fragilidade_uls.csv`: stability of the ULS ranking by fragility across grids (Spearman correlation).

## Limitations

- Socioeconomic variables only exist at section level. Below the section (subsections, and 1 km cells within the same section) they are estimates and do not really vary.
- The COS refers to 2023, not 2021.
- The point for each hospital institution is its headquarters, not each hospital, so the distances are indicative.
- ACES were matched to 2021 from their 2022 names (see `ACES_FIX` in `03_build_base.py`). The 55 ACES match the SNS 2021 list.
