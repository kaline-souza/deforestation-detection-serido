# -*- coding: utf-8 -*-
"""
Serido/RN - Vegetacao e calor com Landsat 8 e NDVI
Projeto da especializacao em Visao Computacional (Sigmoidal, modulo 2),
com regiao e analise proprias.
Autora: Kaline Souza dos Santos.

Pipeline executado no Google Colab:
1. Google Earth Engine: imagens Landsat 8 (2013, 2018, 2023),
   mascara de nuvens, mediana anual e exportacao GeoTIFF para o Drive.
2. Leitura dos GeoTIFFs com rasterio, calculo do NDVI e da
   temperatura de superficie, e geracao dos mapas.
"""

import glob

import ee
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from google.colab import drive


# ----------------------------------------------------------------------
# 1. Autenticacao e regiao de estudo (Serido/RN, em torno de Caico)
# ----------------------------------------------------------------------
ee.Authenticate(auth_mode="notebook")
ee.Initialize(project="kaline-earth-engine")  # troque pelo seu projeto


def cloud_mask_l8(image):
    """Mascara nuvens e sombras usando a banda QA_PIXEL do Landsat 8."""
    qa = image.select("QA_PIXEL")
    cloud = qa.bitwiseAnd(1 << 3).eq(0)          # bit 3: nuvem
    shadow = qa.bitwiseAnd(1 << 4).eq(0)         # bit 4: sombra de nuvem
    return image.updateMask(cloud).updateMask(shadow)


geometry_serido = ee.Geometry.Polygon(
    [[[-37.25, -6.35],
      [-37.25, -6.65],
      [-36.95, -6.65],
      [-36.95, -6.35]]], None, False)


def imagem_anual(ano):
    """Mediana anual Landsat 8 sem nuvens, recortada na regiao."""
    return (ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
            .filterDate(f"{ano}-01-01", f"{ano + 1}-01-01")  # fim exclusivo
            .filterBounds(geometry_serido)
            .map(cloud_mask_l8)
            .median()
            .clip(geometry_serido))


# ----------------------------------------------------------------------
# 2. Exportacao para o Google Drive (pasta "serido")
# ----------------------------------------------------------------------
config_serido = {
    "folder": "serido",
    "scale": 30,
    "region": geometry_serido,
    "fileFormat": "GeoTIFF",
    "maxPixels": 1e13,
}

tarefas = {}
for ano in [2013, 2018, 2023]:
    tarefa = ee.batch.Export.image.toDrive(
        image=imagem_anual(ano),
        description=f"serido{ano}",
        **config_serido,
    )
    tarefa.start()
    tarefas[ano] = tarefa

# Acompanhe com: tarefas[ano].status()["state"] -> "COMPLETED"


# ----------------------------------------------------------------------
# 3. NDVI e temperatura de superficie a partir dos GeoTIFFs
# ----------------------------------------------------------------------
drive.mount("/content/drive")


def get_ndvi(caminho):
    """NDVI com a escala da Colecao 2 do Landsat.

    Banda 4 = vermelho, banda 5 = infravermelho proximo (NIR).
    NDVI = (NIR - Vermelho) / (NIR + Vermelho), entre -1 e 1.
    """
    with rasterio.open(caminho) as ds:
        vermelho_bruto = ds.read(4).astype(float)
        nir_bruto = ds.read(5).astype(float)
    vermelho = vermelho_bruto * 0.0000275 - 0.2
    nir = nir_bruto * 0.0000275 - 0.2
    valido = (vermelho_bruto > 0) & (nir_bruto > 0) & ((nir + vermelho) != 0)
    ndvi = np.full(nir.shape, np.nan)
    ndvi[valido] = (nir[valido] - vermelho[valido]) / (nir[valido] + vermelho[valido])
    return ndvi


def temperatura_media(caminho):
    """Temperatura media de superficie (Celsius) pela banda ST_B10."""
    with rasterio.open(caminho) as ds:
        termica = ds.read(9).astype(float)
    kelvin = termica * 0.00341802 + 149.0
    celsius = np.where(termica > 0, kelvin - 273.15, np.nan)
    return np.nanmean(celsius)


for ano in [2013, 2018, 2023]:
    caminho = glob.glob(
        f"/content/drive/MyDrive/**/serido{ano}.tif", recursive=True)[0]
    ndvi = get_ndvi(caminho)
    vegetacao = np.nanmean(np.where(np.isnan(ndvi), np.nan, ndvi > 0.3)) * 100
    densa = np.nanmean(np.where(np.isnan(ndvi), np.nan, ndvi > 0.5)) * 100
    temp = temperatura_media(caminho)
    print(f"Serido {ano}: NDVI medio={np.nanmean(ndvi):.3f} | "
          f"vegetacao (>0.3)={vegetacao:.2f}% | "
          f"densa (>0.5)={densa:.2f}% | "
          f"temp. superficie={temp:.1f} C")


# ----------------------------------------------------------------------
# 4. Mapas NDVI lado a lado
# ----------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(18, 6))
for ax, ano in zip(axes, [2013, 2018, 2023]):
    caminho = glob.glob(
        f"/content/drive/MyDrive/**/serido{ano}.tif", recursive=True)[0]
    ndvi = get_ndvi(caminho)
    im = ax.imshow(ndvi, cmap="RdYlGn", vmin=0, vmax=0.8)
    ax.set_title(f"Serido/RN - NDVI {ano}")
    ax.axis("off")
fig.colorbar(im, ax=axes, shrink=0.8, label="NDVI")
fig.savefig("serido-ndvi-2013-2018-2023.png", dpi=150, bbox_inches="tight")
plt.show()
