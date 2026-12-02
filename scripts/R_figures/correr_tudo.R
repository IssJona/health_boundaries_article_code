# Corre todas as figuras. Antes: setwd("C:/…/projeto_territorio/resultados")
# Pacotes necessários: install.packages(c("sf", "ggplot2", "dplyr", "tidyr", "readr", "scales"))
for (f in c("R/01_fig_variancia.R", "R/02_fig_fronteiras.R", "R/03_fig_robustez.R", "R/04_mapas.R")) {
  message("== ", f); source(f, local = new.env(), encoding = "UTF-8")
}
