"""Building footprints from NLSC 臺灣通用電子地圖 (EMAP) raster tiles, for campuses where OSM has few or no buildings.
Returns shapely polygons in the OSM object's local metres (x east, y south)."""
import math, glob, os
import numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon

TD = '/home/claude/hsgen/tiles/tiles/EMAP/'
BLD = np.array([234, 227, 234])
Z = 19
N = 2 ** Z


def ll2px(lat, lon):
    x = (lon + 180) / 360 * N
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * N
    return x * 256, y * 256


def px2ll(px, py):
    x, y = px / 256 / N, py / 256 / N
    lon = x * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))
    return lat, lon


def footprints(o, region):
    """o: OSM with origin set; region: shapely polygon (local metres) to search inside"""
    x0, y0, x1, y1 = region.bounds
    la_n, lo_w = o.latlon(x0, y0)
    la_s, lo_e = o.latlon(x1, y1)
    px0, py0 = ll2px(la_n, lo_w)
    px1, py1 = ll2px(la_s, lo_e)
    tx0, ty0, tx1, ty1 = int(px0 // 256), int(py0 // 256), int(px1 // 256), int(py1 // 256)
    W, H = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
    img = np.full((H, W, 3), 255, np.uint8)
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            p = f'{TD}{Z}-{tx}-{ty}.png'
            if os.path.exists(p):
                img[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = np.array(Image.open(p).convert('RGB'))
    d = np.abs(img.astype(int) - BLD).max(axis=2)
    mask = (d <= 7).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))   # bridge label text holes
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mpp = 156543.03 * math.cos(math.radians(o.lat0)) / N * 256 / 256   # metres per pixel at z19
    out = []
    for c in cnts:
        if cv2.contourArea(c) * mpp * mpp < 30:
            continue
        a = cv2.approxPolyDP(c, 1.2, True).reshape(-1, 2)
        if len(a) < 3:
            continue
        pts = []
        for px, py in a:
            lat, lon = px2ll(tx0 * 256 + px + 0.5, ty0 * 256 + py + 0.5)
            pts.append(o.xy(lat, lon))
        g = Polygon(pts).buffer(0)
        if g.is_empty:
            continue
        if g.geom_type == 'MultiPolygon':
            g = max(g.geoms, key=lambda q: q.area)
        if region.contains(g.centroid):
            out.append(g)
    return out
