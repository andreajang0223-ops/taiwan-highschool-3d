"""Load an OSM API /map XML dump into shapely geometries in local metres around a lat/lon origin."""
import math
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union, polygonize, linemerge


class OSM:
    def __init__(self, path):
        root = ET.parse(path).getroot()
        self.nodes, self.ways, self.rels = {}, {}, {}
        for n in root.iter('node'):
            self.nodes[n.get('id')] = (float(n.get('lat')), float(n.get('lon')), {t.get('k'): t.get('v') for t in n.findall('tag')})
        for w in root.iter('way'):
            self.ways[w.get('id')] = ([nd.get('ref') for nd in w.findall('nd')], {t.get('k'): t.get('v') for t in w.findall('tag')})
        for r in root.iter('relation'):
            self.rels[r.get('id')] = ([(m.get('type'), m.get('ref'), m.get('role')) for m in r.findall('member')],
                                      {t.get('k'): t.get('v') for t in r.findall('tag')})

    def set_origin(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = 111320.0 * math.cos(math.radians(lat0))
        self.ky = 110574.0

    def xy(self, lat, lon):
        """local metres: x east, y south (so it maps straight to the engine's z axis)"""
        return ((lon - self.lon0) * self.kx, -(lat - self.lat0) * self.ky)

    def latlon(self, x, y):
        return (self.lat0 - y / self.ky, self.lon0 + x / self.kx)

    def way_pts(self, wid):
        refs, _ = self.ways[wid]
        pts = [self.nodes[r] for r in refs if r in self.nodes]
        return [self.xy(p[0], p[1]) for p in pts]

    def features(self):
        """yield (kind, id, tags, geometry) for closed ways, multipolygon relations, open ways and tagged nodes"""
        used_in_mp = set()
        for rid, (mem, tags) in self.rels.items():
            if tags.get('type') not in ('multipolygon', 'boundary'):
                continue
            outers, inners = [], []
            for typ, ref, role in mem:
                if typ == 'way' and ref in self.ways:
                    pts = self.way_pts(ref)
                    if len(pts) >= 2:
                        (inners if role == 'inner' else outers).append(LineString(pts))
                    used_in_mp.add(ref)
            try:
                op = list(polygonize(unary_union(outers)))
                ip = list(polygonize(unary_union(inners))) if inners else []
                if not op:
                    continue
                g = unary_union(op)
                if ip:
                    g = g.difference(unary_union(ip))
                if not g.is_empty:
                    yield ('area', 'r' + rid, tags, g)
            except Exception:
                pass
        for wid, (refs, tags) in self.ways.items():
            pts = self.way_pts(wid)
            if len(pts) < 2:
                continue
            closed = len(refs) > 3 and refs[0] == refs[-1]
            area_like = closed and not (tags.get('highway') and tags.get('area') != 'yes') and tags.get('barrier') is None
            if area_like:
                try:
                    g = Polygon(pts).buffer(0)
                    if not g.is_empty and g.area > 1:
                        yield ('area', 'w' + wid, tags, g)
                        continue
                except Exception:
                    pass
            yield ('line', 'w' + wid, tags, LineString(pts))
        for nid, (lat, lon, tags) in self.nodes.items():
            if tags:
                yield ('node', 'n' + nid, tags, Point(self.xy(lat, lon)))
