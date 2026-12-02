# Figura 1 — % da variância entre células de 1 km que se mantém em cada nível
source("R/00_config.R", encoding = "UTF-8")

familias <- list(
  demografia    = c("dens_pop_km2", "pct_65_mais", "indice_envelhecimento", "pct_nasc_estrangeiro",
                    "pct_mudou_residencia_1ano", "dim_media_agregado"),
  socioeconomia = c("pct_ensino_superior_15mais", "taxa_desemprego", "racio_emprego_15_64",
                    "pct_reformados", "pct_nac_estrangeira"),
  habitacao     = c("pct_aloj_vagos_secund", "pct_aloj_arrendados", "pct_edif_nec_reparacao"),
  uso_solo      = c("pct_artificializado", "pct_agricultura", "pct_floresta", "pct_eucalipto",
                    "pct_matos", "pct_verde_urbano"))
mapa_fam <- tibble(indicador = unlist(familias), familia = rep(names(familias), lengths(familias)))

r <- read_csv(file.path(PASTA, "resumo_escalas.csv"), show_col_types = FALSE) |>
  inner_join(mapa_fam, by = "indicador") |>
  filter(nivel %in% c(names(NIVEIS_GRELHA), names(NIVEIS_ADMIN)))
n_un <- r |> group_by(nivel) |> summarise(n = max(n_unidades))
d <- r |> group_by(familia, nivel) |> summarise(v = mean(pct_variancia_1km_explicada, na.rm = TRUE), .groups = "drop") |>
  left_join(n_un, by = "nivel") |>
  mutate(familia = factor(familia, names(COR_FAMILIA)),
         painel = ifelse(nivel %in% names(NIVEIS_GRELHA), "Grelha regular", "Unidades administrativas e de saúde"),
         rotulo = paste0(c(NIVEIS_GRELHA, NIVEIS_ADMIN)[nivel], "\n(n=", format(n, big.mark = " ", trim = TRUE), ")"),
         ordem = match(nivel, c(names(NIVEIS_GRELHA), names(NIVEIS_ADMIN))),
         rotulo = reorder(rotulo, ordem),
         painel = factor(painel, c("Grelha regular", "Unidades administrativas e de saúde")))

p <- ggplot(d, aes(rotulo, v, colour = familia, shape = familia, group = familia)) +
  geom_line(linewidth = 0.9) + geom_point(size = 2.6) +
  facet_grid(~painel, scales = "free_x", space = "free_x") +
  scale_colour_manual(values = COR_FAMILIA, labels = NOME_FAMILIA, name = NULL) +
  scale_shape_manual(values = FORMA_FAMILIA, labels = NOME_FAMILIA, name = NULL) +
  scale_y_continuous(limits = c(0, 100), expand = expansion(mult = c(0, 0.03))) +
  labs(x = NULL, y = "% da variância entre células de 1 km\nque se mantém após agregar",
       title = "Quanto da heterogeneidade local sobrevive à agregação",
       subtitle = "Média dos indicadores de cada família; ponderação pela população (demografia/socioeconomia/habitação) ou área (uso do solo)") +
  tema + theme(panel.grid.major.x = element_blank(), axis.text.x = element_text(size = 7.5))
guardar(p, "fig1_variancia_por_escala", w = 9, h = 4.2)
