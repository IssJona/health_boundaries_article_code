# Figura 2 — força das fronteiras por nível (razão fronteira/interior, IC 95%)
source("R/00_config.R", encoding = "UTF-8")

niveis <- c(freguesia = "Freguesia", municipio = "Município", aces = "ACES", uls = "ULS", nuts3 = "NUTS III", distrito = "Distrito")
b <- read_csv(file.path(TABELAS, "B_forca_fronteiras.csv"), show_col_types = FALSE) |>
  filter(indicador %in% names(COR_FAMILIA), interior_exclui_mesma_seccao, nivel %in% names(niveis)) |>
  mutate(nivel = factor(niveis[nivel], rev(niveis)), familia = factor(indicador, names(COR_FAMILIA)))

p <- ggplot(b, aes(razao, nivel, colour = familia, shape = familia)) +
  geom_vline(xintercept = 1, linetype = "dashed", colour = "#898781") +
  geom_errorbarh(aes(xmin = ic95_inf, xmax = ic95_sup), height = 0, linewidth = 0.9) +
  geom_point(size = 2.6) +
  facet_wrap(~familia, nrow = 1, labeller = as_labeller(NOME_FAMILIA)) +
  scale_colour_manual(values = COR_FAMILIA, guide = "none") +
  scale_shape_manual(values = FORMA_FAMILIA, guide = "none") +
  coord_cartesian(xlim = c(0.85, 1.2)) +
  labs(x = "Diferença entre células vizinhas que atravessam a fronteira ÷ diferença no interior (IC 95%)", y = NULL,
       title = "As fronteiras administrativas quase não coincidem com descontinuidades no território",
       subtitle = "1 = sem descontinuidade; >1 a fronteira separa territórios diferentes; <1 corta território mais homogéneo que o interior") +
  tema + theme(panel.grid.major.y = element_blank())
guardar(p, "fig2_forca_fronteiras", w = 9, h = 3.6)
