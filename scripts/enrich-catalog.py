#!/usr/bin/env python3
"""给 catalog.json 补两列：prov（省份，按轨迹点落在哪个省）和 level（难度 1-5）。
省份边界用阿里 DataV 的全国省界（100000_full.json），保存为 data/geo/provinces.json。
"""
import json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo', 'provinces.json')
SRC = 'https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json'

SHORT = {
    '内蒙古自治区': '内蒙古', '广西壮族自治区': '广西', '西藏自治区': '西藏',
    '宁夏回族自治区': '宁夏', '新疆维吾尔自治区': '新疆',
    '香港特别行政区': '香港', '澳门特别行政区': '澳门',
}

OVERRIDE = {'abc-trek.json': '尼泊尔', 'maclehose-trail.json': '香港'}

def short(name):
    if name in SHORT:
        return SHORT[name]
    for suf in ('省', '市'):
        if name.endswith(suf):
            return name[:-1]
    return name

def load_geo():
    os.makedirs(os.path.dirname(GEO), exist_ok=True)
    if not os.path.exists(GEO):
        req = urllib.request.Request(SRC, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=60).read()
        open(GEO, 'wb').write(data)
    return json.load(open(GEO))

def rings_of(feat):
    g = feat['geometry']
    if g['type'] == 'Polygon':
        return [g['coordinates']]
    if g['type'] == 'MultiPolygon':
        return g['coordinates']
    return []

def in_ring(lng, lat, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (lng < (xj - xi) * (lat - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        j = i
    return inside

def in_poly(lng, lat, poly):
    if not in_ring(lng, lat, poly[0]):
        return False
    for hole in poly[1:]:
        if in_ring(lng, lat, hole):
            return False
    return True

def which_prov(lng, lat, provs):
    for name, polys in provs:
        for poly in polys:
            if in_poly(lng, lat, poly):
                return name
    return None

def level_of(km, gain, elemax):
    s = km / 18 + gain / 900 + (0.8 if elemax >= 4500 else 0)
    if s < 1.5: return 1
    if s < 3: return 2
    if s < 5: return 3
    if s < 8.5: return 4
    return 5

def main():
    geo = load_geo()
    provs = [(short(f['properties']['name']), rings_of(f)) for f in geo['features']]
    cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
    missing = []
    for c in cat:
        gj = json.load(open(os.path.join(ROOT, 'data', 'trails', c['file'])))
        geom = gj['geometry']
        lines = geom['coordinates'] if geom['type'] == 'MultiLineString' else [geom['coordinates']]
        pts = [p for l in lines for p in l]
        # 取若干采样点投票
        step = max(1, len(pts) // 12)
        votes = {}
        for p in pts[::step] + [pts[0], pts[-1]]:
            pr = which_prov(p[0], p[1], provs)
            if pr:
                votes[pr] = votes.get(pr, 0) + 1
        if c['file'] in OVERRIDE:
            c['prov'] = OVERRIDE[c['file']]
        elif c['file'] == 'shishapangma.json':
            c['prov'] = '西藏'  # 边境线上，省界多边形判不进去
        elif votes:
            c['prov'] = max(votes, key=votes.get)
        else:
            c['prov'] = None
            missing.append(c['file'])
        km = (c['dist'] or 0) / 1000
        c['level'] = level_of(km, c.get('gain') or 0, c.get('eleMax') or 0)
        if not c.get('nameEn'):
            # 源站没给英文名的用 slug 拼一个（Gongga Loop / Yubeng Village…），别留空
            c['nameEn'] = ' '.join(w.capitalize() for w in c['slug'].split('-'))
    json.dump(cat, open(os.path.join(ROOT, 'data', 'catalog.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('prov missing:', missing)
    print(Counter(c['prov'] for c in cat).most_common())
    print('level:', Counter(c['level'] for c in cat).most_common())

if __name__ == '__main__':
    main()
