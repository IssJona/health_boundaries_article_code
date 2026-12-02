"""
Step 5 - Robustness checks for the boundary-strength analysis (B) and the fragility analysis (A)

Writes:
    - resultados/tables/R_robustez_forca_fronteiras.csv
    - R_resumo_aces_uls.csv 
    - R_robustez_fragilidade_uls.csv
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
exec(open(Path(__file__).resolve().parent / "common_setup.py", encoding="utf-8").read())
from scipy.stats import spearmanr
STR = ["<25", "25-100", "100-500", "500-1500", ">=1500"]
REGL = ["freguesia", "municipio", "aces", "uls", "nuts3", "distrito"]

def make_pairs(cl, km, transform="rank"):
    if transform == "rank": V = cl[ALL].rank(pct=True).values
    else: V = ((cl[ALL] - cl[ALL].mean()) / cl[ALL].std()).values
    dens = (cl.pop_total / (cl.area_ha / 100).replace(0, np.nan)).values
    idx = pd.Series(np.arange(len(cl)), index=cl.cell.values); pp = []
    for dE, dN in [(km, 0), (0, km)]:
        j = ((cl.E + dE) * 100000 + cl.N + dN).map(idx); m = j.notna().values
        pp.append(pd.DataFrame({"a": np.arange(len(cl))[m], "b": j[m].astype(int).values}))
    P = pd.concat(pp, ignore_index=True)
    dif = np.abs(V[P.a] - V[P.b]); col = {c: i for i, c in enumerate(ALL)}
    for f, cols in FAM.items():
        sub = dif[:, [col[c] for c in cols]]
        with np.errstate(all="ignore"): v = np.nanmean(sub, axis=1)
        v[np.isnan(sub).sum(axis=1) > len(cols) // 2] = np.nan; P["d_" + f] = v
    P["estrato"] = pd.cut(np.nanmean(np.c_[dens[P.a], dens[P.b]], axis=1), [-1, 25, 100, 500, 1500, 1e12], labels=STR).astype(str)
    for L, c in LEV.items():
        va, vb = cl[c].values[P.a], cl[c].values[P.b]
        P["x_" + L] = (va != vb) & pd.notna(va) & pd.notna(vb)
    P["mesma_seccao"] = ~P.x_seccao
    return P

def strength(P, L, f, blocks_km=50, stratify=True, restrict=True, excl_urban=False, cl=None, nb=500):
    d = P[P["d_" + f].notna()]
    if restrict: d = d[d["x_" + L] | ~d.mesma_seccao]
    if excl_urban: d = d[d.estrato.isin(["<25", "25-100", "100-500"])]
    st = d.estrato.values if stratify else np.zeros(len(d), dtype=object)
    sl = sorted(set(st)); si = pd.Series(range(len(sl)), index=sl)[st].values
    blk = pd.factorize((cl.E.values[d.a] // blocks_km) * 10000 + cl.N.values[d.a] // blocks_km)[0]; nbk = blk.max() + 1
    key = (blk * len(sl) + si) * 2 + d["x_" + L].values.astype(int)
    S = np.bincount(key, weights=d["d_" + f].values, minlength=nbk * len(sl) * 2).reshape(nbk, len(sl), 2)
    N = np.bincount(key, minlength=nbk * len(sl) * 2).reshape(nbk, len(sl), 2)
    def ratio(S, N):
        s, n = S.sum(0), N.sum(0)
        with np.errstate(all="ignore"): m = s / n; r = m[:, 1] / m[:, 0]
        w = n[:, 1]; ok = np.isfinite(r) & (w > 0)
        return np.average(r[ok], weights=w[ok]) if ok.any() else np.nan
    est = ratio(S, N); bs = []
    for _ in range(nb):
        c = np.bincount(rng.integers(0, nbk, nbk), minlength=nbk)[:, None, None]; bs.append(ratio(S * c, N * c))
    return est, *np.nanpercentile(bs, [2.5, 97.5]), int(N[:, :, 1].sum())

# 2km cells
c2 = cells.copy(); c2["E"] = c2.E // 2 * 2; c2["N"] = c2.N // 2 * 2
agg = c2.groupby(["E", "N"])[CNT].sum().reset_index()
for L, c in LEV.items():
    m = c2.groupby(["E", "N", c]).area_ha.sum().reset_index().sort_values("area_ha", ascending=False).drop_duplicates(["E", "N"])
    agg = agg.merge(m[["E", "N", c]], on=["E", "N"], how="left")
agg["cell"] = agg.E * 100000 + agg.N
agg = agg.join(ind(agg, 2))

P1 = make_pairs(cells, 1); P1z = make_pairs(cells, 1, "z"); P2 = make_pairs(agg, 2)
VAR = [("main (1 km, stratified, 50 km blocks)", P1, cells, {}),
       ("no density stratification", P1, cells, {"stratify": False}),
       ("excluding urban pairs (≥500 inh/km²)", P1, cells, {"excl_urban": True}),
       ("interior includes same-section pairs", P1, cells, {"restrict": False}),
       ("25 km bootstrap blocks", P1, cells, {"blocks_km": 25}),
       ("100 km bootstrap blocks", P1, cells, {"blocks_km": 100}),
       ("z-score differences instead of percentiles", P1z, cells, {}),
       ("2 km cells", P2, agg, {})]
rows = []
for name, P, cl, kw in VAR:
    for L in REGL:
        for f in FAM:
            est, lo, hi, n = strength(P, L, f, cl=cl, **kw)
            rows.append(dict(variante=name, nivel=L, familia=f, razao=est, ic95_inf=lo, ic95_sup=hi, pares_fronteira=n))
    log("variant", name)
rb = pd.DataFrame(rows); rb.round(4).to_csv(TB / "R_robustez_forca_fronteiras.csv", index=False)

# Quesion Answered: Does any variant change the qualitative conclusion for ACES/ULS? (CI includes 1 or |ratio-1|<0.05)
s = rb[rb.nivel.isin(["aces", "uls"])].assign(inclui_1=lambda d: (d.ic95_inf <= 1) & (d.ic95_sup >= 1))
s.groupby(["variante"]).agg(max_desvio=("razao", lambda x: (x - 1).abs().max()), n_ic_inclui_1=("inclui_1", "sum"), n=("inclui_1", "size")).round(3).to_csv(TB / "R_resumo_aces_uls.csv")

# A robustness: ULS ranking of fragility across grid sizes, and population-weighted vs unweighted
fr = pyogrio.read_dataframe(GPKG_FRONT, layer="celulas_1km_fragilidade", read_geometry=False)
out = []
for f in list(FAM) + ["global"]:
    cols = [f"fragilidade_{f}_{k}km" for k in [2, 5, 10]] if f != "global" else None
    if f == "global":
        for k in [2, 10]: fr[f"fragilidade_global_{k}km"] = fr[[f"fragilidade_{x}_{k}km" for x in FAM]].mean(axis=1)
        cols = [f"fragilidade_global_{k}km" for k in [2, 5, 10]]
    t = fr.groupby("uls_2024").apply(lambda d: pd.Series({c: np.average(d[c].fillna(d[c].median()), weights=d.pop_total.clip(lower=0) + 1e-9) for c in cols}), include_groups=False)
    tu = fr.groupby("uls_2024")[cols[1]].median()
    out.append(dict(familia=f, rho_2km_5km=spearmanr(t[cols[0]], t[cols[1]])[0], rho_5km_10km=spearmanr(t[cols[1]], t[cols[2]])[0],
                    rho_ponderado_vs_mediana_5km=spearmanr(t[cols[1]], tu)[0]))
pd.DataFrame(out).round(3).to_csv(TB / "R_robustez_fragilidade_uls.csv", index=False)
log("DONE")
