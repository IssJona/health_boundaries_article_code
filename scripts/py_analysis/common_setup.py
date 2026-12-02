"""
Shared setup (loaded by py 05 - no need to run it alone)
    - reads the 1 km cells, assigns each cell to its administrative and health units 
    - computes the 22 analysis indicators
"""
import os, time, numpy as np, pandas as pd, geopandas as gpd, pyogrio
from shapely import LineString, MultiLineString, line_merge, box

from paths import *
GP = GPKG_BASE; GS = GPKG_SUBSEC; OUT = GPKG_FRONT; TB = TABLES
rng = np.random.default_rng(2021); NB = 500; t0 = time.time()
def log(*a): print(f"[{time.time()-t0:5.0f}s]", *a, flush=True)

g = pyogrio.read_dataframe(GP, layer="grelha_1km", read_geometry=False)
ne = g.grd_id.str.extract(r"N(\d+)E(\d+)").astype(np.int64)
g["E"] = ne[1] // 1000; g["N"] = ne[0] // 1000; g["cell"] = g.E * 100000 + g.N
CNT = ["pop_total", "nasc_outro_ue", "nasc_fora_ue", "mudou_dentro_pais", "veio_estrangeiro", "residentes", "res_0_14",
       "res_15_24", "res_25_64", "res_65_mais", "agregados", "agregados_1_2p", "esc_superior", "ativos", "empregados_ine",
       "desemp_a", "desemp_b", "reformados", "nac_estrangeira", "emp_primario", "alojamentos", "aloj_vagos_secund",
       "aloj_res_habitual", "aloj_arrendado", "edificios", "edif_antes_1945", "edif_nec_reparacao", "edif_3mais_pisos",
       "area_ha", "cos_residencial", "cos_industria_comercio", "cos_equipamentos", "cos_infraestruturas",
       "cos_verde_urbano", "cos_agricultura", "cos_pastagens", "cos_agroflorestal", "cos_floresta", "cos_matos"]
cells = g[["cell", "E", "N"] + CNT].copy()

# majority-area assignment of each cell to subsection -> all admin levels
xw = pd.read_parquet(W_XWALK); ssi = pd.read_parquet(W_SS_INDEX)
ssa = pyogrio.read_dataframe(GS, layer="subseccao", read_geometry=False,
                             columns=["BGRI2021", "seccao", "dicofre", "dtmn", "dt", "nuts3_2013", "aces_2021", "uls_2024"]).merge(ssi, on="BGRI2021")
c2s = xw.sort_values("px_all", ascending=False).drop_duplicates("cell")[["cell", "ssi"]].merge(ssa, on="ssi")
cells = cells.merge(c2s.drop(columns="ssi"), on="cell", how="left")
LEV = {"seccao": "seccao", "freguesia": "dicofre", "municipio": "dtmn", "aces": "aces_2021", "uls": "uls_2024",
       "nuts3": "nuts3_2013", "distrito": "dt"}

FAM = {
 "demografia": ["dens_log", "pct_0_14", "pct_65_mais", "pct_nasc_estrangeiro", "pct_mudou_1ano", "pct_agregados_1_2p"],
 "socioeconomia": ["pct_ensino_superior", "taxa_desemprego", "racio_emprego", "pct_reformados", "pct_nac_estrangeira", "pct_emp_primario"],
 "habitacao": ["pct_aloj_vagos_secund", "pct_aloj_arrendados", "pct_edif_antes_1945", "pct_edif_nec_reparacao", "pct_edif_3mais_pisos"],
 "uso_solo": ["pct_artificializado", "pct_agricultura", "pct_agroflorestal", "pct_floresta", "pct_matos"]}
ALL = [i for v in FAM.values() for i in v]
def ind(df, k=1):
    o = pd.DataFrame(index=df.index); T = df.pop_total; R = df.residentes; a = df.area_ha / 100
    r = lambda n, d, m=20: np.where(d >= m, n / d.replace(0, np.nan) * 100, np.nan)
    o["dens_log"] = np.where(a >= 0.1 * k * k, np.log10(T / a.replace(0, np.nan) + 1), np.nan)
    o["pct_0_14"] = r(df.res_0_14, R); o["pct_65_mais"] = r(df.res_65_mais, R)
    o["pct_nasc_estrangeiro"] = r(df.nasc_outro_ue + df.nasc_fora_ue, T)
    o["pct_mudou_1ano"] = r(df.mudou_dentro_pais + df.veio_estrangeiro, T)
    o["pct_agregados_1_2p"] = r(df.agregados_1_2p, df.agregados, 8)
    o["pct_ensino_superior"] = r(df.esc_superior, R - df.res_0_14)
    o["taxa_desemprego"] = r(df.desemp_a + df.desemp_b, df.ativos)
    o["racio_emprego"] = r(df.empregados_ine, df.res_15_24 + df.res_25_64)
    o["pct_reformados"] = r(df.reformados, R); o["pct_nac_estrangeira"] = r(df.nac_estrangeira, R)
    o["pct_emp_primario"] = r(df.emp_primario, df.empregados_ine)
    o["pct_aloj_vagos_secund"] = r(df.aloj_vagos_secund, df.alojamentos, 10)
    o["pct_aloj_arrendados"] = r(df.aloj_arrendado, df.aloj_res_habitual, 8)
    o["pct_edif_antes_1945"] = r(df.edif_antes_1945, df.edificios, 10)
    o["pct_edif_nec_reparacao"] = r(df.edif_nec_reparacao, df.edificios, 10)
    o["pct_edif_3mais_pisos"] = r(df.edif_3mais_pisos, df.edificios, 10)
    ha = df.area_ha.replace(0, np.nan)
    o["pct_artificializado"] = (df.cos_residencial + df.cos_industria_comercio + df.cos_equipamentos +
                                df.cos_infraestruturas + df.cos_verde_urbano) / ha * 100
    o["pct_agricultura"] = (df.cos_agricultura + df.cos_pastagens) / ha * 100
    o["pct_agroflorestal"] = df.cos_agroflorestal / ha * 100
    o["pct_floresta"] = df.cos_floresta / ha * 100
    o["pct_matos"] = df.cos_matos / ha * 100
    return o
cells = cells.join(ind(cells))
dens = cells.pop_total / (cells.area_ha / 100).replace(0, np.nan)
R = cells[ALL].rank(pct=True)
log("cells", len(cells))

