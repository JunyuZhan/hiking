#!/usr/bin/env python3
"""同页多走法的线路共用一份 POI：源站 POI 是按线路页抓的，存在 page slug 名下。
这些走法轨迹各自的 POI 文件缺失，就把页级 POI 复制过来（前端会按轨迹 900 m 过滤，
不在轨迹旁的会退取最近 6 个并标「离轨迹约 x km」）。"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'poi')
cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
n = 0
for c in cat:
    base = c['file'][:-5]
    dst = os.path.join(P, base + '.json')
    if os.path.exists(dst):
        continue
    pg = c.get('page')
    if not pg:
        continue
    src = os.path.join(P, pg + '.json')
    if not os.path.exists(src):
        continue
    shutil.copyfile(src, dst)
    c['poi'] = len(json.load(open(dst)))
    n += 1
    print('copy', pg, '->', base, c['poi'])
json.dump(cat, open(os.path.join(ROOT, 'data', 'catalog.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('copied', n)
