#!/usr/bin/env python3
"""为每条线路生成卫星封面图：取 Esri World Imagery 瓦片拼接，叠加轨迹线。
输出 data/covers/<file base>.jpg (480x270, JPEG)
"""
import json, math, os, sys, time, io, concurrent.futures as cf
from PIL import Image, ImageDraw
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'covers')
W, H = 480, 270
TILE = 256
UA = {'User-Agent': 'Mozilla/5.0 (compatible; shanjing-cover-builder/1.0)'}
TILE_URL = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'

def merc(lat, lon):
    x = (lon + 180) / 360
    s = math.sin(math.radians(lat))
    s = max(-0.9999, min(0.9999, s))
    y = 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)
    return x, y

def fetch(z, x, y, tries=4):
    url = TILE_URL.format(z=z, x=x, y=y)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return Image.open(io.BytesIO(r.read())).convert('RGB')
        except Exception as e:
            last = e
            time.sleep(0.6 * (i + 1))
    raise RuntimeError(f'tile {z}/{x}/{y}: {last}')

def lin(a, b, c, d):
    return (a + (b - a) * d, c + (d * (b - a) and 0)) if False else None

def make(entry):
    base = entry['file'].replace('.json', '')
    dest = os.path.join(OUT, base + '.jpg')
    if os.path.exists(dest) and os.path.getsize(dest) > 3000:
        return base, 'skip'
    gj = json.load(open(os.path.join(ROOT, 'data', 'trails', entry['file'])))
    geom = gj['geometry']
    lines = geom['coordinates'] if geom['type'] == 'MultiLineString' else [geom['coordinates']]
    pts = [p for l in lines for p in l]
    xs = [merc(p[1], p[0])[0] for p in pts]
    ys = [merc(p[1], p[0])[1] for p in pts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)

    # 选 zoom：让 bbox 落在 84% * 76% 的画面里
    z = 16
    for zz in range(16, 4, -1):
        span = TILE * (2 ** zz)
        if (maxx - minx) * span <= W * 0.84 and (maxy - miny) * span <= H * 0.74:
            z = zz
            break
    else:
        z = 5
    span = TILE * (2 ** z)
    # 让 bbox 居中，并加一点上下留白（地形有起伏）
    cx = (minx + maxx) / 2
    cy = (miny + maxy) / 2

    x0 = cx * span - W / 2
    y0 = cy * span - H / 2
    tx0, ty0 = int(x0 // TILE), int(y0 // TILE)
    tx1, ty1 = int((x0 + W) // TILE), int((y0 + H) // TILE)
    canvas = Image.new('RGB', ((tx1 - tx0 + 1) * TILE, (ty1 - ty0 + 1) * TILE))
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            try:
                im = fetch(z, tx % (2 ** z), ty)
            except Exception:
                im = Image.new('RGB', (TILE, TILE), (22, 28, 36))
            canvas.paste(im, ((tx - tx0) * TILE, (ty - ty0) * TILE))
    img = canvas.crop((int(x0 - tx0 * TILE), int(y0 - ty0 * TILE), int(x0 - tx0 * TILE) + W, int(y0 - ty0 * TILE) + H))

    # 轻微提亮/加对比
    from PIL import ImageEnhance
    img = ImageEnhance.Brightness(img).enhance(1.14)
    img = ImageEnhance.Color(img).enhance(1.12)
    img = ImageEnhance.Contrast(img).enhance(1.05)

    d = ImageDraw.Draw(img)
    def px(p):
        mx, my = merc(p[1], p[0])
        return (mx * span - x0, my * span - y0)
    for l in lines:
        pts_px = [px(p) for p in l]
        if len(pts_px) < 2:
            continue
        d.line(pts_px, fill=(20, 12, 0), width=4, joint='curve')
        d.line(pts_px, fill=(255, 176, 46), width=2, joint='curve')
    s = px(pts[0]); e = px(pts[-1])
    for (cx_, cy_), col in ((s, (37, 194, 110)), (e, (255, 90, 79))):
        d.ellipse([cx_ - 5, cy_ - 5, cx_ + 5, cy_ + 5], fill=col, outline=(255, 255, 255), width=2)

    img.save(dest, 'JPEG', quality=80, optimize=True)
    return base, os.path.getsize(dest)

def main():
    os.makedirs(OUT, exist_ok=True)
    cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    if only:
        cat = [c for c in cat if c['file'].replace('.json', '') in only]
    done = 0
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for base, info in ex.map(make, cat):
            done += 1
            print(f'{done}/{len(cat)} {base} {info}', flush=True)

if __name__ == '__main__':
    main()
