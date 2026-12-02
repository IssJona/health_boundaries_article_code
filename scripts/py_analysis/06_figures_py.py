"""
Step 6 - Quick figures in Python (resultados/figures_py). 

The publication figures are made in R which allows for easier changes in overall appearance and layout
"""
import numpy as np, pandas as pd, geopandas as gpd, pyogrio, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from paths import *
F = str(FIG_PY) + "/"
SURF, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
COL = {"demografia": "#2a78d6", "socioeconomia": "#eb6834", "habitacao": "#1baf7a", "uso_solo": "#eda100"}
MRK = {"demografia": "o", "socioeconomia": "s", "habitacao": "^", "uso_solo": "D"}
LAB = {"demografia": "Demographic", "socioeconomia": "Socioeconomic", "habitacao": "Housing", "uso_solo": "Land use"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": SURF, "figure.facecolor": SURF,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6, "axes.axisbelow": True})

# Fig 1. variance retained by level ----
r = pd.read_csv(TABLES / "resumo_escalas.csv")
fam = {"demografia": ["dens_pop_km2", "pct_65_mais", "indice_envelhecimento", "pct_nasc_estrangeiro", "pct_mudou_residencia_1ano", "dim_media_agregado"],
       "socioeconomia": ["pct_ensino_superior_15mais", "taxa_desemprego", "racio_emprego_15_64", "pct_reformados", "pct_nac_estrangeira"],
       "habitacao": ["pct_aloj_vagos_secund", "pct_aloj_arrendados", "pct_edif_nec_reparacao"],
       "uso_solo": ["pct_artificializado", "pct_agricultura", "pct_floresta", "pct_eucalipto", "pct_matos", "pct_verde_urbano"]}
inv = {i: f for f, l in fam.items() for i in l}
r["familia"] = r.indicador.map(inv)
m = r.dropna(subset=["familia"]).groupby(["familia", "nivel"]).pct_variancia_1km_explicada.mean().unstack()
grid = ["grelha_1km", "grelha_2km", "grelha_5km", "grelha_10km"]; gl = ["1 km", "2 km", "5 km", "10 km"]
adm = ["seccao", "freguesia", "municipio", "aces", "uls", "nuts3", "distrito"]
al = ["Section", "Parish", "Municipality", "ACES", "ULS", "NUTS III", "District"]
n_units = r.groupby("nivel").n_unidades.max()
fig, ax = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True, gridspec_kw={"width_ratios": [4, 7]})
for a, lv, lb, title in [(ax[0], grid, gl, "Regular grid"), (ax[1], adm, al, "Administrative and health units")]:
    for f in fam:
        y = m.loc[f, lv].values
        a.plot(range(len(lv)), y, color=COL[f], lw=2, marker=MRK[f], ms=6, mec=SURF, mew=1.2, label=LAB[f])
    a.set_xticks(range(len(lv))); a.set_xticklabels([f"{l}\n(n={int(n_units[v]):,})".replace(",", " ") for l, v in zip(lb, lv)], fontsize=7.5)
    a.set_title(title, loc="left", color=INK, fontsize=9.5)
    a.set_ylim(0, 105); a.grid(axis="x", visible=False)
ax[0].set_ylabel("% of variance between 1 km cells\nretained after aggregation")
ax[1].set_xlim(-0.3, len(adm) - 0.7)
ax[0].legend(frameon=False, fontsize=8, loc="lower left")
fig.suptitle("How much local heterogeneity survives aggregation (mean of the indicators in each category)", x=0.01, ha="left", color=INK, fontsize=10.5)
fig.tight_layout(); fig.savefig(F + "fig1_variancia_por_escala.png", dpi=300); plt.close(fig)

# Fig 2. boundary strength forest ----
b = pd.read_csv(TABLES / "B_forca_fronteiras.csv")
b = b[b.indicador.isin(fam) & (b.interior_exclui_mesma_seccao | (b.nivel == "seccao"))]
lv = ["freguesia", "municipio", "aces", "uls", "nuts3", "distrito"]; ll = ["Parish", "Municipality", "ACES", "ULS", "NUTS III", "District"]
fig, axs = plt.subplots(1, 4, figsize=(9, 3.2), sharey=True)
for a, f in zip(axs, fam):
    d = b[b.indicador == f].set_index("nivel").loc[lv]
    y = np.arange(len(lv))[::-1]
    a.axvline(1, color=MUTED, lw=1, ls="--")
    a.hlines(y, d.ic95_inf, d.ic95_sup, color=COL[f], lw=2)
    a.plot(d.razao, y, MRK[f], color=COL[f], ms=6, mec=SURF, mew=1.2)
    a.set_title(LAB[f], loc="left", color=INK, fontsize=9.5); a.set_xlim(0.85, 1.2); a.grid(axis="y", visible=False)
axs[0].set_yticks(np.arange(len(lv))[::-1]); axs[0].set_yticklabels(ll)
fig.supxlabel("Ratio: difference between neighbouring cells crossing the boundary ÷ interior difference (95% CI)", fontsize=8.5, color=INK2)
fig.suptitle("Administrative boundaries rarely coincide with territorial discontinuities (1 = no discontinuity)", x=0.01, ha="left", color=INK, fontsize=10.5)
fig.tight_layout(); fig.savefig(F + "fig2_forca_fronteiras.png", dpi=300); plt.close(fig)

# Fig 3. maps ----
G = GPKG_FRONT
c = pyogrio.read_dataframe(G, layer="celulas_1km_fragilidade", columns=["fragilidade_global_5km", "pop_total"])
uls = pyogrio.read_dataframe(G, layer="fronteiras_uls")
mun = pyogrio.read_dataframe(GPKG_BASE, layer="municipio", columns=["dtmn"])
seq = LinearSegmentedColormap.from_list("blue", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
fig, axs = plt.subplots(1, 2, figsize=(9, 7.2))
a = axs[0]; v = c.fragilidade_global_5km
c[c.pop_total > 0].plot(ax=a, column="fragilidade_global_5km", cmap=seq, vmin=np.nanpercentile(v, 5), vmax=np.nanpercentile(v, 95),
                        legend=True, legend_kwds={"shrink": 0.5, "label": "Fragility (SD across shifts / SD between cells)"}, linewidth=0)
mun.boundary.plot(ax=a, color=MUTED, lw=0.2)
a.set_title("A. Fragility to zoning of the 5 km grid\n(populated cells)", loc="left", color=INK, fontsize=9.5)
a = axs[1]
mun.boundary.plot(ax=a, color=GRID, lw=0.3)
div = LinearSegmentedColormap.from_list("div", ["#1c5cab", "#86b6ef", "#e1e0d9", "#f0a07c", "#b03d0e"])
uls.plot(ax=a, column="forca_global", cmap=div, vmin=0.6, vmax=1.4, lw=2.2, legend=True,
         legend_kwds={"shrink": 0.5, "label": "Boundary strength (1 = same as interior)"})
a.set_title("B. Boundaries between ULS\n(blue: cut homogeneous territory; orange: discontinuity)", loc="left", color=INK, fontsize=9.5)
for a in axs: a.set_axis_off()
fig.tight_layout(); fig.savefig(F + "fig3_mapas.png", dpi=250); plt.close(fig)
print("ok")
