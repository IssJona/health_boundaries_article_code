"""
Step 4 - (B) boundary strength between adjacent 1 km cells and (A) fragility to zoning (shifted grids)

Writes:
    - resultados/geopckg/fronteiras_fragilidade_2021.gpkg (cell fragility + boundary segments per level)
    - the tables B_*.csv, A_*.csv 
    - correlacoes_spearman.csv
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

#  B. Adjacent pairs ----
idx = pd.Series(cells.index.values, index=cells.cell.values)
pp = []
for dE, dN, o in [(1, 0, "v"), (0, 1, "h")]:
    j = ((cells.E + dE) * 100000 + cells.N + dN).map(idx); m = j.notna()
    pp.append(pd.DataFrame({"a": cells.index[m], "b": j[m].astype(int).values, "o": o}))
P = pd.concat(pp, ignore_index=True)
dif = np.abs(R.values[P.a] - R.values[P.b])
col = {c: i for i, c in enumerate(ALL)}
for f, cols in FAM.items():
    sub = dif[:, [col[c] for c in cols]]
    v = np.nanmean(np.where(np.isnan(sub), np.nan, sub), axis=1)
    v[np.isnan(sub).sum(axis=1) > len(cols) // 2] = np.nan
    P["d_" + f] = v
for c in ALL: P["d_" + c] = dif[:, col[c]]
pdens = np.nanmean(np.c_[dens.values[P.a], dens.values[P.b]], axis=1)
STR = ["<25", "25-100", "100-500", "500-1500", ">=1500"]
P["estrato"] = pd.cut(pdens, [-1, 25, 100, 500, 1500, 1e12], labels=STR).astype(str)
for L, c in LEV.items():
    va, vb = cells[c].values[P.a], cells[c].values[P.b]
    P["x_" + L] = (va != vb) & pd.notna(va) & pd.notna(vb)
P["mesma_seccao"] = ~P.x_seccao
P["bloco"] = pd.factorize((cells.E.values[P.a] // 50) * 1000 + cells.N.values[P.a] // 50)[0]
nblk = P.bloco.max() + 1
log("pairs", len(P), "blocks", nblk)

def block_sums(df, L, f, restrict):
    """per block x stratum: sum/count of diffs for across and within pairs"""
    d = df[df["d_" + f].notna()]
    if restrict: d = d[d["x_" + L] | ~d.mesma_seccao]   # within = different sections inside same unit
    s_i = d.estrato.map({s: i for i, s in enumerate(STR)}).values
    x = d["x_" + L].values.astype(int); v = d["d_" + f].values; b = d.bloco.values
    key = (b * len(STR) + s_i) * 2 + x
    S = np.bincount(key, weights=v, minlength=nblk * len(STR) * 2).reshape(nblk, len(STR), 2)
    N = np.bincount(key, minlength=nblk * len(STR) * 2).reshape(nblk, len(STR), 2)
    return S, N
def ratio(S, N):
    s, n = S.sum(0), N.sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = s / n; rat = m[:, 1] / m[:, 0]
    w = n[:, 1]; ok = np.isfinite(rat) & (w > 0)
    return np.average(rat[ok], weights=w[ok]) if ok.any() else np.nan
def boot(S, N):
    out = np.empty(NB)
    for i in range(NB):
        cnt = np.bincount(rng.integers(0, nblk, nblk), minlength=nblk)[:, None, None]
        out[i] = ratio(S * cnt, N * cnt)
    return np.nanpercentile(out, [2.5, 97.5])

rows = []
for L in LEV:
    for restrict in ([False] if L == "seccao" else [True, False]):
        for f in list(FAM) + ALL:
            S_, N_ = block_sums(P, L, f, restrict)
            lo, hi = boot(S_, N_)
            rows.append(dict(nivel=L, indicador=f, interior_exclui_mesma_seccao=restrict, razao=ratio(S_, N_),
                             ic95_inf=lo, ic95_sup=hi, pares_fronteira=int(N_[:, :, 1].sum()), pares_interior=int(N_[:, :, 0].sum())))
    log("B", L)
forca = pd.DataFrame(rows)
forca.round(4).to_csv(TB / "B_forca_fronteiras.csv", index=False)

# regression with all boundary types jointly (+ density strata), block bootstrap
REG = ["seccao", "freguesia", "municipio", "aces", "uls", "nuts3", "distrito"]
def design(d):
    X = np.column_stack([np.ones(len(d))] + [d["x_" + L].values.astype(float) for L in REG] +
                        [(d.estrato.values == s).astype(float) for s in STR[1:]])
    return X
regrows = []
for f in FAM:
    d = P[P["d_" + f].notna()]
    X = design(d); y = d["d_" + f].values; b = d.bloco.values
    k = X.shape[1]
    XtX = np.zeros((nblk, k, k)); Xty = np.zeros((nblk, k))
    for bi in np.unique(b):
        m = b == bi; XtX[bi] = X[m].T @ X[m]; Xty[bi] = X[m].T @ y[m]
    beta = np.linalg.solve(XtX.sum(0), Xty.sum(0))
    bs = []
    for _ in range(NB):
        cnt = np.bincount(rng.integers(0, nblk, nblk), minlength=nblk)
        bs.append(np.linalg.lstsq(np.tensordot(cnt, XtX, 1), np.tensordot(cnt, Xty, 1), rcond=None)[0])
    bs = np.array(bs)
    for i, L in enumerate(REG):
        regrows.append(dict(familia=f, fronteira=L, efeito_marginal=beta[1 + i], ic95_inf=np.percentile(bs[:, 1 + i], 2.5),
                            ic95_sup=np.percentile(bs[:, 1 + i], 97.5), intercepto_estrato_lt25=beta[0],
                            dif_media_pares_mesma_seccao=y[~d.x_seccao.values].mean()))
reg = pd.DataFrame(regrows); reg.round(5).to_csv(TB / "B_regressao_efeito_marginal.csv", index=False)
log("regression")

# boundary segments: strength of each shared border between two units
cE, cN = cells.E.values, cells.N.values
def edge(a, o):
    e, n = cE[a], cN[a]
    return (LineString([((e + 1) * 1000, n * 1000), ((e + 1) * 1000, (n + 1) * 1000)]) if o == "v"
            else LineString([(e * 1000, (n + 1) * 1000), ((e + 1) * 1000, (n + 1) * 1000)]))
nm = {"freguesia": pyogrio.read_dataframe(GP, layer="freguesia", read_geometry=False).set_index("dicofre")["Freguesia"],
      "municipio": pyogrio.read_dataframe(GP, layer="municipio", read_geometry=False).set_index("dtmn")["Concelho"]}
seg = {}
for L in ["freguesia", "municipio", "aces", "uls", "nuts3", "distrito"]:
    c = LEV[L]; units = cells[c].values
    W = P[(~P["x_" + L]) & (~P.mesma_seccao)].copy(); W["u"] = units[W.a]
    within = W.groupby("u")[[f"d_{f}" for f in FAM]].mean()
    X = P[P["x_" + L]].copy(); ua, ub = units[X.a], units[X.b]
    X["u1"] = np.where(ua < ub, ua, ub); X["u2"] = np.where(ua < ub, ub, ua)
    X["geom"] = [edge(a, o) for a, o in zip(X.a, X.o)]
    agg = X.groupby(["u1", "u2"]).agg(km=("a", "size"), **{f"dif_{f}": (f"d_{f}", "mean") for f in FAM},
                                      n_demo=("d_demografia", "count"))
    agg["geometry"] = X.groupby(["u1", "u2"]).geom.apply(lambda s: line_merge(MultiLineString(list(s))))
    agg = agg.reset_index()
    for f in FAM:
        wm = (agg.u1.map(within[f"d_{f}"]) + agg.u2.map(within[f"d_{f}"])) / 2
        agg[f"forca_{f}"] = agg[f"dif_{f}"] / wm
        if f != "uso_solo": agg.loc[agg.n_demo < 3, f"forca_{f}"] = np.nan
    agg["forca_global"] = agg[[f"forca_{f}" for f in FAM]].mean(axis=1)
    if L in nm: agg["nome1"] = agg.u1.map(nm[L]); agg["nome2"] = agg.u2.map(nm[L])
    seg[f"fronteiras_{L}"] = gpd.GeoDataFrame(agg, geometry="geometry", crs=3035)
    log("segments", L, len(agg))

# local discontinuity per cell
loc = pd.concat([P[["a"] + [f"d_{f}" for f in FAM]].rename(columns={"a": "i"}),
                 P[["b"] + [f"d_{f}" for f in FAM]].rename(columns={"b": "i"})]).groupby("i").mean()
loc.columns = [f"descont_local_{f}" for f in FAM]

#  A. Shifted grids ----
frag = pd.DataFrame(index=cells.index)
for k in [2, 5, 10]:
    vals = {c: [] for c in ALL}
    for dx in range(k):
        for dy in range(k):
            key = ((cells.E - dx) // k) * 100000 + (cells.N - dy) // k
            Ik = ind(cells.groupby(key)[CNT].sum(), k)
            m = Ik.loc[key.values].reset_index(drop=True)
            for c in ALL: vals[c].append(m[c].values)
    for c in ALL:
        arr = np.vstack(vals[c]).T
        with np.errstate(all="ignore"):
            sd = np.nanstd(arr, axis=1); ref = np.nanstd(arr[:, 0])
        frag[f"fz_{c}_{k}"] = sd / ref
        if k == 5: frag[f"amplitude_{c}_5km"] = np.nanmax(arr, axis=1) - np.nanmin(arr, axis=1)
    for f, cols in FAM.items():
        frag[f"fragilidade_{f}_{k}km"] = frag[[f"fz_{c}_{k}" for c in cols]].mean(axis=1)
    log("A", k)
fz_cols = [c for c in frag.columns if c.startswith("fz_")]
frag_out = frag.drop(columns=fz_cols)
frag_out["fragilidade_global_5km"] = frag_out[[f"fragilidade_{f}_5km" for f in FAM]].mean(axis=1)
fr = cells[["cell", "pop_total", "residentes", "seccao", "dicofre", "dtmn", "aces_2021", "uls_2024", "nuts3_2013"] + ALL].join(frag_out).join(loc)
fr["estrato_densidade"] = pd.cut(dens, [-1, 25, 100, 500, 1500, 1e12], labels=STR).astype(str)
fr_g = gpd.GeoDataFrame(fr, geometry=[box(e * 1000, n * 1000, (e + 1) * 1000, (n + 1) * 1000) for e, n in zip(cells.E, cells.N)], crs=3035)

# summaries A
rowsA = []
for k in [2, 5, 10]:
    for f in FAM:
        c = f"fragilidade_{f}_{k}km"; thr = np.nanpercentile(fr[c], 90)
        for s in STR:
            sub = fr[(fr.estrato_densidade == s) & fr[c].notna()]
            if len(sub) == 0: continue
            rowsA.append(dict(grelha=f"{k}km", familia=f, estrato=s, celulas=len(sub), mediana=sub[c].median(),
                              media_pond_pop=np.average(sub[c], weights=sub.pop_total.clip(lower=0) + 1e-9),
                              pct_pop_no_decil_mais_fragil=100 * sub.pop_total[sub[c] >= thr].sum() / max(sub.pop_total.sum(), 1)))
pd.DataFrame(rowsA).round(4).to_csv(TB / "A_fragilidade_por_estrato.csv", index=False)
wavg = lambda d, c: np.average(d[c].fillna(d[c].median()), weights=d.pop_total.clip(lower=0) + 1e-9)
for lvl, c in [("uls", "uls_2024"), ("aces", "aces_2021"), ("municipio", "dtmn")]:
    t = fr.groupby(c).apply(lambda d: pd.Series({"pop": d.pop_total.sum(), **{f"fragilidade_{f}_5km": wavg(d, f"fragilidade_{f}_5km") for f in FAM},
                                                  "fragilidade_global_5km": wavg(d, "fragilidade_global_5km")}), include_groups=False)
    t.round(4).to_csv(TB / f"A_fragilidade_por_{lvl}.csv")
fr[[f"fragilidade_{f}_5km" for f in FAM] + [f"descont_local_{f}" for f in FAM] + ["dens_log"]].corr(method="spearman").round(3).to_csv(TB / "correlacoes_spearman.csv")

# 1. Write outputs ----
if os.path.exists(OUT): os.remove(OUT)
fr_g.round(4).to_file(OUT, layer="celulas_1km_fragilidade", driver="GPKG", engine="pyogrio")
for n, lay in seg.items(): lay.round(4).to_file(OUT, layer=n, driver="GPKG", engine="pyogrio")
log("DONE")
