# Base multiescala – Portugal Continental, Censos 2021

## Ficheiros
- `territorio_continente_2021.gpkg`: grelhas de 1, 2, 5 e 10 km, secção, freguesia, município, ACES, ULS, NUTS III, distrito, instituições hospitalares (2021) e a tabela `resumo_escalas`
- `territorio_continente_2021_subseccoes.gpkg`: subsecções BGRI 2021 (cerca de 203 mil polígonos, num ficheiro à parte por causa do tamanho)
- `resumo_escalas.csv`: o mesmo resumo em CSV

Todas as camadas estão em EPSG:3035 (ETRS89-LAEA) e todas as camadas de polígonos têm as mesmas colunas, por isso é possível trocar de escala e manter a mesma simbologia no QGIS.

## Fontes
| Bloco | Fonte | Nível nativo |
|---|---|---|
| População, sexo, idade, empregados, local de nascimento, residência há 1 ano | Eurostat, grelha Censos 2021 (v3) | Célula de 1 km |
| Residentes por sexo e idade, edifícios (época, estado), alojamentos (vagos, arrendados), agregados | INE, Ficheiro Síntese 2021 por subsecção (**definitivos**) | Subsecção |
| Escolaridade, desemprego, atividade, setor, nacionalidade, reformados, 75+ | INE, Ficheiro Síntese 2021 por secção (**definitivos**) | Secção, repartida pelas subsecções em proporção dos residentes |
| Limites das subsecções | INE, BGRI 2021 | – |
| Uso do solo | DGT, COS2023 v1 (Série 2) | Polígonos (UMC 1 ha) |
| Limites de freguesia, município e distrito | DGT, CAOP 2021 | – |
| NUTS III 2013, ACES, ULS 2024 | `geo_linkage_2024_v6.csv` | Freguesia de 2013 |
| CSP (utentes, médico de família) | Portal da Transparência do SNS, dezembro de 2021 | ACES |
| Urgências e camas 2021 | Portal da Transparência do SNS | Instituição (ponto) |

## Método
1. A COS e as subsecções foram convertidas numa grelha raster de 10 m (EPSG:3035). Daí saem a área de cada classe de solo por célula e por subsecção, e uma tabela de correspondência subsecção × célula de 1 km.
2. **Variáveis do Eurostat nas subsecções:** a população de cada célula de 1 km foi repartida pelas subsecções que a intersetam, na proporção dos residentes da BGRI em cada pedaço. Nos níveis administrativos, estas variáveis são por isso **estimativas** (daí terem casas decimais).
3. **Variáveis da BGRI nas células:** cada subsecção foi repartida pelas células na proporção da sua área residencial (COS 1.1.x). Na grelha, estas variáveis são estimativas.
4. Os níveis superiores somam as contagens e só no fim calculam os indicadores. Os totais coincidem em todos os níveis: 9 871 565 habitantes (Eurostat) e 9 855 909 residentes (INE, valor oficial do Continente).
5. Validação: as contagens do INE repartidas pela grelha comparam-se com a grelha de 1 km nativa do INE (`validacao_grelha_ine.csv`). R² ≥ 0,997 e 2,9–4,0% do total atribuído a uma célula vizinha.
6. Os rácios ficam vazios quando o denominador é inferior a 20 pessoas, ou a 5 edifícios. A densidade das células da grelha fica vazia quando a área de terra é inferior a 10% da célula (litoral e fronteira).
7. A área (`area_ha`, `area_km2`) é a área da COS sem o oceano. Inclui as águas interiores.

## Indicadores
`dens_pop_km2`, `dens_alojamentos_km2`, `pct_0_14`, `pct_65_mais`, `indice_envelhecimento` (65+ / 0-14 × 100), `indice_dependencia` ((0-14 + 65+) / 15-64 × 100), `racio_emprego_15_64` (empregados / 15-64 × 100, uma aproximação à taxa de emprego), `pct_nasc_estrangeiro`, `pct_mudou_residencia_1ano`, `racio_sexos_h100m`, `dim_media_agregado`, `aloj_por_edificio`, `pct_<classe COS>` (% da área), `pct_artificializado` (soma das classes 1.x), `verde_urbano_m2_hab` (COS 1.8.1.1 por habitante), `dist_inst_hospitalar_km` (só na grelha de 1 km e nas subsecções: distância em linha reta ao ponto da instituição hospitalar mais próxima).

ACES: `csp_dez2021_*` (indicadores do SNS) e `csp_inscritos_por_100_hab` (inscritos / população Censos × 100).

## resumo_escalas
Para cada indicador e cada nível: número de unidades, distribuição (mínimo, p10, mediana, p90, máximo), coeficiente de variação e **`pct_variancia_1km_explicada`**. Este último mede a parte da variação entre células de 1 km que se mantém quando os dados são agregados a esse nível. Quanto mais baixo, mais heterogeneidade fica escondida dentro das unidades. A ponderação é pela população nos indicadores demográficos e pela área na densidade e no uso do solo.

## Limitações
- As variáveis socioeconómicas só existem à escala da secção. Abaixo da secção (subsecções e células de 1 km dentro da mesma secção) são estimativas e não variam realmente.
- A COS é de 2023 e não de 2021.
- O ponto de cada instituição hospitalar representa a sede, não cada hospital. As distâncias são indicativas.
- A correspondência dos ACES a 2021 foi feita a partir dos nomes de 2022 (ver `ACES_FIX` no script). Os 55 ACES coincidem com os do SNS de 2021.

## Análises de fronteiras e fragilidade (`fronteiras_fragilidade_2021.gpkg`, `tabelas/`, `figuras/`)
**B, força das fronteiras.** Para cada par de células de 1 km vizinhas (cerca de 180 mil pares), calcula-se a diferença entre os percentis de cada indicador e faz-se a média por família (demografia, socioeconomia, habitação, uso do solo). Os pares que atravessam a fronteira de um nível comparam-se com os pares interiores de secções diferentes. Assim, os valores repetidos dentro de uma secção não puxam a diferença interior para baixo. A comparação é estratificada por densidade, e os intervalos de confiança a 95% vêm de um bootstrap espacial por blocos de 50×50 km (500 réplicas).
- `tabelas/B_forca_fronteiras.csv`: razão entre a diferença na fronteira e a diferença no interior, por nível, família e indicador, com e sem a restrição de secção.
- `tabelas/B_regressao_efeito_marginal.csv`: efeito de cada tipo de fronteira com todas no mesmo modelo.
- Camadas `fronteiras_<nível>`: cada troço de fronteira entre duas unidades, com a sua força (`forca_<família>`, `forca_global`; 1 = igual ao interior).

**A, fragilidade ao recorte.** As grelhas de 2, 5 e 10 km são deslocadas em todas as posições de 1 km possíveis (4, 25 e 100 versões). Para cada célula de 1 km, a fragilidade é o desvio-padrão do valor da sua célula agregada entre versões, dividido pelo desvio-padrão entre células.
- Camada `celulas_1km_fragilidade`.
- Tabelas `A_fragilidade_por_*.csv`.

## Robustez (`tabelas/R_*.csv`)
- `R_robustez_forca_fronteiras.csv`: a análise B repetida em 8 variantes: sem estratificação, sem pares urbanos, sem a restrição de secção, blocos de 25 e 100 km, z-scores e células de 2 km.
- `R_resumo_aces_uls.csv`: desvio máximo face a 1 e número de intervalos de confiança que incluem o 1, para ACES e ULS.
- `R_robustez_fragilidade_uls.csv`: estabilidade da ordenação das ULS por fragilidade entre grelhas (correlação de Spearman).

## Figuras em R (`R/`)
Abre o R ou o RStudio com a pasta de trabalho em `resultados` (`setwd(".../projeto_territorio/resultados")`) e corre `source("R/correr_tudo.R", encoding = "UTF-8")`. As figuras ficam em `figuras_R/`, em PNG a 300 dpi e em PDF vetorial.
- As cores, os nomes e o tema estão todos em `R/00_config.R`.
- `04_mapas.R` tem duas funções que podes reutilizar:
  - `mapa_fronteiras(nivel, familia)`: a força das fronteiras para qualquer nível.
  - `mapa_multiescala(indicador, niveis)`: o mesmo indicador lado a lado em vários níveis.
- Pacotes: `install.packages(c("sf", "ggplot2", "dplyr", "tidyr", "readr", "scales"))`.
