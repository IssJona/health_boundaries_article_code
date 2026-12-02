# 00 Config: shared settings for every output script (paths, colours, theme)

# Paths are built with the `here` package, relative to the project root
# Much like py files, moving or copying the whole folder keeps every script working

# Use this file to:
# - Change colours
# - Change labels
# - Change theme

suppressPackageStartupMessages({
  library(here)
  library(sf)
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(readr)
  library(scales)
  library(patchwork)
})

here::i_am("scripts/R_figures_en/00_config.R")

# 0. Paths ----
GPKG_BASE <- here("resultados", "geopckg", "territorio_continente_2021.gpkg") # multiscale base
GPKG_FRONT <- here("resultados", "geopckg", "fronteiras_fragilidade_2021.gpkg") # boundaries + fragility
TABLES <- here("resultados", "tables")  # CSV tables
OUTPUT <- here("resultados", "figures_R_en")  # figures are saved here
dir.create(OUTPUT, showWarnings = FALSE, recursive = TRUE)

# 1. Colours, shapes and labels for the indicator categories ----

# the names on the left are the category codes used in the data tables
# translations avaliable in README
COR_CAT <- c(
  demografia    = "#68C3D4",
  socioeconomia = "#381d2a", 
  habitacao     = "#f39b6d",
  uso_solo      = "#679436"
) 
FORMA_CAT <- c(demografia = 16,
               socioeconomia = 15,
               habitacao = 17,
               uso_solo = 18)
NOME_CAT <- c(demografia = "Demographic",
              socioeconomia = "Socioeconomic",
              habitacao = "Housing",
              uso_solo = "Land use")

# 2. Colour ramps for maps ----

RAMPA_SEQ <- c("#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b") 
RAMPA_DIV <- c("#1c5cab", "#86b6ef", "#e1e0d9", "#f0a07c", "#b03d0e") 

# 3. Labels for the levels ----

NIVEIS_GRELHA <- c(grelha_1km = "1 km",
                   grelha_2km = "2 km",
                   grelha_5km = "5 km",
                   grelha_10km = "10 km")

NIVEIS_ADMIN <- c(seccao = "Section",
                  freguesia = "Parish",
                  municipio = "Municipality",
                  aces = "ACES",
                  uls = "ULS",
                  nuts3 = "NUTS III",
                  distrito = "District")

# 4. Theme ----
TINTA <- "#0b0b0b"   # main text
TINTA2 <- "#52514e"   # secondary text
GRELHA <- "#e1e0d9"   # grid lines
FUNDO <- "#ffffff"   # background

tema <- theme_minimal(base_size = 10) +
  theme(plot.background = element_rect(fill = FUNDO, colour = NA),
        panel.grid.major = element_line(colour = GRELHA, linewidth = 0.3),
        panel.grid.minor = element_blank(),
        axis.text = element_text(colour = TINTA2), axis.title = element_text(colour = TINTA2),
        plot.title = element_blank(),
        plot.subtitle = element_blank(),
        strip.text = element_text(colour = TINTA, hjust = 0, size = 10),
        legend.position = "bottom")

# 5. Save figures (PNG 300 dpi + vector PDF) ----
guardar <- function(p, nome, w = 9, h = 4) {
  ggsave(file.path(OUTPUT, paste0(nome, ".png")), p, width = w, height = h, dpi = 300, bg = FUNDO)
  ggsave(file.path(OUTPUT, paste0(nome, ".pdf")), p, width = w, height = h, bg = FUNDO)
  message("saved: ", nome)
}
