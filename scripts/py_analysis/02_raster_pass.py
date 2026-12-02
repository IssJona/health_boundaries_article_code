"""
Step 2 - Single 10m raster pass over mainland Portugal (EPSG:3035).

Rasterises COS2023 and the BGRI subsections tile by tile (20 x 20 km tiles) and counts the pixels.
Produces:
  cos_grid.parquet: 1km cell x COS class -> pixel count
  cos_ss.parquet: BGRI subsection x COS class -> pixel count
  xwalk.parquet: subsection x 1 km cell -> pixels (all) and pixels (residential COS 1.1.x)
"""
import sys, time, numpy as np, pandas as pd, geopandas as gpd, pyogrio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from pyproj import Transformer
from shapely import box

from paths import *
RES = 10.0
TILE = 20000.0  # metres
NPX = int(TILE / RES)

cos_path = cos_gpkg()
classes = pyogrio.read_dataframe(cos_path, layer=COS_LAYER, read_geometry=False,
                                 columns=["COS23_n4_C"]).COS23_n4_C.drop_duplicates().sort_values().tolist()
cls_idx = {c: i + 1 for i, c in enumerate(classes)}  # 0 = no COS
pd.Series(classes, index=range(1, len(classes) + 1), name="cos_n4").to_frame().to_parquet(W_COS_CLASSES)
RESID = np.array([cls_idx[c] for c in classes if c.startswith("1.1.")])
NC = 128

bgri = gpd.read_parquet(W_BGRI_GEOM)[["BGRI2021", "geometry"]].to_crs(3035)
bgri["ssi"] = np.arange(1, len(bgri) + 1, dtype=np.int64)
bgri[["BGRI2021", "ssi"]].to_parquet(W_SS_INDEX)
sidx = bgri.sindex

minx, miny, maxx, maxy = bgri.total_bounds
minx = np.floor(minx / TILE) * TILE; miny = np.floor(miny / TILE) * TILE
maxx = np.ceil(maxx / TILE) * TILE; maxy = np.ceil(maxy / TILE) * TILE
tiles = [(x, y) for x in np.arange(minx, maxx, TILE) for y in np.arange(miny, maxy, TILE)]
to3763 = Transformer.from_crs(3035, 3763, always_xy=True)

acc_gc, acc_sc, acc_x_all, acc_x_res = [], [], [], []
t0 = time.time()
for k, (x0, y0) in enumerate(tiles):
    x1, y1 = x0 + TILE, y0 + TILE
    cand = sidx.query(box(x0, y0, x1, y1))
    xs, ys = to3763.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    bb = (min(xs) - 200, min(ys) - 200, max(xs) + 200, max(ys) + 200)
    cos = pyogrio.read_dataframe(cos_path, layer=COS_LAYER, bbox=bb, columns=["COS23_n4_C"])
    if len(cand) == 0 and (len(cos) == 0 or (cos.COS23_n4_C == "9.3.4.1").all()):
        continue
    tr = from_origin(x0, y1, RES, RES)
    cr = np.zeros((NPX, NPX), np.int16)
    if len(cos):
        cos = cos.to_crs(3035)
        cr = rasterize(((g, cls_idx[c]) for g, c in zip(cos.geometry, cos.COS23_n4_C)),
                       out_shape=(NPX, NPX), transform=tr, fill=0, dtype="int16")
    sr = np.zeros((NPX, NPX), np.int32)
    if len(cand):
        sub = bgri.iloc[cand]
        sr = rasterize(((g, int(i)) for g, i in zip(sub.geometry, sub.ssi)),
                       out_shape=(NPX, NPX), transform=tr, fill=0, dtype="int32")
    # 1km cell key from pixel centres (E_km, N_km) of lower-left corner
    cols = (x0 + (np.arange(NPX) + 0.5) * RES) // 1000
    rows = (y1 - (np.arange(NPX) + 0.5) * RES) // 1000
    cell = (cols[None, :].astype(np.int64) * 100000 + rows[:, None].astype(np.int64))
    cr64 = cr.astype(np.int64).ravel(); sr64 = sr.astype(np.int64).ravel(); ce = cell.ravel()
    m = cr64 > 0
    u, c = np.unique(ce[m] * NC + cr64[m], return_counts=True); acc_gc.append((u, c))
    m2 = (sr64 > 0) & (cr64 > 0)
    u, c = np.unique(sr64[m2] * NC + cr64[m2], return_counts=True); acc_sc.append((u, c))
    m3 = sr64 > 0
    key = sr64[m3] * 10**10 + ce[m3]
    u, c = np.unique(key, return_counts=True); acc_x_all.append((u, c))
    m4 = m3 & np.isin(cr64, RESID)
    u, c = np.unique(sr64[m4] * 10**10 + ce[m4], return_counts=True); acc_x_res.append((u, c))
    if k % 20 == 0:
        print(f"{k}/{len(tiles)} {time.time()-t0:.0f}s cos={len(cos)} ss={len(cand)}", flush=True)

def fold(acc):
    u = np.concatenate([a for a, _ in acc]); c = np.concatenate([b for _, b in acc])
    s = pd.Series(c).groupby(u).sum()
    return s.index.values, s.values

u, c = fold(acc_gc)
pd.DataFrame({"cell": u // NC, "cls": u % NC, "px": c}).to_parquet(W_COS_GRID)
u, c = fold(acc_sc)
pd.DataFrame({"ssi": u // NC, "cls": u % NC, "px": c}).to_parquet(W_COS_SS)
u, c = fold(acc_x_all); xa = pd.DataFrame({"ssi": u // 10**10, "cell": u % 10**10, "px_all": c})
u, c = fold(acc_x_res); xr = pd.DataFrame({"ssi": u // 10**10, "cell": u % 10**10, "px_res": c})
xa.merge(xr, how="left", on=["ssi", "cell"]).fillna({"px_res": 0}).to_parquet(W_XWALK)
print("done", time.time() - t0)
