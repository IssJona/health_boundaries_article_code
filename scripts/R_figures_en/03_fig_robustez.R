
# 03 Figure 4: sensitivity analysis of boundary strength (each variant of the analysis)

here::i_am("scripts/R_figures_en/03_fig_robustez.R")
source(here::here("scripts", "R_figures_en", "00_config.R"), encoding = "UTF-8")

niveis <- c(freguesia = "Parish", municipio = "Municipality", aces = "ACES", uls = "ULS")

r <- read_csv(file.path(TABLES, "R_robustez_forca_fronteiras.csv"), show_col_types = FALSE) |>
  filter(nivel %in% names(niveis)) |>
  # if table has portuguese names in the variables translates them
  mutate(variante = dplyr::recode(variante,
    "principal (1 km, estratificado, blocos 50 km)" = "main (1 km, stratified, 50 km blocks)",
    "sem estratifica\u00e7\u00e3o por densidade" = "no density stratification",
    "excluindo pares urbanos (\u2265500 hab/km\u00b2)" = "excluding urban pairs (\u2265500 inh/km\u00b2)",
    "interior inclui pares da mesma sec\u00e7\u00e3o" = "interior includes same-section pairs",
    "blocos de bootstrap 25 km" = "25 km bootstrap blocks",
    "blocos de bootstrap 100 km" = "100 km bootstrap blocks",
    "diferen\u00e7as em z-scores em vez de percentis" = "z-score differences instead of percentiles",
    "c\u00e9lulas de 2 km" = "2 km cells")) |>
  mutate(nivel = factor(niveis[nivel], niveis),
         cat = factor(familia, names(COR_CAT)),
         principal = grepl("^main", variante),
         variante = reorder(variante, as.numeric(principal))) # main specification on top

p <- ggplot(r, aes(razao, variante, colour = cat, shape = cat)) +
  geom_vline(xintercept = 1, linetype = "dashed", colour = "#898781") +
  geom_errorbarh(aes(xmin = ic95_inf, xmax = ic95_sup), height = 0, linewidth = 0.6,
                 position = position_dodge(width = 0.6)) +
  geom_point(size = 1.8, position = position_dodge(width = 0.6)) +
  facet_wrap(~nivel, nrow = 1) +
  scale_colour_manual(values = COR_CAT, labels = NOME_CAT, name = NULL) +
  scale_shape_manual(values = FORMA_CAT, labels = NOME_CAT, name = NULL) +
  coord_cartesian(xlim = c(0.8, 1.6)) +
  labs(x = "Boundary / interior ratio (95% CI)", y = NULL) +
  tema + theme(panel.grid.major.y = element_blank(), strip.text = element_text(hjust = 0.2))
p
guardar(p, "fig4_robustness", w = 10, h = 5)
