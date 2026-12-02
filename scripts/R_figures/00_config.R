
# Configuração comum: pastas, cores e tema. Altere aqui as cores.

suppressPackageStartupMessages({
  library(sf); library(ggplot2); library(dplyr); library(tidyr); library(readr); library(scales)
})

PASTA      <- "." # pasta "resultados"
GPKG_BASE  <- file.path(PASTA, "territorio_continente_2021.gpkg")
GPKG_FRONT <- file.path(PASTA, "fronteiras_fragilidade_2021.gpkg")
TABELAS    <- file.path(PASTA, "tabelas")
SAIDA      <- file.path(PASTA, "figuras_R")
dir.create(SAIDA, showWarnings = FALSE)

# 1. Cores por família de indicadores  ----
COR_FAMILIA <- c(
  demografia    = "#2a78d6",
  socioeconomia = "#eb6834",
  habitacao     = "#1baf7a",
  uso_solo      = "#eda100" 
)
FORMA_FAMILIA <- c(demografia = 16, socioeconomia = 15, habitacao = 17, uso_solo = 18)
NOME_FAMILIA  <- c(demografia = "Demografia", socioeconomia = "Socioeconomia",
                   habitacao = "Habitação", uso_solo = "Uso do solo")

# 2. Rampas para mapas ----
RAMPA_SEQ <- c("#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b")     
RAMPA_DIV <- c("#1c5cab", "#86b6ef", "#e1e0d9", "#f0a07c", "#b03d0e")     

# ---- Nomes dos níveis ----
NIVEIS_GRELHA <- c(grelha_1km = "1 km", grelha_2km = "2 km", grelha_5km = "5 km", grelha_10km = "10 km")
NIVEIS_ADMIN  <- c(seccao = "Secção", freguesia = "Freguesia", municipio = "Município",
                   aces = "ACES", uls = "ULS", nuts3 = "NUTS III", distrito = "Distrito")

# ---- Tema gráfico ----
TINTA <- "#0b0b0b"; TINTA2 <- "#52514e"; GRELHA <- "#e1e0d9"; FUNDO <- "#fcfcfb"
tema <- theme_minimal(base_size = 10) +
  theme(plot.background = element_rect(fill = FUNDO, colour = NA),
        panel.grid.major = element_line(colour = GRELHA, linewidth = 0.3),
        panel.grid.minor = element_blank(),
        axis.text = element_text(colour = TINTA2), axis.title = element_text(colour = TINTA2),
        plot.title = element_text(colour = TINTA, face = "plain", size = 11),
        plot.subtitle = element_text(colour = TINTA2, size = 9),
        strip.text = element_text(colour = TINTA, hjust = 0, size = 10),
        legend.position = "bottom")

guardar <- function(p, nome, w = 9, h = 4) {
  ggsave(file.path(SAIDA, paste0(nome, ".png")), p, width = w, height = h, dpi = 300, bg = FUNDO)
  ggsave(file.path(SAIDA, paste0(nome, ".pdf")), p, width = w, height = h, bg = FUNDO)
  message("guardado: ", nome)
}
