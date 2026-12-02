"""
Step 1 - Prepare inputs

Unzip the INE files and converts them to fast intermediate Parquet files in resultados/intermediate:
  - BGRI 2021 subsection polygons (definitive), reprojected to EPSG:3035
  - INE 2021 summary files (Ficheiros Síntese) by subsection and by section (Excel -> Parquet)
  - INE native 1 km grid (used only to validate the dasymetric allocation)
Check that the COS2023 GeoPackage is available (extracting it from the .7z volumes if needed).

"""

import zipfile, time
import pandas as pd, pyogrio
from paths import *

t0 = time.time()
def log(*a): print(f"[{time.time()-t0:5.0f}s]", *a, flush=True)

# 1. INE output.zip: BGRI 2021 polygons + native 1 km grid ----
ine_out = WORK / "ine_output"
if not (ine_out / "BGRI_2021.shp").exists():
    with zipfile.ZipFile(INE_OUTPUT_ZIP) as z:
        for m in z.infolist():
            name = m.filename.replace("\\", "/").split("/")[-1]
            if name.startswith(("BGRI_2021.", "Grid_1k_2021.")):
                ine_out.mkdir(exist_ok=True)
                (ine_out / name).write_bytes(z.read(m))
log("INE output.zip extracted")

bgri = pyogrio.read_dataframe(ine_out / "BGRI_2021.shp", columns=["BGRI2021"]).to_crs(3035)
bgri.to_parquet(W_BGRI_GEOM)
log("BGRI subsections:", len(bgri))

grid = pyogrio.read_dataframe(ine_out / "Grid_1k_2021.shp", read_geometry=False)
grid.to_parquet(W_INE_GRID)
log("INE 1 km grid cells:", len(grid))

# 2. INE summary files (Excel inside zip; member names have broken encoding, so pick by 'Sub') ----
def read_fs(zip_glob: str, out: Path):
    zp = next(INE_DIR.glob(zip_glob))
    with zipfile.ZipFile(zp) as z:
        m = next(i for i in z.infolist() if i.filename.lower().endswith(".xlsx"))
        xlsx = WORK / (out.stem + ".xlsx")
        xlsx.write_bytes(z.read(m))
    try:
        df = pd.read_excel(xlsx, header=1, dtype=str, engine="calamine")   # fast (pip install python-calamine)
    except Exception:
        df = pd.read_excel(xlsx, header=1, dtype=str)  # slower fallback (openpyxl)
    df.to_parquet(out)
    log(zp.name, "->", out.name, df.shape)

read_fs("FS 2021 Sub*.zip", W_FS_SUBSEC)
read_fs("FS 2021 Sec*.zip", W_FS_SEC)

# 3. COS2023 ----
log("COS2023:", cos_gpkg())
log("done")
