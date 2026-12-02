
# 04 Maps: fragility to zoning (Fig. 3A), strength of ULS boundaries (Fig. 3B), two reusable functions to map any level or indicator

here::i_am("scripts/R_figures_en/04_mapas.R")
source(here::here("scripts", "R_figures_en", "00_config.R"), encoding = "UTF-8")
sf_use_s2(FALSE)

mun <- st_read(GPKG_BASE, layer = "municipio", quiet = TRUE)   # municipal boundaries as background

# 1. Map A: overall fragility (5 km shifted grids), populated 1 km cells ----
cel <- st_read(GPKG_FRONT, layer = "celulas_1km_fragilidade", quiet = TRUE) |> filter(pop_total > 0)
lim <- quantile(cel$fragilidade_global_5km, c(.05, .95), na.rm = TRUE)   # clip colour scale to p5-p95
mA <- ggplot() +
  geom_sf(data = cel, aes(fill = fragilidade_global_5km), colour = NA) +
  geom_sf(data = mun, fill = NA, colour = "#898781", linewidth = 0.1) +
  scale_fill_gradientn(colours = RAMPA_SEQ, limits = lim, oob = squish, na.value = "grey90",
                       name = "Fragility\n(SD across shifts /\nSD between cells)") +
  labs(subtitle = "(A) Fragility to zoning of the 5 km grid \n(mean of the four categories)") +
  tema + coord_sf(crs = 3763, datum = NA) + theme(axis.text = element_blank(), panel.grid = element_blank(), legend.position = "right")
mA
guardar(mA, "fig3a_map_fragility_5km", w = 6, h = 8)

# 2. Map B: boundary strength ----
# nivel: "freguesia", "municipio", "aces", "uls", "nuts3" or "distrito"
# categoria: "global", "demografia", "socioeconomia", "habitacao" or "uso_solo"
mapa_fronteiras <- function(nivel = "uls", categoria = "global") {
  fr <- st_read(GPKG_FRONT, layer = paste0("fronteiras_", nivel), quiet = TRUE)
  col <- paste0("forca_", categoria)
  nome <- if (categoria == "global") "all categories" else NOME_CAT[[categoria]]
  ggplot() +
    geom_sf(data = mun, fill = "#f6f6f3", colour = GRELHA, linewidth = 0.15) +
    geom_sf(data = fr, aes(colour = .data[[col]]), linewidth = 1.1) +
    scale_colour_gradientn(colours = RAMPA_DIV, limits = c(0.6, 1.4), oob = squish,
                           name = "Boundary strength\n(1 = same as interior)") +
    labs(subtitle = paste0("(B) Strength of each ULS boundary segment")) +
    tema + coord_sf(crs = 3763, datum = NA) + theme(axis.text = element_blank(), panel.grid = element_blank(), legend.position = "right")
}
mB <- mapa_fronteiras("uls", "global")
mB
guardar(mapa_fronteiras("uls", "global"), "fig3b_map_boundaries_uls", w = 6, h = 8)
guardar(mapa_fronteiras("aces", "socioeconomia"), "map_boundaries_aces_socioeconomic", w = 6, h = 8)


# 3. Map A and B side by side

# side by side we need the indication of which is a and b
titulo_on <- theme(plot.subtitle = element_text(colour = TINTA2, size = 11, hjust = 0.5))

m_ab <- patchwork::wrap_plots(mA + titulo_on, mB + titulo_on, nrow = 1)
m_ab
guardar(m_ab, "fig3_maps_fragility_boundaries_uls", w = 12, h = 8)

# 4. Generic function: one indicator side by side at several levels ("moving up and down" in scale) ----
# indicador: any indicator column of the base GeoPackage (e.g. "pct_65_mais", "taxa_desemprego")
# niveis: layer names of the base GeoPackage (grelha_1km, grelha_2km, grelha_5km, grelha_10km,
#         seccao, freguesia, municipio, aces, uls, nuts3, distrito) IN PORTUGUESE!
mapa_multiescala <- function(indicador = "pct_65_mais",
                             niveis = c("grelha_1km", "grelha_10km", "freguesia", "municipio", "uls"),
                             rampa = RAMPA_SEQ, titulo = indicador) {
  camadas <- lapply(niveis, function(n) {
    st_read(GPKG_BASE, layer = n, quiet = TRUE) |>
      select(valor = all_of(indicador)) |> mutate(nivel = n)
  })
  d <- do.call(rbind, camadas)
  d$nivel <- factor(d$nivel, niveis, labels = c(NIVEIS_GRELHA, NIVEIS_ADMIN)[niveis])
  lim <- quantile(d$valor, c(.02, .98), na.rm = TRUE)
  ggplot(d) + geom_sf(aes(fill = valor), colour = NA) +
    facet_wrap(~nivel, nrow = 1) +
    scale_fill_gradientn(colours = rampa, limits = lim, oob = squish, na.value = "grey92", name = titulo) +
    tema + coord_sf(datum = NA) + theme(axis.text = element_blank(), panel.grid = element_blank())
}
guardar(mapa_multiescala("pct_65_mais", titulo = "% aged 65+"), "map_multiscale_pct65", w = 12, h = 5)
guardar(mapa_multiescala("pct_ensino_superior_15mais", titulo = "% higher education (15+)"),
        "map_multiscale_higher_education", w = 12, h = 5)


ROTULOS_NIVEIS <- c(grelha_1km = "1 km", grelha_10km = "10 km",
                    freguesia = "Parish", municipio = "Municipality", uls = "ULS")

mapa_multiescala <- function(indicador = "pct_65_mais",
                             niveis = c("grelha_1km", "grelha_10km", "freguesia", "municipio", "uls"),
                             rampa = RAMPA_SEQ, titulo = indicador, cabecalho = NULL) {
  camadas <- lapply(niveis, function(n) {
    st_read(GPKG_BASE, layer = n, quiet = TRUE) |>
      select(valor = all_of(indicador)) |> mutate(nivel = n)
  })
  d <- do.call(rbind, camadas)
  d$nivel <- factor(d$nivel, niveis, labels = ROTULOS_NIVEIS[niveis])
  lim <- quantile(d$valor, c(.02, .98), na.rm = TRUE)
  ggplot(d) + geom_sf(aes(fill = valor), colour = NA) +
    facet_wrap(~nivel, nrow = 1) +
    scale_fill_gradientn(colours = rampa, limits = lim, oob = squish,
                         na.value = "grey92", name = titulo) +
    labs(title = cabecalho) +
    tema + coord_sf(crs = 3763, datum = NA) +
    theme(axis.text = element_blank(), panel.grid = element_blank(),
          legend.position = "right",
          strip.text = element_text(hjust = 0.5),
          plot.title = element_text(face = "bold", size = 13, hjust = 0),
          plot.title.position = "plot",
          plot.background = element_rect(fill = "white", colour = NA),
          panel.background = element_rect(fill = "white", colour = NA))
}

figura_dupla <- function(ind1, tit1, cab1, ind2, tit2, cab2) {
  (mapa_multiescala(ind1, titulo = tit1, cabecalho = paste0("A   ", cab1)) /
     mapa_multiescala(ind2, titulo = tit2, cabecalho = paste0("B   ", cab2))) &
    theme(plot.background = element_rect(fill = "white", colour = NA))
}

# Nova Figura 1
fig1 <- figura_dupla("pct_ensino_superior_15mais", "%", "Higher education (aged 15+)",
                     "pct_65_mais", "%", "Population aged 65 and over")
fig1
ggsave("resultados/figures_R_en/fig1_map_multiscale.png", fig1, width = 12, height = 9, dpi = 300, bg = "white")

# Figura suplementar S1
figS1 <- figura_dupla("pct_edif_nec_reparacao", "%", "Buildings in need of repair",
                      "pct_artificializado", "%", "Artificial surfaces")
ggsave("resultados/figures_R_en/figS1_map_multiscale.png", figS1, width = 12, height = 9, dpi = 300, bg = "white")
