# Figura 3 — robustez: razão fronteira/interior para ACES e ULS em cada variante da análise
source("R/00_config.R", encoding = "UTF-8")

r <- read_csv(file.path(TABELAS, "R_robustez_forca_fronteiras.csv"), show_col_types = FALSE) |>
  filter(nivel %in% c("aces", "uls", "municipio", "freguesia")) |>
  mutate(nivel = factor(c(freguesia = "Freguesia", municipio = "Município", aces = "ACES", uls = "ULS")[nivel],
                        c("Freguesia", "Município", "ACES", "ULS")),
         familia = factor(familia, names(COR_FAMILIA)),
         principal = grepl("^principal", variante),
         variante = reorder(variante, as.numeric(principal)))

p <- ggplot(r, aes(razao, variante, colour = familia, shape = familia)) +
  geom_vline(xintercept = 1, linetype = "dashed", colour = "#898781") +
  geom_errorbarh(aes(xmin = ic95_inf, xmax = ic95_sup), height = 0, linewidth = 0.6,
                 position = position_dodge(width = 0.6)) +
  geom_point(size = 1.8, position = position_dodge(width = 0.6)) +
  facet_wrap(~nivel, nrow = 1) +
  scale_colour_manual(values = COR_FAMILIA, labels = NOME_FAMILIA, name = NULL) +
  scale_shape_manual(values = FORMA_FAMILIA, labels = NOME_FAMILIA, name = NULL) +
  coord_cartesian(xlim = c(0.8, 1.6)) +
  labs(x = "Razão fronteira / interior (IC 95%)", y = NULL,
       title = "Análise de sensibilidade da força das fronteiras",
       subtitle = "A variante 'interior inclui pares da mesma secção' infla a socioeconomia por construção (valores repetidos dentro da secção)") +
  tema
guardar(p, "fig3_robustez", w = 10, h = 5)
