#!/usr/bin/env python3
"""用轨迹几何重算里程，写回 data/trails/*.json 的 properties.dist 与 data/catalog.json 的 dist。

源站 dist 有几条与折线长度差 0.4—1.2 km（qianhu-mountain 差 10%），
而页面的「逐日里程 / 海拔剖面」都是按折线算的，所以统一用折线长度，避免同一个页面两套里程。
"""
import json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def hav(a, b):
    R = 6371000
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def length(geom):
    lines = geom['coordinates'] if geom['type'] == 'MultiLineString' else [geom['coordinates']]
    return sum(hav(l[i - 1], l[i]) for l in lines for i in range(1, len(l)))


if __name__ == '__main__':
    cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
    changed = []
    for c in cat:
        p = os.path.join(ROOT, 'data', 'trails', c['file'])
        g = json.load(open(p))
        geo = round(length(g['geometry']))
        if abs(geo - (c['dist'] or 0)) > 200:
            changed.append((c['slug'], c['dist'], geo))
            c['dist'] = geo
            g['properties']['dist'] = geo
            json.dump(g, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(cat, open(os.path.join(ROOT, 'data', 'catalog.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print('changed', len(changed))
    for x in changed:
        print('  ', x)
