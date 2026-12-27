# Seridó/RN — Vegetação e calor com Landsat 8 e NDVI

Análise da vegetação da Caatinga no Seridó potiguar (recorte em torno de Caicó/RN) em 2013, 2018 e 2023, usando imagens Landsat 8 no Google Earth Engine e o índice NDVI.

![Mapas NDVI do Seridó em 2013, 2018 e 2023](serido-ndvi-2013-2018-2023.png)

## O problema

O Seridó é uma das regiões mais secas do Brasil e está no mapa da desertificação. A pergunta deste projeto: **a vegetação do recorte de Caicó diminuiu ou aumentou entre 2013 e 2023, e o que aconteceu com a temperatura da superfície?**

## Resultados

| Ano | NDVI médio | Vegetação (NDVI > 0,3) | Vegetação densa (NDVI > 0,5) | Temperatura da superfície |
|-----|-----------|------------------------|------------------------------|---------------------------|
| 2013 | 0,350 | 68,14% | 7,87% | 42,4 °C |
| 2018 | 0,407 | 90,11% | 15,66% | 40,6 °C |
| 2023 | 0,455 | 94,19% | 33,88% | 41,2 °C |

O recorte esverdeou no período: o NDVI médio subiu de 0,350 para 0,455 e a vegetação densa foi de 7,87% para 33,88% da área, com a superfície 1,2 °C mais fria em 2023 do que em 2013.

**Leitura com cautela:** isso não prova ausência de desertificação. A Caatinga perde folha na seca e reverdece com a chuva (fenologia), e 2013 foi um ano seco no Nordeste. O NDVI mais alto pode refletir anos mais chuvosos, não recuperação permanente. Próximo passo: comparar os mesmos meses da estação seca e cruzar com dados de chuva.

## Como foi feito

1. Coleção `LANDSAT/LC08/C02/T1_L2` no Google Earth Engine, filtrada por ano e pelo polígono do Seridó (lon −37,25 a −36,95; lat −6,65 a −6,35).
2. Máscara de nuvens pela banda `QA_PIXEL`.
3. Mediana anual por pixel, que apaga nuvens e sombras.
4. Exportação GeoTIFF (30 m) para o Google Drive.
5. Leitura com `rasterio` e cálculo do NDVI com a escala da Coleção 2 (`* 0.0000275 − 0.2`), banda 4 = vermelho, banda 5 = infravermelho próximo.
6. Temperatura da superfície pela banda térmica `ST_B10` (escala 0,00341802, offset 149, Kelvin → Celsius).

## A Matemática do projeto

- Uma imagem é uma função de duas variáveis (matriz de pixels).
- A mediana é uma estatística robusta: ignora valores extremos como nuvens.
- O NDVI é uma razão normalizada, `(NIR − Vermelho) / (NIR + Vermelho)`, sempre entre −1 e 1 e invariante à escala de iluminação.
- Percentuais de vegetação são a média de uma máscara booleana.
- Escala e offset do Landsat são conversões afins.

## Limitações

- Mediana anual mistura estações; a fenologia da Caatinga influencia o NDVI.
- Um único recorte em torno de Caicó não representa todo o Seridó.
- Temperatura de superfície não é temperatura do ar.

## Tecnologias

Python, Google Earth Engine, Landsat 8, rasterio, NumPy, Matplotlib, Google Colab.

---

Projeto da especialização em Visão Computacional
(Sigmoidal, módulo 2), com região e análise próprias.
Autora: Kaline Souza dos Santos.

## Artigo / Article

- 🇧🇷 [Seridó visto do espaço: visão computacional com imagens de satélite](https://medium.com/@kaline-souza/serid%C3%B3-visto-do-espa%C3%A7o-vis%C3%A3o-computacional-com-imagens-de-sat%C3%A9lite-65042c44fe0f)
- 🌍 [Seridó from Space: Computer Vision with Satellite Images](https://medium.com/@kaline-souza/serid%C3%B3-from-space-computer-vision-with-satellite-images-3d45bd915e8b)
