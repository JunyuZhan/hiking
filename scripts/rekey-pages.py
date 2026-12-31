#!/usr/bin/env python3
"""把 guides.json 的键从「源站页 slug」换成「轨迹文件名基名」，并处理多走法页面的拆分。

背景：源站有的页只讲一条线（115 页里 99 页），有的一页讲同一片山的几种走法
（崂山 7 条、峨眉山 2 条、九华山 2 条…共 16 页 37 条），每条走法在页里各有自己的
速览（全长/耗时/难度）和分段。catalog 里一条轨迹一个文件，用 `page` 记它属于哪一页；
这里按「页上写的全长 / 走法名」把每条走法对到最合适的那条轨迹。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
guides = json.load(open(os.path.join(ROOT, 'data', 'guides.json')))

by_page = {}
for c in cat:
    by_page.setdefault(c.get('page') or c['slug'], []).append(c)

km_re = re.compile(r'([0-9]+(?:\.[0-9]+)?)\s*公里')
new_guides, report, missing = {}, [], []


def pick(variant, cands):
    """在候选轨迹里挑最像这条走法的一条"""
    vn = (variant.get('vn') or '').strip()
    m = km_re.search(variant.get('len', '') or '')
    km = float(m.group(1)) if m else None

    def score(c):
        nm = c['name'] or ''
        if vn and (vn in nm or nm.endswith(vn)):
            return 0.0
        if len(cands) == 1:
            return 0.0
        if km is None:
            return 999.0
        return abs(c['dist'] / 1000 - km)
    return min(cands, key=score)


for s, g in guides.items():
    cands = by_page.get(s)
    if not cands:
        missing.append(s)
        continue
    variants = g.get('variants')
    if variants:
        base_page = {k: v for k, v in g.items() if k != 'variants'}
        used = set()
        for v in variants:
            pool = [c for c in cands if c['file'] not in used]
            if not pool:
                break
            owner = pick(v, pool)
            used.add(owner['file'])
            rec = dict(base_page)
            rec.update(v)
            new_guides[owner['file'][:-5]] = rec
            report.append((s, owner['file'][:-5], v.get('vn'), round(owner['dist'] / 1000, 1)))
    else:
        owner = pick(g, cands)
        new_guides[owner['file'][:-5]] = g
        report.append((s, owner['file'][:-5], None, round(owner['dist'] / 1000, 1)))

for c in cat:
    b = c['file'][:-5]
    if c['slug'] != b:
        c['page'] = c['slug']
    c['slug'] = b
    pp = os.path.join(ROOT, 'data', 'poi', b + '.json')
    c['poi'] = len(json.load(open(pp))) if os.path.exists(pp) else 0

json.dump(cat, open(os.path.join(ROOT, 'data', 'catalog.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(new_guides, open(os.path.join(ROOT, 'data', 'guides.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
orphan = [c['file'] for c in cat if c['file'][:-5] not in new_guides]
print('guides', len(new_guides), 'orphan(no guide)', len(orphan), orphan)
print('no owner for pages', missing)
for r in report:
    if r[2]:
        print('   var', r)
