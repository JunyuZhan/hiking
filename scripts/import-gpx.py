#!/usr/bin/env python3
"""把 GPX 转成站点用的 trail json + 统计（不动 catalog，catalog 由 enrich-catalog.py 另外算 prov/level）。

用法: python3 scripts/import-gpx.py <in.gpx> <out-slug> --name 中文名 --name-en English --source "来源说明"
"""
import argparse, json, math, os, sys, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = {'g': 'http://www.topografix.com/GPX/1/1'}

def hav(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))

def parse(path):
    root = ET.parse(path).getroot()
    pts = []
    for trk in root.findall('g:trk', NS) or root.findall('trk'):
        for seg in trk.findall('g:trkseg', NS) or trk.findall('trkseg'):
            for pt in seg.findall('g:trkpt', NS) or seg.findall('trkpt'):
                ele = pt.find('g:ele', NS)
                if ele is None:
                    ele = pt.find('ele')
                pts.append((float(pt.attrib['lon']), float(pt.attrib['lat']), float(ele.text) if ele is not None and ele.text else None))
    wpts = []
    for w in root.findall('g:wpt', NS) or root.findall('wpt'):
        nm = w.find('g:name', NS)
        if nm is None:
            nm = w.find('name')
        el = w.find('g:ele', NS)
        if el is None:
            el = w.find('ele')
        wpts.append({'name': (nm.text or '').strip() if nm is not None else '', 'lng': float(w.attrib['lon']), 'lat': float(w.attrib['lat']),
                     'ele': float(el.text) if el is not None and el.text else None})
    return pts, wpts

def resample(km_cum, eles, n, total_km):
    out = []
    j = 0
    for i in range(n):
        t = total_km * i / (n - 1)
        while j < len(km_cum) - 2 and km_cum[j + 1] < t:
            j += 1
        k0, k1 = km_cum[j], km_cum[j + 1]
        e0, e1 = eles[j], eles[j + 1]
        f = 0 if k1 == k0 else (t - k0) / (k1 - k0)
        out.append(round(e0 + (e1 - e0) * f, 1))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('gpx')
    ap.add_argument('slug')
    ap.add_argument('--name', required=True)
    ap.add_argument('--name-en', default='')
    ap.add_argument('--source', default='')
    ap.add_argument('--n', type=int, default=400)
    a = ap.parse_args()

    pts, wpts = parse(a.gpx)
    pts = [p for p in pts if p[2] is not None]
    if len(pts) < 10:
        sys.exit('too few points: %d' % len(pts))
    km = [0.0]
    for i in range(1, len(pts)):
        km.append(km[-1] + hav(pts[i - 1][1], pts[i - 1][0], pts[i][1], pts[i][0]) / 1000)
    eles = [p[2] for p in pts]
    total = km[-1]
    # 平滑掉 GPS 噪声后的累计爬升
    sm = []
    for i in range(len(eles)):
        w = eles[max(0, i - 3): i + 4]
        sm.append(sum(w) / len(w))
    gain = sum(max(0.0, sm[i] - sm[i - 1]) for i in range(1, len(sm)))
    feat = {
        'type': 'Feature',
        'properties': {
            'name': a.name, 'nameEn': a.name_en, 'source': a.source,
            's': [pts[0][0], pts[0][1]], 'e': [pts[-1][0], pts[-1][1]],
            'ele': resample(km, eles, a.n, total),
            'dist': int(round(total * 1000)),
            'eleMin': int(round(min(eles))), 'eleMax': int(round(max(eles))), 'eleGain': int(round(gain)),
        },
        'geometry': {'type': 'MultiLineString', 'coordinates': [[[p[0], p[1]] for p in pts]]},
    }
    out = os.path.join(ROOT, 'data', 'trails', a.slug + '.json')
    json.dump(feat, open(out, 'w'), separators=(',', ':'))
    print(json.dumps({'slug': a.slug, 'points': len(pts), 'km': round(total, 1), 'gain': int(gain), 'min': feat['properties']['eleMin'], 'max': feat['properties']['eleMax'], 'wpts': len(wpts), 'bytes': os.path.getsize(out)}, ensure_ascii=False))

    if wpts:
        json.dump(wpts, open('/tmp/wpts-%s.json' % a.slug, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
