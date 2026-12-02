# Mapas: fragilidade (grelha 5 km deslocada), força das fronteiras ULS e uma função para mapear
# qualquer indicador em qualquer nível.
source("R/00_config.R", encoding = "UTF-8")
sf_use_s2(FALSE)

mun <- st_read(GPKG_BASE, layer = "municipio", quiet = TRUE)

# ---- Mapa A: fragilidade global (5 km) nas células povoadas ----
cel <- st_read(GPKG_FRONT, layer = "celulas_1km_fragilidade", quiet = TRUE) |> filter(pop_total > 0)
lim <- quantile(cel$fragilidade_global_5km, c(.05, .95), na.rm = TRUE)
mA <- ggplot() +
  geom_sf(data = cel, aes(fill = fragilidade_global_5km), colour = NA) +
  geom_sf(data = mun, fill = NA, colour = "#898781", linewidth = 0.1) +
  scale_fill_gradientn(colours = RAMPA_SEQ, limits = lim, oob = squish, na.value = "grey90",
                       name = "Fragilidade\n(SD entre deslocamentos /\nSD entre células)") +
  labs(title = "Fragilidade ao recorte da grelha de 5 km", subtitle = "Células de 1 km povoadas") +
  tema + coord_sf(datum = NA) + theme(axis.text = element_blank(), panel.grid = element_blank(), legend.position = "right")
guardar(mA, "mapa_fragilidade_5km", w = 6, h = 8)

# ---- Mapa B: força das fronteiras entre ULS (ou outro nível: aces, municipio, freguesia, nuts3, distrito) ----
mapa_fronteiras <- function(nivel = "uls", familia = "global") {
  fr <- st_read(GPKG_FRONT, layer = paste0("fronteiras_", nivel), quiet = TRUE)
  col <- paste0("forca_", familia)
  ggplot() +
    geom_sf(data = mun, fill = "#f6f6f3", colour = GRELHA, linewidth = 0.15) +
    geom_sf(data = fr, aes(colour = .data[[col]]), linewidth = 1.1) +
    scale_colour_gradientn(colours = RAMPA_DIV, limits = c(0.6, 1.4), oob = squish,
                           name = "Força da fronteira\n(1 = igual ao interior)") +
    labs(title = paste0("Fronteiras: ", nivel, " — família: ", familia),
         subtitle = "Azul: a fronteira corta território homogéneo · Laranja: a fronteira separa territórios diferentes") +
    tema + coord_sf(datum = NA) + theme(axis.text = element_blank(), panel.grid = element_blank(), legend.position = "right")
}
guardar(mapa_fronteiras("uls", "global"), "mapa_fronteiras_uls", w = 6, h = 8)
guardar(mapa_fronteiras("aces", "socioeconomia"), "mapa_fronteiras_aces_socioeconomia", w = 6, h = 8)

# ---- Função genérica: um indicador em vários níveis lado a lado (a "subir e descer" de escala) ----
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
guardar(mapa_multiescala("pct_65_mais", titulo = "% 65+ anos"), "mapa_multiescala_pct65", w = 12, h = 5)
guardar(mapa_multiescala("pct_ensino_superior_15mais", titulo = "% ensino superior (15+)"), "mapa_multiescala_ensino_superior", w = 12, h = 5)
