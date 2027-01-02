#!/usr/bin/env python3
"""数据自检：跑一遍看哪些线路的数据还自相矛盾。
   python3 scripts/audit.py
   只报不一致，不改文件。"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
cat = json.load(open(os.path.join(D, 'catalog.json')))
G = json.load(open(os.path.join(D, 'guides.json')))
hand = {'abc-trek', 'maclehose-trail'}          # index.html 里手写的 4 条（另两条他念他翁在 guides.json 里也有）
errs, warn = [], []

base = {c['file'][:-5]: c for c in cat}
if len(base) != len(cat): errs.append('catalog 有重复 file')
if len({c['slug'] for c in cat}) != len(cat): errs.append('slug 不唯一')

for k, c in base.items():
    tf = os.path.join(D, 'trails', c['file'])
    if not os.path.exists(tf): errs.append(f'{k}: 轨迹文件不存在'); continue
    gj = json.load(open(tf)); p = gj['properties']
    # 目录与轨迹自身的数字
    if abs(p['dist'] - c['dist']) > 1: errs.append(f'{k}: catalog.dist {c["dist"]} != trail.dist {p["dist"]}')
    if abs(p['eleGain'] - c['gain']) > 2: errs.append(f'{k}: gain {c["gain"]} != trail {p["eleGain"]}')
    if abs(p['eleMax'] - c['eleMax']) > 1: errs.append(f'{k}: eleMax {c["eleMax"]} != trail {p["eleMax"]}')
    # 强度公式
    s = c['dist']/1000/18 + c['gain']/900 + (0.8 if c['eleMax'] >= 4500 else 0)
    lv = 5 if s >= 8.5 else 4 if s >= 5 else 3 if s >= 3 else 2 if s >= 1.5 else 1
    if c['level'] != lv: errs.append(f'{k}: level {c["level"]} != 公式 {lv}')
    # POI
    pf = os.path.join(D, 'poi', k + '.json')
    if c.get('poi'):
        if not os.path.exists(pf): errs.append(f'{k}: catalog.poi={c["poi"]} 但没有文件')
        else:
            poi = json.load(open(pf))
            if len(poi) != c['poi']: errs.append(f'{k}: poi 计数 {c["poi"]} != 文件 {len(poi)}')
            names = [x['name'] for x in poi]
            dup = {n for n in names if names.count(n) > 1}
            if dup: warn.append(f'{k}: 同名 POI {sorted(dup)}')
    elif os.path.exists(pf): warn.append(f'{k}: 有 POI 文件但 catalog.poi=0')

    # 路书
    if k in hand: continue
    g = G.get(k)
    if not g: errs.append(f'{k}: 没有路书'); continue
    if not g.get('i'): errs.append(f'{k}: 路书没有简介')
    if not g.get('tr'): errs.append(f'{k}: 路书没有「怎么到起点」')
    if not g.get('risk'): errs.append(f'{k}: 路书没有「难度、风险与合规」')
    if not g.get('se'): errs.append(f'{k}: 路书没有最佳季节')
    # 页上全长 vs 目录里程（>12% 必须有 note 解释）
    m = re.search(r'(\d+(?:\.\d+)?)\s*公里', g.get('len') or '')
    if m:
        x = float(m.group(1)); d = c['dist']/1000
        if abs(x - d)/d > 0.12 and not g.get('note'):
            errs.append(f'{k}: 路书全长 {x} vs 轨迹 {d:.1f}，没有 note 解释')
    # 最大里程段 vs 天数
    if g.get('de', 1) <= 1 and c['dist']/1000 > 42: errs.append(f'{k}: {c["dist"]/1000:.1f} km 但 de=1')
    # 分段里程和
    segs = g.get('sg') or []
    tot = 0; ok = True
    for s3 in segs:
        mm = re.findall(r'(\d+(?:\.\d+)?)\s*[—–\-~]\s*(\d+(?:\.\d+)?)\s*公里', s3[1] or '')
        if mm: tot = max(tot, float(mm[0][1]))
        else: ok = False
    if segs and ok and tot and abs(tot - c['dist']/1000) / (c['dist']/1000) > 0.15:
        warn.append(f'{k}: 分段最后一公里 {tot} vs 里程 {c["dist"]/1000:.1f}')
    # 天数 × 合理日里程
    de = g.get('de') or 0
    if de and c['dist']/1000/de > 40: warn.append(f'{k}: {c["dist"]/1000:.0f} km / {de} 天 = 每天 {c["dist"]/1000/de:.0f} km')

extra = [k for k in G if k not in base]
if extra: errs.append(f'guides.json 有 catalog 里没有的键: {extra[:5]}')
bad_test = [k for k in G if not G[k].get('sg') and not G[k].get('len')]
if bad_test: warn.append(f'没有 len 的路书: {bad_test[:5]}')

print(f'线路 {len(cat)} · 路书 {len(G)} · 错误 {len(errs)} · 提醒 {len(warn)}')
for e in errs: print('  ERR ', e)
for w in warn[:40]: print('  warn', w)
if len(warn) > 40: print(f'  … 还有 {len(warn)-40} 条提醒')

sys.exit(1 if errs else 0)
