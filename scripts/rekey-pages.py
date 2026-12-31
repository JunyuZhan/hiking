#!/usr/bin/env python3
"""修 slug 撞车：29 条线路与别的线路共用 slug（崂山 7 条、峨眉山 2 条、九华山 2 条…），
导致它们在前端 fallback 到别人的路书（崂山五顶四瀑 49 km 显示 15.5 km 的八仙墩路书）、
共用同一个 POI 文件、URL 里 slug 也不唯一。

做法：
  1. catalog 的 slug 一律改成轨迹文件名基名（唯一），另存 `page` = 它对应的源站线路页 slug；
  2. guides.json 的键从「源站页 slug」改成「该页真正对应的那条轨迹的基名」（按页上「全长」对里程取最近）；
  3. 路由用 page 找页（默认等于基名）。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
guides = json.load(open(os.path.join(ROOT, 'data', 'guides.json')))

by_slug = {}
for c in cat:
    by_slug.setdefault(c.get('page') or c['slug'], []).append(c)
bases_now = {c['file'][:-5] for c in cat}

km_re = re.compile(r'([0-9]+(?:\.[0-9]+)?)\s*公里')
new_guides = {}
report = []
for s, g in guides.items():
    cands = by_slug.get(s) or ([c for c in cat if c['file'][:-5] == s] if s in bases_now else [])
    if not cands:
        print('   !! no owner for', s)
        continue
    m = km_re.search(g.get('len', '') or '')
    km = float(m.group(1)) if m else None
    if len(cands) == 1:
        owner = cands[0]
    elif cands:
        def score(c):
            return abs(c['dist'] / 1000 - km) if km else (0 if c['file'][:-5] == s else 1)
        owner = min(cands, key=score)
    else:
        continue
    base = owner['file'][:-5]
    new_guides[base] = g
    report.append((s, base, round(owner['dist'] / 1000, 1), km, owner['name']))

orphan = [c['file'] for c in cat if c['file'][:-5] not in new_guides]
for c in cat:
    b = c['file'][:-5]
    if c['slug'] != b:
        c['page'] = c['slug']
    c['slug'] = b
    pp = os.path.join(ROOT, 'data', 'poi', b + '.json')
    c['poi'] = len(json.load(open(pp))) if os.path.exists(pp) else 0

json.dump(cat, open(os.path.join(ROOT, 'data', 'catalog.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(new_guides, open(os.path.join(ROOT, 'data', 'guides.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('remapped', len(report), 'routes without guide', len(orphan))
for s, b, d, km, n in report:
    if km and abs(d - km) > 2:
        print('   check', s, '->', b, d, 'vs page', km, n)
print('no guide:', orphan)
