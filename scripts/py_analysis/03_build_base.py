"""
Step 3 - Build the multiscale base for mainland Portugal (2021 Census)

Combines the Eurostat 1km grid, the INE summary files (subsection and section), COS2023,
CAOP 2021, the parish

NUTS III / ACES / ULS lookup and SNS data, and writes:
  resultados/geopckg/territorio_continente_2021.gpkg: grids 1/2/5/10 km, section, parish,
                                                  municipality, ACES, ULS, NUTS III, district,
                                                  hospital institutions, summary table
  resultados/geopckg/territorio_continente_2021_subseccoes.gpkg: subsections
  resultados/tables/resumo_escalas.csv: variance retained at each level
  resultados/tables/validacao_grelha_ine.csv: validation against the INE native grid

Column and layer names are kept in Portuguese - translations in ReadME
"""
import os, numpy as np, pandas as pd, geopandas as gpd, time
from shapely import box

from paths import *
OUT = GPKG_BASE
OUT_SS = GPKG_SUBSEC
t0 = time.time()
def log(*a): print(f"[{time.time()-t0:5.0f}s]", *a, flush=True)

# 1. Variables considered and organiztion ----

E_VARS = ["T", "M", "F", "Y_LT15", "Y_1564", "Y_GE65", "EMP", "NAT", "EU_OTH", "OTH", "SAME", "CHG_IN", "CHG_OUT"]
S_MAP = {  # INE subsection file (native at subsection)
 "N_INDIVIDUOS": "residentes", "N_INDIVIDUOS_H": "res_homens", "N_INDIVIDUOS_M": "res_mulheres",
 "N_INDIVIDUOS_0_14": "res_0_14", "N_INDIVIDUOS_15_24": "res_15_24", "N_INDIVIDUOS_25_64": "res_25_64",
 "N_INDIVIDUOS_65_OU_MAIS": "res_65_mais", "N_EDIFICIOS_CLASSICOS": "edificios",
 "N_EDIFICIOS_CLASS_CONST_3_OU_MAIS_ALOJAMENTOS": "edif_3mais_aloj", "N_EDIFICIOS_3_OU_MAIS_PISOS": "edif_3mais_pisos",
 "N_EDIFICIOS_CONSTR_ANTES_1945": "edif_antes_1945", "N_EDIFICIOS_CONSTR_2011_2021": "edif_2011_2021",
 "N_EDIFICIOS_COM_NECESSIDADES_REPARACAO": "edif_nec_reparacao", "N_ALOJAMENTOS_TOTAL": "alojamentos",
 "N_ALOJAMENTOS_FAM_CLASS_RHABITUAL": "aloj_res_habitual", "N_ALOJAMENTOS_FAM_CLASS_VAGOS_OU_RESID_SECUNDARIA": "aloj_vagos_secund",
 "N_RHABITUAL_PROP_OCUP": "aloj_proprietario", "N_RHABITUAL_ARRENDADOS": "aloj_arrendado",
 "N_AGREGADOS_DOMESTICOS_PRIVADOS": "agregados", "N_ADP_1_OU_2_PESSOAS": "agregados_1_2p"}
C_MAP = {  # INE section file (allocated to subsections by residents)
 "N_INDIVIDUO_ENSINCOMP_NENHUM": "esc_nenhuma", "N_INDIVIDUO_ENSINCOMP_1BAS": "esc_1ciclo",
 "N_INDIVIDUO_ENSINCOMP_SEC_E_POSSEC": "esc_secundario", "N_INDIVIDUO_ENSINCOMP_SUP": "esc_superior",
 "N_INDIVIDUOS_COM_ATIVIDADE_ECONOMICA": "ativos", "N_INDIVIDUOS_EMPREGADOS": "empregados_ine",
 "N_INDIVIDUOS_DESEMPREGADOS_1EMP": "desemp_a", "N_INDIVIDUOS_DESEMPREGADOS_NOVOEMP": "desemp_b",
 "N_INDIVIDUOS_REFORMADOS": "reformados", "N_INDIVIDUOS_ESTUDANTES": "estudantes",
 "N_INDIVIDUOS_NAC_ESTRANGEIRA": "nac_estrangeira", "N_INDIVIDUOS_EMPREG_SECT_PRIM": "emp_primario",
 "N_INDIVIDUOS_EMPREG_SECT_SEC": "emp_secundario", "N_INDIVIDUOS_EMPREG_SECT_TERC": "emp_terciario",
 "N_INDIVIDUOS_75_OU_MAIS": "res_75_mais"}
B_VARS = list(S_MAP.values()) + list(C_MAP.values())
B_REN = {}
E_REN = {"T": "pop_total", "M": "homens", "F": "mulheres", "Y_LT15": "idade_0_14", "Y_1564": "idade_15_64",
         "Y_GE65": "idade_65_mais", "EMP": "empregados", "NAT": "nasc_portugal", "EU_OTH": "nasc_outro_ue",
         "OTH": "nasc_fora_ue", "SAME": "mesma_residencia_1ano", "CHG_IN": "mudou_dentro_pais",
         "CHG_OUT": "veio_estrangeiro"}

# 2. COS groups (hectares) ----
classes = pd.read_parquet(W_COS_CLASSES).cos_n4
def grp(c):
    if c == "9.3.4.1": return "oceano"
    if c.startswith("1.1."): return "cos_residencial"
    if c.startswith("1.2."): return "cos_industria_comercio"
    if c.startswith("1.3."): return "cos_equipamentos"
    if c.startswith("1.8."): return "cos_verde_urbano"
    if c.startswith("1."): return "cos_infraestruturas"
    if c.startswith("2."): return "cos_agricultura"
    if c.startswith("3."): return "cos_pastagens"
    if c.startswith("4."): return "cos_agroflorestal"
    if c.startswith("5."): return "cos_floresta"
    if c.startswith("6."): return "cos_matos"
    if c.startswith("7."): return "cos_espacos_descobertos"
    if c.startswith("8."): return "cos_zonas_humidas"
    return "cos_agua"
SUB = {"5.1.1.6": "cos_eucalipto", "5.1.2.1": "cos_pinheiro_bravo"}
cmap = pd.DataFrame({"cls": classes.index, "grp": classes.map(grp).values, "sub": classes.map(SUB).values})
COS_COLS = [g for g in dict.fromkeys(cmap.grp) if g != "oceano"] + list(SUB.values())
def cos_wide(df, key):
    df = df.merge(cmap, on="cls")
    w = df.pivot_table(index=key, columns="grp", values="px", aggfunc="sum", fill_value=0)
    s = df.dropna(subset=["sub"]).pivot_table(index=key, columns="sub", values="px", aggfunc="sum", fill_value=0)
    w = w.join(s, how="left").fillna(0) * 0.01  # px (100 m2) -> ha
    for c in COS_COLS:
        if c not in w: w[c] = 0.0
    w["area_ha"] = w[[c for c in COS_COLS if c not in SUB.values()]].sum(axis=1)  # excl. ocean
    return w[["area_ha"] + COS_COLS]

# 3. BGRI subsections ----
bgri = gpd.read_parquet(W_BGRI_GEOM)
ssi = pd.read_parquet(W_SS_INDEX)
bgri = bgri.merge(ssi, on="BGRI2021")
S = pd.read_parquet(W_FS_SUBSEC); S = S[S.SUBSECCAO.notna()]
S = S[S.MUNICIPIO.str[:2].astype(int) <= 18]
S = S[["SUBSECCAO", "SECCAO", "FREGUESIA", "MUNICIPIO"] + list(S_MAP)].rename(columns=S_MAP)
for v in S_MAP.values(): S[v] = pd.to_numeric(S[v])
C = pd.read_parquet(W_FS_SEC); C = C[C.SECCAO.notna()]
C = C[C.MUNICIPIO.str[:2].astype(int) <= 18][["SECCAO"] + list(C_MAP)].rename(columns=C_MAP)
for v in C_MAP.values(): C[v] = pd.to_numeric(C[v])
# allocate section counts to subsections by residents (fallback: dwellings, then equal)
S["_w"] = S.residentes.astype(float)
for fb in ["alojamentos"]:
    z = S.groupby("SECCAO")._w.transform("sum") == 0; S.loc[z, "_w"] = S.loc[z, fb]
z = S.groupby("SECCAO")._w.transform("sum") == 0; S.loc[z, "_w"] = 1.0
S["_w"] = S._w / S.groupby("SECCAO")._w.transform("sum")
S = S.merge(C, on="SECCAO", how="left")
for v in C_MAP.values(): S[v] = S[v].fillna(0) * S._w
S = S.drop(columns="_w").rename(columns={"SUBSECCAO": "BGRI2021", "SECCAO": "DTMNFRSEC21", "FREGUESIA": "DTMNFR21", "MUNICIPIO": "DTMN21"})
bgri = bgri.merge(S, on="BGRI2021", how="left")
assert bgri.residentes.notna().all(), "unmatched subsections"
log("bgri", len(bgri), "residentes", bgri.residentes.sum(), "esc_sup", bgri.esc_superior.sum())

# 4. crosswalk subsection x 1km cell ----
xw = pd.read_parquet(W_XWALK)
tot = xw.groupby("ssi")[["px_all", "px_res"]].transform("sum")
xw["w_ss"] = np.where(tot.px_res > 0, xw.px_res / tot.px_res.replace(0, 1), xw.px_all / tot.px_all)
xw = xw.merge(bgri[["ssi"] + B_VARS], on="ssi")
# BGRI counts -> pieces (dasymetric by residential COS area)
for v in B_VARS: xw[v] = xw[v] * xw.w_ss
# share of each cell going to each piece, by residents in piece (fallback: residential px, then all px)
def share(df, col):
    s = df.groupby("cell")[col].transform("sum")
    return np.where(s > 0, df[col] / s.replace(0, 1), np.nan)
xw["sh"] = share(xw, "residentes")
for fb in ["px_res", "px_all"]:
    m = np.isnan(xw.sh); xw.loc[m, "sh"] = share(xw, fb)[m]
log("xwalk", len(xw))

# 5. Eurostat grid (only PT cells) ----
g = pd.read_parquet(EUROSTAT_GRID)
g = g[g.CNTR_ID.str.contains("PT", na=False)].copy()
ne = g.GRD_ID.str.extract(r"N(\d+)E(\d+)").astype(np.int64)
g["cell"] = (ne[1] // 1000) * 100000 + ne[0] // 1000
for v in E_VARS: g[v] = g[v].clip(lower=0)
mainland_cells = set(xw.cell.unique())
g = g[g.cell.isin(mainland_cells)]
log("grid PT mainland cells with data", len(g), "pop", g["T"].sum())

# grid E vars -> pieces
xw = xw.merge(g[["cell"] + E_VARS], on="cell", how="left").fillna({v: 0 for v in E_VARS})
for v in E_VARS: xw[v] = xw[v] * xw.sh
ss_E = xw.groupby("ssi")[E_VARS].sum()
log("E allocated to subsections", ss_E["T"].sum())

# 6. Base tables ----
cos_ss = cos_wide(pd.read_parquet(W_COS_SS), "ssi")
cos_g = cos_wide(pd.read_parquet(W_COS_GRID), "cell")

ss = bgri.set_index("ssi").join(ss_E).join(cos_ss)
ss[E_VARS] = ss[E_VARS].fillna(0); ss[COS_COLS + ["area_ha"]] = ss[COS_COLS + ["area_ha"]].fillna(0)

cells = pd.DataFrame(index=sorted(mainland_cells)); cells.index.name = "cell"
cells = cells.join(g.set_index("cell")[E_VARS]).join(xw.groupby("cell")[B_VARS].sum()).join(cos_g).fillna(0)
cells = cells[cells.area_ha > 0]
log("cells", len(cells), "pop", cells["T"].sum(), "residentes", cells.residentes.sum())

# 7. Linkage of ACES to area ----
L = pd.read_csv(LINKAGE_CSV, sep=";", dtype=str, encoding="utf-8-sig")
L = L[L.nuts1_2013 == "Continente"].drop_duplicates("dicofre_2013")
# ACES names in the 2022 lookup -> ACES names used by the SNS Transparency Portal in 2021
ACES_FIX = {
 "ACES Guimarães/Vizela/Terras de Basto": "ACES Alto Ave", "ACES Famalicão": "ACES Ave / Famalicão",
 "ACES Gerês/Cabreira": "ACES Gerês / Cabreira", "ACES Barcelos/Esposende": "ACES Barcelos / Esposende",
 "ACES Santo Tirso/Trofa": "ACES Santo Tirso / Trofa", "ACES Espinho/Gaia": "ACES Espinho / Gaia",
 "ACES Maia/Valongo": "ACES Maia / Valongo", "ACES Póvoa de Varzim/Vila do Conde": "ACES Póvoa do Varzim / Vila do Conde",
 "ACES Feira/Arouca": "ACES Feira e Arouca", "ULS de Matosinhos": "ACES Matosinhos", "ULS do Alto Minho": "ACES Alto Minho",
 "ULS do Nordeste": "ACES Nordeste", "ACES Cova Da Beira": "ACES Cova da Beira",
 "ACES Beira Interior Sul (ULS de Castelo Branco)": "ACES Beira Interior Sul",
 "ACES Pinhal Interior Sul (ULS de Castelo Branco)": "ACES Pinhal Interior Sul", "ULS da Guarda": "ACES Guarda",
 "ACES Lisboa Ocidental/Oeiras": "ACES Lisboa Ocidental e Oeiras", "ACES Almada/Seixal": "ACES Almada / Seixal",
 "ACES Loures/Odivelas": "ACES Loures / Odivelas", "ULS do Norte Alentejano": "ACES São Mamede",
 "ULS do Baixo Alentejo": "ACES Baixo Alentejo", "ULS do Litoral Alentejano": "ACES Alentejo Litoral",
 "ACES Central": "ACES Algarve Central", "ACES Barlavento": "ACES Algarve Barlavento",
 "ACES Sotavento": "ACES Algarve Sotavento"}
L["aces_2021"] = L.aces_2022.replace(ACES_FIX)
lk = L.set_index("dicofre_2013")[["nuts3_2013", "aces_2021", "uls_2024"]]
ss["dicofre"] = ss.DTMNFR21; ss["dtmn"] = ss.DTMN21; ss["dt"] = ss.DTMN21.str[:2]; ss["seccao"] = ss.DTMNFRSEC21
ss = ss.join(lk, on="dicofre")

caop = gpd.read_file(CAOP_SHP).to_crs(3035)
names_fr = caop.drop_duplicates("Dicofre").set_index("Dicofre")[["Freguesia", "Concelho", "Distrito"]]
 
# 8. Indicators ----
def rate(n, d, k=100, mind=20):
    return np.where(d >= mind, n / d.replace(0, np.nan) * k, np.nan)
def indicators(df, min_area=0.0):
    o = pd.DataFrame(index=df.index)
    a = df.area_ha / 100
    o["area_km2"] = a
    ok = (a > 0) & (a >= min_area)
    o["dens_pop_km2"] = np.where(ok, df["T"] / a.replace(0, np.nan), np.nan)
    o["dens_alojamentos_km2"] = np.where(ok, df.alojamentos / a.replace(0, np.nan), np.nan)
    o["dens_residentes_km2"] = np.where(ok, df.residentes / a.replace(0, np.nan), np.nan)
    T = df["T"]
    o["pct_0_14"] = rate(df.Y_LT15, T); o["pct_65_mais"] = rate(df.Y_GE65, T)
    o["indice_envelhecimento"] = rate(df.Y_GE65, df.Y_LT15)
    o["indice_dependencia"] = rate(df.Y_LT15 + df.Y_GE65, df.Y_1564)
    o["racio_emprego_15_64"] = rate(df.EMP, df.Y_1564)
    o["pct_nasc_estrangeiro"] = rate(df.EU_OTH + df.OTH, T)
    o["pct_mudou_residencia_1ano"] = rate(df.CHG_IN + df.CHG_OUT, T)
    o["racio_sexos_h100m"] = rate(df.M, df.F)
    o["dim_media_agregado"] = rate(df.residentes, df.agregados, k=1)
    o["aloj_por_edificio"] = rate(df.alojamentos, df.edificios, k=1, mind=5)
    R = df.residentes; R15 = df.residentes - df.res_0_14; ativ = df.ativos
    o["ine_pct_0_14"] = rate(df.res_0_14, R); o["ine_pct_65_mais"] = rate(df.res_65_mais, R)
    o["ine_pct_75_mais"] = rate(df.res_75_mais, R)
    o["ine_indice_envelhecimento"] = rate(df.res_65_mais, df.res_0_14)
    o["pct_ensino_superior_15mais"] = rate(df.esc_superior, R15)
    o["pct_secundario_ou_mais_15mais"] = rate(df.esc_superior + df.esc_secundario, R15)
    o["taxa_desemprego"] = rate(df.desemp_a + df.desemp_b, ativ)
    o["taxa_atividade_15_64"] = rate(ativ, df.res_15_24 + df.res_25_64)
    o["racio_emprego_ine_15_64"] = rate(df.empregados_ine, df.res_15_24 + df.res_25_64)
    o["pct_reformados"] = rate(df.reformados, R)
    o["pct_nac_estrangeira"] = rate(df.nac_estrangeira, R)
    o["pct_emp_primario"] = rate(df.emp_primario, df.empregados_ine)
    o["pct_emp_terciario"] = rate(df.emp_terciario, df.empregados_ine)
    o["pct_agregados_1_2p"] = rate(df.agregados_1_2p, df.agregados)
    o["pct_aloj_vagos_secund"] = rate(df.aloj_vagos_secund, df.alojamentos)
    o["pct_aloj_arrendados"] = rate(df.aloj_arrendado, df.aloj_res_habitual)
    o["pct_edif_antes_1945"] = rate(df.edif_antes_1945, df.edificios, mind=5)
    o["pct_edif_2011_2021"] = rate(df.edif_2011_2021, df.edificios, mind=5)
    o["pct_edif_nec_reparacao"] = rate(df.edif_nec_reparacao, df.edificios, mind=5)
    o["pct_edif_3mais_pisos"] = rate(df.edif_3mais_pisos, df.edificios, mind=5)
    for c in COS_COLS:
        o["pct_" + c[4:]] = np.where(df.area_ha > 0, df[c] / df.area_ha * 100, np.nan)
    o["pct_artificializado"] = o[["pct_residencial", "pct_industria_comercio", "pct_equipamentos",
                                  "pct_infraestruturas", "pct_verde_urbano"]].sum(axis=1)
    o["verde_urbano_m2_hab"] = rate(df.cos_verde_urbano * 10000, T, k=1)
    return o

COUNT_COLS = E_VARS + B_VARS + ["area_ha"] + COS_COLS
def finish(df, idcols, min_area=0.0):
    out = df[idcols + COUNT_COLS].copy()
    out = out.join(indicators(df, min_area))
    out = out.rename(columns={**E_REN, **B_REN})
    return out

layers = {}

# subsection
ssl = finish(ss.reset_index(), ["BGRI2021", "seccao", "dicofre", "dtmn", "dt", "nuts3_2013", "aces_2021", "uls_2024"])
layers["subseccao"] = gpd.GeoDataFrame(ssl, geometry=ss.geometry.values, crs=3035)

def admin_level(key, name, geom_src=None, extra=None):
    agg = ss.groupby(key)[COUNT_COLS].sum()
    out = finish(agg.reset_index(), [key])
    if extra is not None: out = out.merge(extra, left_on=key, right_index=True, how="left")
    if geom_src is None:
        geo = ss[[key, "geometry"]].dissolve(by=key)
    else:
        geo = geom_src
    gdf = gpd.GeoDataFrame(out.merge(geo, left_on=key, right_index=True), geometry="geometry", crs=3035)
    layers[name] = gdf; log(name, len(gdf))

caop["dtmn"] = caop.Dicofre.str[:4]; caop["dt"] = caop.Dicofre.str[:2]
fr_geo = caop[["Dicofre", "geometry"]].dissolve(by="Dicofre")
mn_geo = caop[["dtmn", "geometry"]].dissolve(by="dtmn")
dt_geo = caop[["dt", "geometry"]].dissolve(by="dt")
admin_level("seccao", "seccao")
admin_level("dicofre", "freguesia", fr_geo, names_fr)
admin_level("dtmn", "municipio", mn_geo, names_fr.assign(dtmn=names_fr.index.str[:4]).drop_duplicates("dtmn").set_index("dtmn")[["Concelho", "Distrito"]])
admin_level("dt", "distrito", dt_geo, names_fr.assign(dt=names_fr.index.str[:2]).drop_duplicates("dt").set_index("dt")[["Distrito"]])
cf = caop.join(lk, on="Dicofre")
admin_level("nuts3_2013", "nuts3", cf[["nuts3_2013", "geometry"]].dissolve(by="nuts3_2013"))
admin_level("aces_2021", "aces", cf[["aces_2021", "geometry"]].dissolve(by="aces_2021"))
admin_level("uls_2024", "uls", cf[["uls_2024", "geometry"]].dissolve(by="uls_2024"))

# grid levels
cells = cells.reset_index()
cells["E"] = cells.cell // 100000; cells["N"] = cells.cell % 100000
for km in [1, 2, 5, 10]:
    c = cells.copy(); c["E"] = c.E // km * km; c["N"] = c.N // km * km
    agg = c.groupby(["E", "N"])[COUNT_COLS].sum().reset_index()
    agg["grd_id"] = [f"CRS3035RES{km*1000}mN{n*1000}E{e*1000}" for e, n in zip(agg.E, agg.N)]
    out = finish(agg, ["grd_id"], min_area=0.1 * km * km)
    geom = [box(e * 1000, n * 1000, (e + km) * 1000, (n + km) * 1000) for e, n in zip(agg.E, agg.N)]
    layers[f"grelha_{km}km"] = gpd.GeoDataFrame(out, geometry=geom, crs=3035); log(f"grelha_{km}km", len(agg))

# 9. 1km cell to admin units (considering majority area), for scale comparison ----
c2s = xw.sort_values("px_all", ascending=False).drop_duplicates("cell")[["cell", "ssi"]]
c2s = c2s.merge(ss[["dicofre", "dtmn", "dt", "seccao", "nuts3_2013", "aces_2021", "uls_2024"]], left_on="ssi", right_index=True)
base = layers["grelha_1km"].drop(columns="geometry").copy()
base["cell"] = cells.cell.values  # same order as grouping at km=1
base["E"] = base.cell // 100000; base["N"] = base.cell % 100000
base = base.merge(c2s, on="cell", how="left")
for km in [2, 5, 10]: base[f"g{km}"] = (base.E // km).astype(str) + "_" + (base.N // km).astype(str)

IND = ["dens_pop_km2", "pct_65_mais", "indice_envelhecimento", "racio_emprego_15_64", "pct_nasc_estrangeiro",
       "pct_mudou_residencia_1ano", "dim_media_agregado", "pct_ensino_superior_15mais", "taxa_desemprego",
       "pct_reformados", "pct_nac_estrangeira", "pct_aloj_vagos_secund", "pct_aloj_arrendados", "pct_edif_nec_reparacao",
       "pct_artificializado", "pct_agricultura", "pct_floresta", "pct_eucalipto", "pct_matos", "pct_verde_urbano"]
COS_IND = {"pct_artificializado", "pct_agricultura", "pct_floresta", "pct_eucalipto", "pct_matos", "pct_verde_urbano"}
LEVELS = [("grelha_2km", "g2"), ("grelha_5km", "g5"), ("grelha_10km", "g10"), ("seccao", "seccao"),
          ("freguesia", "dicofre"), ("municipio", "dtmn"), ("nuts3", "nuts3_2013"), ("aces", "aces_2021"),
          ("uls", "uls_2024"), ("distrito", "dt")]
rows = []
for ind in IND:
    b = base.dropna(subset=[ind])
    w = b.area_km2 if (ind == "dens_pop_km2" or ind in COS_IND) else b.pop_total.clip(lower=0)
    w = w.astype(float); x = b[ind].astype(float)
    mu = np.average(x, weights=w) if w.sum() > 0 else np.nan
    sst = np.sum(w * (x - mu) ** 2)
    lay = layers["grelha_1km"][ind].dropna()
    rows.append(dict(indicador=ind, nivel="grelha_1km", n_unidades=len(lay), min=lay.min(), p10=lay.quantile(.1),
                     mediana=lay.median(), p90=lay.quantile(.9), max=lay.max(), cv=lay.std() / lay.mean(),
                     pct_variancia_1km_explicada=100.0))
    for lname, key in LEVELS:
        gm = b.assign(_w=w, _xw=w * x).groupby(key)[["_w", "_xw"]].sum()
        gm["m"] = gm._xw / gm._w.replace(0, np.nan)
        mm = b[key].map(gm.m)
        ssb = np.nansum(w * (mm - mu) ** 2)
        lay = layers[lname][ind].dropna()
        rows.append(dict(indicador=ind, nivel=lname, n_unidades=len(lay), min=lay.min(), p10=lay.quantile(.1),
                         mediana=lay.median(), p90=lay.quantile(.9), max=lay.max(), cv=lay.std() / lay.mean(),
                         pct_variancia_1km_explicada=100 * ssb / sst if sst > 0 else np.nan))
    lay = layers["subseccao"][ind].dropna()
    rows.append(dict(indicador=ind, nivel="subseccao", n_unidades=len(lay), min=lay.min(), p10=lay.quantile(.1),
                     mediana=lay.median(), p90=lay.quantile(.9), max=lay.max(), cv=lay.std() / lay.mean(),
                     pct_variancia_1km_explicada=np.nan))
resumo = pd.DataFrame(rows)
resumo.to_csv(TABLES / "resumo_escalas.csv", index=False)
log("resumo done")

# 10. Validation: dasymetric INE counts on grid vs INE native 1 km grid ----
ig = pd.read_parquet(W_INE_GRID)
ne2 = ig.GRD_ID2021.str.extract(r"N(\d+)E(\d+)").astype(np.int64)
ig["cell"] = (ne2[1] // 1000) * 100000 + ne2[0] // 1000
vv = cells.set_index("cell")[["residentes", "res_65_mais", "res_0_14", "alojamentos", "edificios", "T"]].join(
    ig.groupby("cell")[["INDIVIDUOS", "IND_65M", "IND_0_14", "ALOJAMENTO", "EDIFICIOS"]].sum(), how="outer").fillna(0)
val = []
for a_, b_ in [("residentes", "INDIVIDUOS"), ("res_65_mais", "IND_65M"), ("res_0_14", "IND_0_14"),
               ("alojamentos", "ALOJAMENTO"), ("edificios", "EDIFICIOS"), ("T", "INDIVIDUOS")]:
    x, y = vv[a_], vv[b_]
    val.append(dict(estimado=a_, nativo_ine=b_, r2=np.corrcoef(x, y)[0, 1] ** 2, erro_abs_medio=np.mean(np.abs(x - y)),
                    pct_total_mal_alocado=100 * np.abs(x - y).sum() / 2 / y.sum(),
                    celulas_ine=int((y > 0).sum()), total_estimado=x.sum(), total_ine=y.sum()))
pd.DataFrame(val).to_csv(TABLES / "validacao_grelha_ine.csv", index=False)
log("validation", pd.DataFrame(val)[["estimado", "r2", "pct_total_mal_alocado"]].round(3).to_dict("records"))

# 11. Health data ----
s = gpd.read_file(SNS_CSP)
s = s[s.periodo.astype(str) == "2021-12"].drop(columns="geometry")
s = s.rename(columns={"aces": "aces_2021"}).set_index("aces_2021")
keep = [c for c in s.columns if c not in ("periodo", "ars")]
s = s[keep].add_prefix("csp_dez2021_")
a = layers["aces"].merge(s, left_on="aces_2021", right_index=True, how="left")
a["csp_inscritos_por_100_hab"] = a.csp_dez2021_utentes_inscritos_csp / a.pop_total * 100
layers["aces"] = a
log("aces matched", a.csp_dez2021_utentes_inscritos_csp.notna().sum(), "of", len(a))

u = gpd.read_file(SNS_URGENCIAS)
u = u[u.tempo.astype(str).str.startswith("2021")]
ua = u.groupby("instituicao").agg(urgencias_2021=("total_urgencias", "sum"), urg_geral_2021=("urgencias_geral", "sum"),
                                  urg_pediatricas_2021=("urgencias_pediatricas", "sum"), geometry=("geometry", "first"))
lc = gpd.read_file(SNS_CAMAS)
lc = lc[lc.tempo.astype(str).str.startswith("2021")]
lca = lc.groupby(["instituicao", "tempo"]).lotacao.sum().groupby("instituicao").mean().rename("camas_media_2021")
lgeo = lc.groupby("instituicao").geometry.first()
h = pd.concat([ua.drop(columns="geometry"), lca], axis=1)
geo = ua.geometry.combine_first(lgeo)
hosp = gpd.GeoDataFrame(h, geometry=geo.reindex(h.index).values, crs=4326).to_crs(3035).reset_index(names="instituicao")
layers["instituicoes_hospitalares_2021"] = hosp
log("hosp", len(hosp))

# distance (km) from each subsection / 1km cell centroid to nearest hospital institution point
hp = hosp.dropna(subset=["geometry"])
for lname in ["subseccao", "grelha_1km"]:
    lay = layers[lname]
    j = gpd.sjoin_nearest(gpd.GeoDataFrame(geometry=lay.geometry.representative_point(), crs=3035), hp[["geometry"]],
                          distance_col="d")
    lay["dist_inst_hospitalar_km"] = (j.groupby(level=0).d.first() / 1000).reindex(lay.index).values

# 12. Write outputs ----
for f in (OUT, OUT_SS):
    if os.path.exists(f): os.remove(f)
layers["subseccao"]["geometry"] = layers["subseccao"].geometry.simplify(1.0)
layers["seccao"]["geometry"] = layers["seccao"].geometry.simplify(2.0)
order = ["grelha_1km", "grelha_2km", "grelha_5km", "grelha_10km", "subseccao", "seccao", "freguesia",
         "municipio", "aces", "uls", "nuts3", "distrito", "instituicoes_hospitalares_2021"]
for n in order:
    lay = layers[n]
    for c in lay.columns:
        if lay[c].dtype.kind == "f" and c not in ("geometry",): lay[c] = lay[c].round(3)
    lay.to_file(OUT_SS if n == "subseccao" else OUT, layer=n, driver="GPKG", engine="pyogrio")
    log("wrote", n)
gpd.GeoDataFrame(resumo, geometry=[None] * len(resumo)).drop(columns="geometry").pipe(
    lambda d: __import__("pyogrio").write_dataframe(d, OUT, layer="resumo_escalas", driver="GPKG"))
log("DONE")
