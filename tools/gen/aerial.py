import math, sys, glob
from PIL import Image, ImageDraw, ImageFont
from osmload import OSM
def t2ll(x, y, z):
    n = 2 ** z; lon = x / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n)))); return lat, lon
def mosaic(code, lat0, lon0, z=19, half=125, scale=4, extra=None, out=None):
    T = '/mnt/user-data/uploads/高中職網站/_osm/tiles/'
    tiles = {}
    for p in glob.glob(T + f'{z}-*.jpg'):
        _, x, y = p.split('/')[-1][:-4].split('-'); tiles[(int(x), int(y))] = p
    o = OSM(f'osm/{code}.osm'); o.set_origin(lat0, lon0)
    W = int(2 * half * scale); img = Image.new('RGB', (W, W), 'black')
    n = 2 ** z
    def ll2t(lat, lon):
        return (lon + 180) / 360 * n, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    # sample: for every output pixel compute local xy -> lat/lon -> tile pixel (nearest)
    cache = {}
    px = img.load()
    for j in range(W):
        yy = -half + j / scale
        for i in range(W):
            xx = -half + i / scale
            lat, lon = o.latlon(xx, yy); tx, ty = ll2t(lat, lon)
            k = (int(tx), int(ty))
            if k not in tiles: continue
            if k not in cache: cache[k] = Image.open(tiles[k]).convert('RGB').load()
            px[i, j] = cache[k][min(255, int((tx - k[0]) * 256)), min(255, int((ty - k[1]) * 256))]
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 13)
    S = lambda p: ((p[0] + half) * scale, (p[1] + half) * scale)
    for g in range(-half, half + 1, 10):
        c = (255, 255, 255) if g % 50 == 0 else (120, 120, 120)
        if g % 50 == 0:
            d.line([S((g, -half)), S((g, half))], fill=c, width=1); d.line([S((-half, g)), S((half, g))], fill=c, width=1)
            d.text(S((g + 1, -half + 1)), str(g), fill=(255, 255, 0), font=f); d.text(S((-half + 1, g + 1)), str(g), fill=(255, 255, 0), font=f)
    for k, i, t, g in o.features():
        if k != 'area': continue
        col = (0, 255, 255) if t.get('building') else (255, 80, 80) if t.get('leisure') in ('track', 'pitch') else (255, 255, 0) if t.get('amenity') == 'school' else None
        if not col: continue
        for poly in getattr(g, 'geoms', [g]):
            pts = [S(p) for p in poly.exterior.coords]
            d.line(pts, fill=col, width=2)
            if t.get('name') and t.get('building'):
                c = poly.centroid; d.text(S((c.x, c.y)), t['name'], fill=(0, 255, 255), font=f)
    for poly, lab in (extra or []):
        d.line([S(p) for p in poly + poly[:1]], fill=(255, 0, 255), width=2)
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly); d.text(S((cx, cy)), lab, fill=(255, 0, 255), font=f)
    img.save(out or f'aerial_{code}.png')
if __name__ == '__main__':
    mosaic(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), half=int(sys.argv[4]) if len(sys.argv) > 4 else 125)
