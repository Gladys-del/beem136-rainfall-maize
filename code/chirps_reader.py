"""Read CHIRPS raster values at points.

Uses rasterio when it can be imported. Some locked-down Windows machines block rasterio's
bundled GDAL libraries ("Application Control policy has blocked this file"); there we fall
back to tifffile, which reads the same GeoTIFFs without GDAL.

Both readers share one cell-lookup rule so they return identical values. WFP coordinates
are rounded to two decimals, so many markets sit exactly on a cell edge of the 0.05-degree
grid (e.g. latitude -4.05). Floating-point rounding would then pick a cell at random; the
small epsilon makes the rule deterministic: a point on an edge belongs to the cell to its
east and south. Points outside the raster, and no-data cells, give NaN.
"""
import numpy as np

try:
    import rasterio
    USING = "rasterio"
except ImportError:                         # also raised for blocked DLLs
    rasterio = None
    USING = "tifffile"

EPS = 1e-6                                  # in cell units (1e-6 of 0.05 degrees)


def _lookup(arr, x0, y0, sx, sy, nodata, coords):
    lon, lat = np.array(coords, dtype=float).T
    col = np.floor((lon - x0) / sx + EPS).astype(int)
    row = np.floor((y0 - lat) / sy + EPS).astype(int)
    inside = (row >= 0) & (row < arr.shape[0]) & (col >= 0) & (col < arr.shape[1])
    vals = np.full(len(lon), np.nan)
    vals[inside] = arr[row[inside], col[inside]]
    vals[(vals == nodata) | (vals < 0)] = np.nan            # CHIRPS no-data is -9999
    return vals


def _sample_rasterio(path, coords):
    with rasterio.open(path) as src:
        t = src.transform
        arr = src.read(1).astype(float)
        nodata = src.nodata if src.nodata is not None else -9999.0
        return _lookup(arr, t.c, t.f, t.a, -t.e, nodata, coords)


def _sample_tifffile(path, coords):
    import tifffile
    with tifffile.TiffFile(path) as tf:
        page = tf.pages[0]
        arr = page.asarray().astype(float)
        sx, sy = page.tags[33550].value[:2]         # ModelPixelScale (degrees per pixel)
        x0, y0 = page.tags[33922].value[3:5]        # ModelTiepoint: upper-left corner
        nodata = -9999.0
        if 42113 in page.tags:                      # GDAL_NODATA tag, stored as text
            nodata = float(str(page.tags[42113].value).strip("\x00 "))
    return _lookup(arr, x0, y0, sx, sy, nodata, coords)


def sample_points(path, coords):
    """Values at (lon, lat) points, in mm for CHIRPS monthly files."""
    if rasterio is not None:
        return _sample_rasterio(path, coords)
    return _sample_tifffile(path, coords)
