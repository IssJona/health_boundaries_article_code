
# 02 Figure 2: boundary strength by level (boundary/interior ratio, 95% CI)

here::i_am("scripts/R_figures_en/02_fig_fronteiras.R")
source(here::here("scripts", "R_figures_en", "00_config.R"), encoding = "UTF-8")

niveis <- c(freguesia = "Parish", municipio = "Municipality", aces = "ACES", uls = "ULS",
            nuts3 = "NUTS III", distrito = "District")

b <- read_csv(file.path(TABLES, "B_forca_fronteiras.csv"), show_col_types = FALSE) |>
  filter(indicador %in% names(COR_CAT),  # category-level results only
         interior_exclui_mesma_seccao,  # main specification
         nivel %in% names(niveis)) |>
  mutate(nivel = factor(niveis[nivel], rev(niveis)),
         cat = factor(indicador, names(COR_CAT)))

p <- ggplot(b, aes(razao, nivel, colour = cat, shape = cat)) +
  geom_vline(xintercept = 1, linetype = "dashed", colour = "#898781") +
  geom_errorbarh(aes(xmin = ic95_inf, xmax = ic95_sup), height = 0, linewidth = 0.9) +
  geom_point(size = 2.6) +
  facet_wrap(~cat, nrow = 1, labeller = as_labeller(NOME_CAT)) +
  scale_colour_manual(values = COR_CAT, guide = "none") +
  scale_shape_manual(values = FORMA_CAT, guide = "none") +
  coord_cartesian(xlim = c(0.85, 1.2)) +
  labs(x = "Boundary strength (boundary/interior ratio, 95% CI)", y = NULL) +
  tema + theme(panel.grid.major.y = element_blank(), strip.text = element_text(hjust = 0.5))
p
guardar(p, "fig2_boundary_strength", w = 9, h = 3.6)
