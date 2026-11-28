"""OSM dump -> campus JSON in the format the 3D engine reads (CAMPUS_DATA / CAMPUS_Z entries).
World units are metres / 3; x east, z south."""
import json, math, re
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from osmload import OSM

U = 3.0
FH = 1.35
R1 = lambda v: round(v, 1)


def W(pt):
    return [R1(pt[0] / U), R1(pt[1] / U)]


def ring(poly, tol=0.35):
    """exterior ring of a shapely polygon -> world coords, positive area in (x, z) like the engine data"""
    g = poly.simplify(tol, preserve_topology=True)
    if g.geom_type != 'Polygon':
        g = max(getattr(g, 'geoms', [poly]), key=lambda q: q.area)
    g = orient(g, sign=1.0)
    pts = [W(p) for p in list(g.exterior.coords)[:-1]]
    out = []
    for p in pts:
        if not out or p != out[-1]:
            out.append(p)
    return out


def mrr(poly):
    """[cx, cz, w, d, ang] in world units; w is the long side, ang from that edge (engine convention)"""
    r = poly.minimum_rotated_rectangle
    c = list(r.exterior.coords)
    e = [(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in range(2)]
    L = [math.hypot(*v) for v in e]
    k = 0 if L[0] >= L[1] else 1
    dx, dz = e[k]
    ang = math.degrees(math.atan2(-dz, dx))
    cen = r.centroid
    return [R1(cen.x / U), R1(cen.y / U), R1(max(L) / U), R1(min(L) / U), R1(ang)]


def where(c, cen, rad):
    dx, dz = c.x - cen.x, c.y - cen.y
    if math.hypot(dx, dz) < rad * 0.28:
        return '校園中央'
    ns = '北' if dz < -rad * 0.18 else '南' if dz > rad * 0.18 else ''
    ew = '東' if dx > rad * 0.18 else '西' if dx < -rad * 0.18 else ''
    return '校園' + ns + ew + '側'


def zone_of(name):
    if re.search(r'行政|校長|辦公', name): return 'admin'
    if re.search(r'活動中心|體育|球館|游泳|風雨|操場|運動', name): return 'sports'
    if re.search(r'宿舍|餐廳|員生|合作社|會館', name): return 'living'
    if re.search(r'禮堂|中正堂|紀念堂|紅樓|司令台|亭|校門|牌樓|銅像', name): return 'landmark'
    return 'academic'


def code_of(name):
    n = re.sub(r'^(國立|縣立|市立|私立)', '', name)
    n = re.sub(r'(\(.*?\)|（.*?）)', '', n)
    for suf in ('大樓', '樓', '館', '堂', '中心'):
        if n.endswith(suf) and len(n) > len(suf) + 1:
            n = n[:-len(suf)]
            break
    return n[:2] if len(n) > 2 else n


def levels(tags, area, name):
    for k in ('building:levels',):
        try:
            v = float(re.findall(r'[\d.]+', tags.get(k, ''))[0])
            if v > 0: return int(round(v))
        except Exception:
            pass
    try:
        h = float(re.findall(r'[\d.]+', tags.get('height', ''))[0])
        if h > 0: return max(1, int(round(h / 3.6)))
    except Exception:
        pass
    if re.search(r'警衛|傳達|司令台|廁所|車棚|亭', name) or area < 60: return 1
    if re.search(r'活動中心|體育|禮堂|中正堂|紀念堂|風雨|球館', name): return 3
    if area < 200: return 2
    if area < 450: return 3
    return 4


def floor_bands(rect, f, col='#f5f3ee'):
    """sunshade ledges along both long facades, one per storey (same pattern as the university pages)"""
    if f < 2: return []
    cx, cz, w, d, ang = rect
    a = math.radians(ang)
    nx, nz = -math.sin(a), -math.cos(a)        # local +z axis after the engine's rotation.y = ang
    out = []
    for s in (1, -1):
        ox, oz = cx + nx * s * (d / 2 + 0.2), cz + nz * s * (d / 2 + 0.2)
        for k in range(1, f + 1):
            out.append({'t': 'box', 'c': [R1(ox), R1(oz)], 's': [R1(w * 0.995), 0.4, 0.22], 'y': R1(k * FH + 0.36), 'a': R1(ang if s == 1 else ang + 180), 'col': col})
    return out


SPORT = {'soccer': 'soccer', 'tennis': 'tennis'}


def generate(code, osm_path, lat, lon, school_name, intro=None, overrides=None, use_emap=True):
    o = OSM(osm_path)
    o.set_origin(lat, lon)
    feats = list(o.features())
    p0 = Point(0, 0)
    schools = [(i, t, g) for k, i, t, g in feats if k == 'area' and (t.get('amenity') in ('school', 'college') or t.get('landuse') == 'education')]
    schools.sort(key=lambda s: (not s[2].contains(p0), s[2].distance(p0)))
    sid = schools[0][0]
    # re-centre on the campus
    cen_local = schools[0][2].centroid
    lat_c, lon_c = o.latlon(cen_local.x, cen_local.y)
    o.set_origin(lat_c, lon_c)
    feats = list(o.features())
    campus = next(g for k, i, t, g in feats if i == sid)
    if campus.geom_type == 'MultiPolygon':
        campus = max(campus.geoms, key=lambda q: q.area)
    cen = campus.centroid
    rad = max(math.hypot(x - cen.x, y - cen.y) for x, y in campus.exterior.coords)
    inside = campus.buffer(3)
    R_city = rad + 130
    clip = Point(cen.x, cen.y).buffer(R_city + 30)
    ov = overrides or {}
    drop = set(ov.get('drop', []))

    named, unnamed, city, tracks, pitches, greens, forests, water, rows = [], [], [], [], [], [], [], [], []
    for k, i, t, g in feats:
        if i in drop: continue
        if k == 'area' and t.get('building') and t.get('building') not in ('roof',):
            c = g.centroid
            if inside.contains(c):
                nm = (ov.get('names', {}).get(i) or t.get('name') or '').strip()
                (named if nm else unnamed).append((i, t, g, nm))
            elif clip.contains(c):
                city.append((t, g))
        elif k == 'area' and t.get('leisure') == 'track' or (k == 'area' and t.get('leisure') == 'pitch' and t.get('sport') in ('athletics', 'running')):
            if inside.contains(g.centroid): tracks.append(g)
        elif k == 'area' and t.get('leisure') == 'pitch':
            if inside.contains(g.centroid): pitches.append((t, g))
        elif k == 'area' and (t.get('leisure') in ('park', 'garden') or t.get('landuse') in ('grass', 'recreation_ground', 'village_green', 'meadow') or (t.get('leisure') == 'playground' and t.get('surface') == 'grass')):
            if clip.intersects(g): greens.append((t, g.intersection(clip)))
        elif k == 'area' and (t.get('natural') == 'wood' or t.get('landuse') in ('forest', 'orchard')):
            if clip.intersects(g): forests.append(g.intersection(clip))
        elif k == 'area' and (t.get('natural') == 'water' or t.get('water') or t.get('leisure') == 'swimming_pool'):
            if clip.intersects(g): water.append(('pool' if t.get('leisure') == 'swimming_pool' else 'pond', g.intersection(clip)))
        elif k == 'node' and t.get('natural') == 'tree':
            if clip.contains(g): rows.append({'step': 3.0, 'pts': [W((g.x, g.y)), W((g.x, g.y))]})
        elif k == 'line' and t.get('natural') == 'tree_row':
            gg = g.intersection(clip)
            if not gg.is_empty and gg.geom_type == 'LineString': rows.append({'step': 2.6, 'pts': [W(p) for p in gg.coords]})

    n_emap = 0
    if use_emap:
        from emap import footprints
        have = unary_union([g for _, _, g, _ in named + unnamed]) if (named or unnamed) else None
        for g in footprints(o, campus.buffer(2)):
            if have is not None:
                g = g.difference(have.buffer(1.5)).buffer(-0.8).buffer(0.8)   # keep only what OSM does not already cover
            for piece in getattr(g, 'geoms', [g]):
                if piece.geom_type != 'Polygon' or piece.area < 40: continue
                if piece.area / max(1, piece.minimum_rotated_rectangle.area) < 0.45 and piece.area < 150: continue   # slivers
                unnamed.append(('emap', {}, piece, '')); n_emap += 1
        for pts, f in ov.get('extra_polys', []):
            unnamed.append(('manual', {'building:levels': str(f)}, Polygon(pts), ''))
    # ---- buildings
    B = []
    first = True
    by_name = {}
    for i, t, g, nm in named:
        by_name.setdefault(nm, []).append((i, t, g))
    extra = ov.get('meta', {})
    for nm, items in by_name.items():
        m = extra.get(nm, {})
        parts = []
        for i, t, g in items:
            for poly in getattr(g, 'geoms', [g]):
                f = m.get('f') or levels(t, poly.area, nm)
                parts.append({'p': ring(poly), 'f': f, 'rect': mrr(poly), '_poly': poly})
        f0 = max(p['f'] for p in parts)
        disp = m.get('name', nm)
        b = {'id': f'h{code}_{len(B)}', 'code': m.get('code', code_of(disp)), 'name': disp, 'zone': m.get('zone', zone_of(disp)), 'f': f0,
             'roof': m.get('roof', 'flat'), 'wall': m.get('wall', '#e4ddd0'),
             'desc': m.get('desc', f'{disp}，地上約 {f0} 層。' if f0 > 1 else f'{disp}。'),
             'where': where(unary_union([p['_poly'] for p in parts]).centroid, cen, rad)}
        if m.get('roofc'): b['roofc'] = m['roofc']
        if m.get('stats'): b['stats'] = m['stats']
        det = []
        for p in parts:
            poly = p.pop('_poly')
            if poly.area / max(1, poly.minimum_rotated_rectangle.area) > 0.85 and b['roof'] == 'flat':
                det += floor_bands(p['rect'], p['f'], m.get('band', '#f5f3ee'))
        det += m.get('det', [])
        if det: b['det'] = det
        b['parts'] = parts
        B.append(b)
    # anything without a name in OSM is grouped into one entry so the label layer stays readable
    small = [(t, g) for i, t, g, nm in unnamed]
    if small:
        parts = []
        for t, g in small:
            for poly in getattr(g, 'geoms', [g]):
                parts.append({'p': ring(poly), 'f': levels(t, poly.area, ''), 'rect': mrr(poly)})
        B.append({'id': f'h{code}_other', 'code': '校舍', 'name': '其他校舍', 'zone': 'academic', 'f': max(p['f'] for p in parts), 'roof': 'flat', 'wall': '#e4ddd0',
                  'desc': ov.get('other_desc', 'OpenStreetMap 上尚未標註名稱的校內建築，樓層依建築規模推估；名稱待補。'),
                  'where': '校園各處', 'parts': parts})
    # tracks: keep the outer ring of overlapping track polygons
    tracks.sort(key=lambda g: -g.area)
    kept = []
    for g in tracks:
        if any(k.buffer(2).contains(g.centroid) for k in kept): continue
        kept.append(g)
    for n, g in enumerate(kept):
        B.append({'id': f'h{code}_track{n}', 'code': '操場', 'name': '操場', 'zone': 'sports', 'f': 0, 'roof': 'flat', 'wall': '#d9dbdc', 'kind': 'track',
                  'parts': [{'p': ring(g), 'rect': mrr(g), 'f': 0}], 'desc': ov.get('track_desc', '校內田徑場。'), 'where': where(g.centroid, cen, rad)})
    B += ov.get('add', [])
    if intro and B:
        B[0]['desc'] = intro if B[0]['desc'].endswith('層。') is False else B[0]['desc'].rstrip('。') + '。' + intro

    P = []
    for t, g in pitches:
        sp = (t.get('sport') or '').split(';')[0]
        if any(k.buffer(1).contains(g.centroid) for k in kept) and sp in ('soccer',): continue
        P.append({'rect': mrr(g), 's': SPORT.get(sp, 'ball')})
    G = []
    for t, g in greens:
        for poly in getattr(g, 'geoms', [g]):
            if poly.geom_type == 'Polygon' and poly.area > 30:
                G.append({'k': 'park' if t.get('leisure') == 'park' else 'lawn', 'poly': ring(poly, 0.6)})
    F = []
    for g in forests:
        for poly in getattr(g, 'geoms', [g]):
            if poly.geom_type == 'Polygon' and poly.area > 40:
                F.append({'n': max(3, min(160, int(poly.area / 45))), 'poly': ring(poly, 0.8)})
    Wt = []
    for kk, g in water:
        for poly in getattr(g, 'geoms', [g]):
            if poly.geom_type == 'Polygon' and poly.area > 8:
                Wt.append({'k': kk, 'poly': ring(poly, 0.4)})
    C = []
    for t, g in city:
        for poly in getattr(g, 'geoms', [g]):
            if poly.area < 12: continue
            nm = t.get('name') or ''
            C.append({'p': ring(poly, 0.5), 'f': levels(t, poly.area, nm) if (t.get('building:levels') or t.get('height')) else (2 if poly.area < 120 else 3 if poly.area < 600 else 4)})

    # ---- roads
    R, labels = [], {}
    for k, i, t, g in feats:
        hw = t.get('highway')
        if k != 'line' or not hw or not clip.intersects(g): continue
        if hw in ('motorway', 'trunk', 'primary'): kk, w = 'arterial', 8
        elif hw in ('secondary',): kk, w = 'arterial', 6.5
        elif hw in ('tertiary', 'residential', 'unclassified', 'living_street'): kk, w = 'road', 3
        elif hw == 'service': kk, w = 'road', 2
        elif hw in ('footway', 'path', 'cycleway', 'steps'): kk, w = 'path', 1
        elif hw == 'pedestrian': kk, w = 'ped', 3
        elif hw == 'track': continue
        else: continue
        gg = g.intersection(clip)
        for seg in getattr(gg, 'geoms', [gg]):
            if seg.geom_type != 'LineString' or seg.length < 4: continue
            r = {'k': kk, 'w': w, 'pts': [W(p) for p in seg.simplify(0.5).coords]}
            nm = t.get('name')
            if nm and kk in ('road', 'arterial'):
                r['name'] = nm
                if seg.length > labels.get(nm, (0,))[0]:
                    mid = seg.interpolate(0.5, normalized=True)
                    labels[nm] = (seg.length, W((mid.x, mid.y)), 'arterial' if kk == 'arterial' else 'campus')
            R.append(r)
    RL = [{'t': nm, 'p': v[1], 'k': v[2]} for nm, v in sorted(labels.items(), key=lambda kv: -kv[1][0])[:8]]

    outline = ring(campus, 0.6)
    radw = rad / U
    maxR = int(max(240, radw * 2.4))
    cams = {'aerial_full': {'t': [0, 0, 0], 'r': R1(maxR * 0.9), 'phi': 0.86, 'th': 0.0},
            'low': {'t': [0, 4, 0], 'r': R1(maxR * 0.52), 'phi': 1.02, 'th': -0.7},
            'side': {'t': [0, 4, 0], 'r': R1(maxR * 0.52), 'phi': 1.0, 'th': 0.9}}
    cams.update(ov.get('cams', {}))
    labels_c = {'aerial_full': '全景', 'low': '近看', 'side': '側面'}
    labels_c.update(ov.get('cam_labels', {}))
    data = {'id': f'h{code}', 'unit': 3, 'buildings': B, 'context': [], 'city': C, 'outline': outline, 'outlines_extra': [],
            'water': Wt, 'greens': G, 'forests': F, 'pitches': P, 'roads': R, 'palms': [], 'rows': rows, 'road_labels': RL,
            'cams': cams, 'cam_labels': labels_c}
    tune = {'maxR': maxR, 'fog': round(0.5 / maxR, 5), 'tileRoof': '#59606a', 'detail': True}
    return data, tune, (lat_c, lon_c), {'named': len(by_name), 'unnamed': len(unnamed), 'tracks': len(kept), 'pitches': len(P), 'city': len(C), 'emap': n_emap, 'shift': (cen_local.x, cen_local.y)}
