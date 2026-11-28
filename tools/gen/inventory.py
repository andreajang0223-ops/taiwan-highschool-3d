import json, sys
from shapely.geometry import Point
from osmload import OSM
T = {l.split(',')[0]: (float(l.split(',')[1]), float(l.split(',')[2])) for l in open('targets.txt') if l.strip()}
NAMES = {l.split('|')[0]: l.split('|')[1] for l in open('/home/claude/taiwan-highschool-3d/tools/data/high115.txt', encoding='utf-8') if l.strip()}
out = {}
for code, (lat, lon) in T.items():
    o = OSM(f'osm/{code}.osm'); o.set_origin(lat, lon)
    feats = list(o.features())
    schools = [(i, t, g) for k, i, t, g in feats if k == 'area' and (t.get('amenity') in ('school', 'college') or t.get('landuse') == 'education')]
    p0 = Point(0, 0)
    cand = sorted(schools, key=lambda s: (not s[2].contains(p0), s[2].distance(p0)))
    best = cand[0] if cand else None
    info = {'name': NAMES[code], 'cands': [(i, t.get('name'), round(g.distance(p0)), round(g.area)) for i, t, g in cand[:4]]}
    if best:
        g = best[2]
        bl = [(t.get('name'), t.get('building:levels'), round(gg.area)) for k, i, t, gg in feats if k == 'area' and t.get('building') and g.buffer(2).contains(gg.centroid)]
        info['bld'] = len(bl); info['named'] = [b for b in bl if b[0]]
        info['lv'] = sum(1 for b in bl if b[1])
        info['sport'] = [(t.get('leisure'), t.get('sport')) for k, i, t, gg in feats if k == 'area' and t.get('leisure') in ('track', 'pitch', 'sports_centre', 'swimming_pool') and g.buffer(2).contains(gg.centroid)]
    out[code] = info
    print(code, info['name'], info['cands'][:2], 'bld', info.get('bld'), 'lv', info.get('lv'), 'named', info.get('named'), 'sport', len(info.get('sport', [])))
json.dump(out, open('inventory.json', 'w'), ensure_ascii=False, indent=1)
