
# Runs every figure script
# Ideally open projeto_territorio.Rproj in RStudio 
#  - run:  source("scripts/R_figures_en/correr_tudo.R")
#  - Packages: install.packages(c("here", "sf", "ggplot2", "dplyr", "tidyr", "readr", "scales"))

# Figures outputs are saved to resultados/figures_R_en (PNG 300 dpi + PDF).

here::i_am("scripts/R_figures_en/correr_tudo.R")
for (f in c("01_fig_variancia.R", "02_fig_fronteiras.R", "03_fig_robustez.R", "04_mapas.R")) {
  message("== ", f)
  source(here::here("scripts", "R_figures_en", f), local = new.env(), encoding = "UTF-8")
}
