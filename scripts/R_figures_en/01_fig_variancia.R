
# 01 Figure 1: % of the variance between 1 km cells retained after aggregation, at each level

here::i_am("scripts/R_figures_en/01_fig_variancia.R")
source(here::here("scripts", "R_figures_en", "00_config.R"), encoding = "UTF-8")

# Indicators in each category (indicator codes in portuguese and same as resumo_escalas.csv)
categories <- list(
  demografia    = c("dens_pop_km2", "pct_65_mais", "indice_envelhecimento", "pct_nasc_estrangeiro",
                    "pct_mudou_residencia_1ano", "dim_media_agregado"),
  socioeconomia = c("pct_ensino_superior_15mais", "taxa_desemprego", "racio_emprego_15_64",
                    "pct_reformados", "pct_nac_estrangeira"),
  habitacao     = c("pct_aloj_vagos_secund", "pct_aloj_arrendados", "pct_edif_nec_reparacao"),
  uso_solo      = c("pct_artificializado", "pct_agricultura", "pct_floresta", "pct_eucalipto",
                    "pct_matos", "pct_verde_urbano"))
mapa_cat <- tibble(indicador = unlist(categories), cat = rep(names(categories), lengths(categories)))

r <- read_csv(file.path(TABLES, "resumo_escalas.csv"), show_col_types = FALSE) |>
  inner_join(mapa_cat, by = "indicador") |>
  filter(nivel %in% c(names(NIVEIS_GRELHA), names(NIVEIS_ADMIN)))
n_un <- r |> group_by(nivel) |> summarise(n = max(n_unidades)) # number of units per level

d <- r |> group_by(cat, nivel) |>
  summarise(v = mean(pct_variancia_1km_explicada, na.rm = TRUE), .groups = "drop") |>
  left_join(n_un, by = "nivel") |>
  mutate(cat = factor(cat, names(COR_CAT)),
         painel = ifelse(nivel %in% names(NIVEIS_GRELHA), "Regular grid", "Administrative and health units"),
         rotulo = paste0(c(NIVEIS_GRELHA, NIVEIS_ADMIN)[nivel], "\n(n=", format(n, big.mark = " ", trim = TRUE), ")"),
         ordem = match(nivel, c(names(NIVEIS_GRELHA), names(NIVEIS_ADMIN))),
         rotulo = reorder(rotulo, ordem),
         painel = factor(painel, c("Regular grid", "Administrative and health units")))

p <- ggplot(d, aes(rotulo, v, colour = cat, shape = cat, group = cat)) +
  geom_line(linewidth = 0.9) + geom_point(size = 2.6) +
  facet_grid(~painel, scales = "free_x", space = "free_x") +
  scale_colour_manual(values = COR_CAT, labels = NOME_CAT, name = NULL) +
  scale_shape_manual(values = FORMA_CAT, labels = NOME_CAT, name = NULL) +
  scale_y_continuous(limits = c(0, 100), expand = expansion(mult = c(0, 0.03))) +
  labs(x = NULL, y = "% of variance between 1 km cells\nretained after aggregation") +
  tema + theme(panel.grid.major.x = element_blank(), axis.text.x = element_text(size = 7.5))
p
guardar(p, "fig1_variance_by_level", w = 9, h = 4.2)
