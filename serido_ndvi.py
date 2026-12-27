# -*- coding: utf-8 -*-
"""
Seridó/RN - Vegetation and heat with Landsat 8 and NDVI
Project from the Computer Vision Specialization (Sigmoidal, module 2),
with my own study region and analysis.
Author: Kaline Souza dos Santos.

Pipeline run in Google Colab:
1. Google Earth Engine: imagens Landsat 8 (2013, 2018, 2023),
   cloud mask, annual median, and GeoTIFF export to Drive.
2. GeoTIFF reading with rasterio, NDVI and surface
   temperature calculation, and map generation.
"""

import glob

import ee
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from google.colab import drive


# ----------------------------------------------------------------------
# 1. Authentication and study region (Seridó/RN, around Caicó)
# ----------------------------------------------------------------------
ee.Authenticate(auth_mode="notebook")
ee.Initialize(project="kaline-earth-engine")  # replace with your project


def cloud_mask_l8(image):
    """Mask clouds and shadows using the Landsat 8 QA_PIXEL band."""
    qa = image.select("QA_PIXEL")
    cloud = qa.bitwiseAnd(1 << 3).eq(0)          # bit 3: cloud
    shadow = qa.bitwiseAnd(1 << 4).eq(0)         # bit 4: cloud shadow
    return image.updateMask(cloud).updateMask(shadow)


geometry_serido = ee.Geometry.Polygon(
    [[[-37.25, -6.35],
      [-37.25, -6.65],
      [-36.95, -6.65],
      [-36.95, -6.35]]], None, False)


def annual_image(year):
    """Cloud-masked annual Landsat 8 median, clipped to the study area."""
    return (ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
            .filterDate(f"{year}-01-01", f"{year + 1}-01-01")  # end date is exclusive
            .filterBounds(geometry_serido)
            .map(cloud_mask_l8)
            .median()
            .clip(geometry_serido))


# ----------------------------------------------------------------------
# 2. Export to Google Drive ("serido" folder)
# ----------------------------------------------------------------------
config_serido = {
    "folder": "serido",
    "scale": 30,
    "region": geometry_serido,
    "fileFormat": "GeoTIFF",
    "maxPixels": 1e13,
}

tasks = {}
for year in [2013, 2018, 2023]:
    task = ee.batch.Export.image.toDrive(
        image=annual_image(year),
        description=f"serido{year}",
        **config_serido,
    )
    task.start()
    tasks[year] = task

# Track with: tasks[year].status()["state"] -> "COMPLETED"


# ----------------------------------------------------------------------
# 3. NDVI and surface temperature from the GeoTIFFs
# ----------------------------------------------------------------------
drive.mount("/content/drive")


def get_ndvi(path):
    """NDVI using the Landsat Collection 2 scale.

    Band 4 = red, band 5 = near-infrared (NIR).
    NDVI = (NIR - Red) / (NIR + Red), between -1 and 1.
    """
    with rasterio.open(path) as ds:
        red_raw = ds.read(4).astype(float)
        nir_raw = ds.read(5).astype(float)
    red = red_raw * 0.0000275 - 0.2
    nir = nir_raw * 0.0000275 - 0.2
    valid = (red_raw > 0) & (nir_raw > 0) & ((nir + red) != 0)
    ndvi = np.full(nir.shape, np.nan)
    ndvi[valid] = (nir[valid] - red[valid]) / (nir[valid] + red[valid])
    return ndvi


def mean_temperature(path):
    """Mean surface temperature (Celsius) from the ST_B10 band."""
    with rasterio.open(path) as ds:
        thermal = ds.read(9).astype(float)
    kelvin = thermal * 0.00341802 + 149.0
    celsius = np.where(thermal > 0, kelvin - 273.15, np.nan)
    return np.nanmean(celsius)


for year in [2013, 2018, 2023]:
    path = glob.glob(
        f"/content/drive/MyDrive/**/serido{year}.tif", recursive=True)[0]
    ndvi = get_ndvi(path)
    vegetation = np.nanmean(np.where(np.isnan(ndvi), np.nan, ndvi > 0.3)) * 100
    dense = np.nanmean(np.where(np.isnan(ndvi), np.nan, ndvi > 0.5)) * 100
    temp = mean_temperature(path)
    print(f"Seridó {year}: mean NDVI={np.nanmean(ndvi):.3f} | "
          f"vegetation (>0.3)={vegetation:.2f}% | "
          f"dense (>0.5)={dense:.2f}% | "
          f"surface temp.={temp:.1f} C")


# ----------------------------------------------------------------------
# 4. Side-by-side NDVI maps
# ----------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(18, 6))
for ax, year in zip(axes, [2013, 2018, 2023]):
    path = glob.glob(
        f"/content/drive/MyDrive/**/serido{year}.tif", recursive=True)[0]
    ndvi = get_ndvi(path)
    im = ax.imshow(ndvi, cmap="RdYlGn", vmin=0, vmax=0.8)
    ax.set_title(f"Seridó/RN - NDVI {year}")
    ax.axis("off")
fig.colorbar(im, ax=axes, shrink=0.8, label="NDVI")
fig.savefig("serido-ndvi-2013-2018-2023.png", dpi=150, bbox_inches="tight")
plt.show()
