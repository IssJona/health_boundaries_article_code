"""
Project paths, shared by every script

The project root is found automatically (like the package here in R)
    - starting from this file --> code walks up the folder tree until it finds a folder that contains both `data/` and
`resultados/`. 

Moving or copying the whole `projeto_territorio` folder anywhere keeps everything working. 

To force a different root, set the environment variable PROJECT_ROOT.

Expected layout of the project: 
---------------
projeto_territorio/
    data/                      raw inputs (never modified)
        caop_2021/             Cont_AAD_CAOP2021.shp
        cos_2023/              COS2023v1-S2.gpkg  (or the .7z.001/.002/.003 volumes)
        eurostat_census_grid_2021/ESTAT_Census_2021_V3.parquet
        extras/                geo_linkage_2024_v6.csv + SNS Transparency Portal files
        INE_2021/              output.zip, "FS 2021 Secção Tot.zip", "FS 2021 SubSecção Tot.zip"
    resultados/
        geopckg/               final GeoPackages
        tables/                final CSV tables
        figures_py/            figures made in Python
        intermediate/          working files rebuilt by the pipeline (safe to delete)
    scripts/py_analysis/       these scripts
"""


import os
from pathlib import Path


def find_root() -> Path:
    env = os.environ.get("PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve().parent
    for p in [here, *here.parents]:
        if (p / "data").is_dir() and (p / "resultados").is_dir():
            return p
    raise FileNotFoundError(
        "Project root not found: no parent folder of this script contains both 'data/' and 'resultados/'. "
        "Set the PROJECT_ROOT environment variable to the projeto_territorio folder.")


ROOT = find_root()
DATA = ROOT / "data"
RESULTS = ROOT / "resultados"
GPKG_DIR = RESULTS / "geopckg"
TABLES = RESULTS / "tables"
FIG_PY = RESULTS / "figures_py"
WORK = RESULTS / "intermediate"
for _d in (GPKG_DIR, TABLES, FIG_PY, WORK):
    _d.mkdir(parents=True, exist_ok=True)

# 1. Raw inputs ----
CAOP_SHP = DATA / "caop_2021" / "Cont_AAD_CAOP2021.shp"
COS_DIR = DATA / "cos_2023"
COS_GPKG_NAME = "COS2023v1-S2.gpkg"
COS_LAYER = "COS2023v1"
EUROSTAT_GRID = DATA / "eurostat_census_grid_2021" / "ESTAT_Census_2021_V3.parquet"
LINKAGE_CSV = DATA / "extras" / "geo_linkage_2024_v6.csv"
SNS_CSP = DATA / "extras" / "utentes-inscritos-em-cuidados-de-saude-primarios.geojson"
SNS_URGENCIAS = DATA / "extras" / "atendimentos-por-tipo-de-urgencia-hospitalar-link.geojson"
SNS_CAMAS = DATA / "extras" / "lotacao-praticada-por-tipo-de-cama.geojson"
INE_DIR = DATA / "INE_2021"
INE_OUTPUT_ZIP = INE_DIR / "output.zip" # BGRI_2021.shp + Grid_1k_2021.shp (definitive)

# 2. Intermediate files (created by py 01 and 02) ----
W_BGRI_GEOM = WORK / "bgri_geom.parquet" # subsection polygons, EPSG:3035
W_FS_SUBSEC = WORK / "fs_subsec_raw.parquet" # INE summary file by subsection
W_FS_SEC = WORK / "fs_sec_raw.parquet" # INE summary file by section
W_INE_GRID = WORK / "ine_grid_raw.parquet" # INE native 1 km grid (validation only)
W_COS_CLASSES = WORK / "cos_classes.parquet"
W_SS_INDEX = WORK / "ss_index.parquet"
W_COS_GRID = WORK / "cos_grid.parquet"
W_COS_SS = WORK / "cos_ss.parquet"
W_XWALK = WORK / "xwalk.parquet"

# 3. Final outputs ----
GPKG_BASE = GPKG_DIR / "territorio_continente_2021.gpkg"
GPKG_SUBSEC = GPKG_DIR / "territorio_continente_2021_subseccoes.gpkg"
GPKG_FRONT = GPKG_DIR / "fronteiras_fragilidade_2021.gpkg"


def cos_gpkg() -> Path:
    """COS2023 GeoPackage: use data/cos_2023/COS2023v1-S2.gpkg if present, otherwise extract it from the .7z volumes."""
    direct = COS_DIR / COS_GPKG_NAME
    if direct.exists():
        return direct
    extracted = WORK / COS_GPKG_NAME
    if extracted.exists():
        return extracted
    vols = sorted(COS_DIR.glob("*.7z.0*"))
    if not vols:
        raise FileNotFoundError(f"COS2023 not found: put {COS_GPKG_NAME} (or its .7z volumes) in {COS_DIR}")
    import py7zr, multivolumefile
    with multivolumefile.open(COS_DIR / vols[0].name.rsplit(".", 1)[0], mode="rb") as mv:
        with py7zr.SevenZipFile(mv, "r") as z:
            z.extractall(WORK)
    return extracted
