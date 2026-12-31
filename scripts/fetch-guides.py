import json, os, sys, time, urllib.request, concurrent.futures as cf

ROOT = '/root/workspace/hiking-3d'
OUT = '/tmp/hic'
os.makedirs(OUT, exist_ok=True)
slugs = sorted({c['slug'] for c in json.load(open(ROOT + '/data/catalog.json'))})
skip = {'abc-trek', 'maclehose-trail'}
slugs = [s for s in slugs if s not in skip]


def fetch(slug):
    p = os.path.join(OUT, slug + '.html')
    if os.path.exists(p) and os.path.getsize(p) > 20000:
        return slug, 'cached'
    url = 'https://hikinginchina.com/zh/trails/' + slug
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(req, timeout=30).read()
            open(p, 'wb').write(data)
            return slug, len(data)
        except Exception as e:
            time.sleep(1.5 * (attempt + 1))
    return slug, 'FAIL'


if __name__ == '__main__':
    ok = 0
    fails = []
    with cf.ThreadPoolExecutor(4) as ex:
        for slug, r in ex.map(fetch, slugs):
            if isinstance(r, int):
                ok += 1
            elif r == 'FAIL':
                fails.append(slug)
    print('done', ok, 'of', len(slugs), 'fails', fails)
