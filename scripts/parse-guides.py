#!/usr/bin/env python3
"""解析 /tmp/hic 下的 hikinginchina 中文线路页，生成 data/guides.json。

字段（键压缩过，省体积）：
  n  线路名   i  简介   tr 怎么到起点   se 最佳季节   du 耗时   df 难度   sf 路面
  sp 补给与住宿   pm 许可与向导   st 起点与终点   risk 难度/风险/合规段整段文字
  sg 路线分段 [[标题, 里程/海拔, 说明], ...]   de 估计天数
  variants  多走法页面（崂山 7 条、峨眉山经一线天/经万年寺…）拆出的子路书列表，
            每条有自己的 速览/分段/天数；由 scripts/rekey-pages.py 分派到对应轨迹。
"""
import json, os, re, sys
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/tmp/hic'

KEYMAP = {'路线形态': 'shape', '全长与爬升': 'len', '海拔区间': 'alt', '耗时': 'du', '难度': 'df',
          '路面': 'sf', '补给与住宿': 'sp', '营地和补给': 'sp', '营地与补给': 'sp', '补给': 'sp',
          '许可与向导': 'pm', '通行要求': 'pm', '进山手续': 'pm', '起点与终点': 'st'}


def clean(t):
    return re.sub(r'\s+', ' ', t or '').replace('•', '').strip()


def blocks_after(art, pred):
    """pred(h2_text) -> bool；返回所有匹配 h2 之后、下一个 h2 之前的兄弟节点"""
    out = []
    for h in art.find_all('h2'):
        if not pred(clean(h.get_text())):
            continue
        for sib in h.find_next_siblings():
            if sib.name == 'h2':
                break
            out.append(sib)
    return out


def segs_of(node):
    out = []
    for li in node.find_all('li'):
        t = clean(li.get_text(' '))
        if not t:
            continue
        mm = re.match(r'(.*?)[（(]([^）)]+)[）)][：:](.*)', t)
        if mm:
            out.append([clean(mm.group(1)), clean(mm.group(2)), clean(mm.group(3))[:160]])
        else:
            out.append(['', '', t[:160]])
    return out


def fact_groups(art):
    """速览区：每个走法 6 条（路线形态…起点与终点），按出现顺序分组"""
    groups, cur = [], {}
    for sib in blocks_after(art, lambda t: t == '速览'):
        blocks = sib.find_all(class_='my-5') if 'my-5' not in (sib.get('class') or []) else [sib]
        for d in blocks:
            k = d.find('dt') or d.find(class_=re.compile('font-bold|font-semibold'))
            if not k:
                continue
            key = clean(k.get_text())
            dd = d.find('dd')
            val = clean(dd.get_text(' ')) if dd else clean(d.get_text(' ')).replace(key, '', 1).strip()
            kk = KEYMAP.get(key)
            if kk and kk in cur:    # 同一个键又出现 → 下一条走法
                groups.append(cur)
                cur = {}
            if kk and val:
                cur[kk] = val
    if cur:
        groups.append(cur)
    return groups


def days_from(du):
    if not du:
        return None
    zh = {'一': 1, '两': 2, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
    nh = r'([0-9一二两三四五六七八九十]+)'
    du_zh = du
    for k, v in zh.items():
        du_zh = du_zh.replace(k, str(v))
    # 先找「徒步本身 N 天」这种更准的说法（例：希夏邦马 总行程 10—14 天，徒步本身 9 天）
    m2 = re.search(r'徒步[^0-9]{0,10}' + nh + r'(?:\s*[—\-–~～]\s*' + nh + r')?\s*天', du_zh)
    nums = [(m2.group(1), m2.group(2))] if m2 else re.findall(nh + r'(?:\s*[—\-–~～]\s*' + nh + r')?\s*天', du_zh)
    if nums:
        a = int(nums[0][0])
        b = int(nums[0][1]) if nums[0][1] else a
        return max(1, min(a, b))
    if '小时' in du or '半天' in du or '整天' in du:
        return 1
    return None



RNG = re.compile(r'\d+(?:\.\d+)?\s*[—–\-~]\s*\d+(?:\.\d+)?\s*(?:公里|km)', re.I)
ONE = re.compile(r'约?\s*\d+(?:\.\d+)?\s*(?:公里|km)', re.I)
DAY = re.compile(r'^\s*(D\s*\d+|第[一二三四五六七八九十\d]+天)')


def tidy_sg(items):
    """把误抓进「分段」的其它列表挑出来：
       - 逐日行程（D1…/第1天…）→ iters
       - 真的分段：里程是「a—b 公里」区间，或「约 x 公里」且不是用「天/小时」写的
       - 其它（看点列表、景区清单、管控公告、速览残留）→ 丢掉"""
    segs, iters = [], []
    for it in items:
        title, meta, body = (list(it) + ['', '', ''])[:3] if isinstance(it, list) else ('', '', str(it))
        if not (title or body):
            continue
        if not title and DAY.match(body):
            t = body.strip()
            head = t.split('：', 1)[0][:26] if '：' in t[:40] else t[:22]
            rest = t[len(head):].lstrip('：: ') or t
            iters.append([head, rest])
            continue
        if RNG.search(meta or '') or (ONE.search(meta or '') and not re.search(r'天|小时', meta or '')):
            segs.append([title, meta, body])
    return segs, iters


def tidy_guide(g):
    for d in [g] + g.get('variants', []):
        if not d.get('sg'):
            continue
        segs, iters = tidy_sg(d['sg'])
        if segs:
            d['sg'] = segs[:12]
        else:
            d.pop('sg', None)
        if iters:
            d['iters'] = iters[:16]


def parse(path):
    soup = BeautifulSoup(open(path, encoding='utf-8').read(), 'lxml')
    art = soup.select_one('div.prose')
    if not art:
        return None
    out = {}
    h1 = soup.find('h1')
    out['n'] = clean(h1.get_text()) if h1 else ''
    CAP = re.compile(r'配图|Wikimedia|CC BY|Unsplash|Photo:|图：')
    for el in art.find_all(['h2', 'p']):
        if el.name == 'h2':
            break
        t = clean(el.get_text())
        if el.name == 'p' and len(t) > 40 and not CAP.search(t):
            out['i'] = t
            break

    groups = fact_groups(art)
    if groups:
        out.update(groups[0])

    # 季节 / 到达 / 风险合规（页级）
    for pred, key in ((lambda t: t in ('最佳季节', '季节与天气'), 'se'),
                      (lambda t: t in ('如何到达', '怎么到达', '交通', '交通与补给', '交通与返程'), 'tr'),
                      (lambda t: ('难度' in t or '风险' in t or '合规' in t), 'risk')):
        b = blocks_after(art, pred)
        lines = []
        for x in b:
            if x.name == 'ul':
                lines += [clean(li.get_text(' ')) for li in x.find_all('li')]
            elif x.name in ('p', 'div'):
                t = clean(x.get_text(' '))
                if t:
                    lines.append(t)
        txt = '\n'.join(l for l in lines if l)
        if txt and key not in out:
            out[key] = txt

    # 多走法页面：h2 = 「路线 · <走法名>」
    vs = [h for h in art.find_all('h2') if '·' in clean(h.get_text()) and clean(h.get_text()).startswith('路线')]
    if len(vs) > 1:
        variants = []
        for i, h in enumerate(vs):
            gg = dict(out)
            gg.pop('sg', None)
            if i < len(groups):
                gg.update(groups[i])
            nm = clean(h.get_text()).split('·', 1)[1].strip()
            prose, sg = [], []
            for sib in h.find_next_siblings():
                if sib.name == 'h2':
                    break
                if sib.name == 'p':
                    prose.append(clean(sib.get_text(' ')))
                sg += segs_of(sib)
            if prose:
                gg['v'] = ' '.join(prose)[:420]
            if sg:
                gg['sg'] = sg[:12]
            gg['vn'] = nm
            d = days_from(gg.get('du', ''))
            if d:
                gg['de'] = d
            variants.append(gg)
        out['variants'] = variants
        out.pop('sg', None)
    else:
        segs = []
        for u in blocks_after(art, lambda t: '路线' in t):
            segs += segs_of(u)
        if segs:
            out['sg'] = segs[:12]

    # 地区：配图说明里 "黄山 — 安徽，中国"
    for cap in art.find_all(['p', 'figcaption']):
        t = clean(cap.get_text(' '))
        mm = re.search(r'—\s*([^，,]{1,10})[，,]\s*中国', t)
        if mm and len(t) < 40:
            out['rg'] = mm.group(1)
            break

    # 没有速览块的页面（丙中洛）：从简介首段里找「全程约 x 公里…」和「多数人一天…」
    if not out.get('len') and out.get('i'):
        mm = re.search(r'全程约[^。；]{0,60}?公里[^。]{0,30}', out['i'])
        if mm:
            out['len'] = re.split(r'[，,]\s*(?:多数人|一般|建议)', mm.group(0))[0].strip('，, ')
        if not out.get('du'):
            mm = re.search(r'[^。，]{0,8}(?:半天|一天|两三天|数天|\d+\s*天)[^。]{0,10}', out['i'])
            if mm:
                out['du'] = mm.group(0).strip('，, ')
    # 难度段开头就是评级的页面（丙中洛「中等偏下，属沿江单向线…」）→ 拆出 df
    if not out.get('df') and out.get('risk'):
        seg = out['risk'][:24].split('，')[0].strip()
        if 2 <= len(seg) <= 12 and re.search(r'易|轻松|中等|难|偏下|偏上|入门|进阶', seg):
            out['df'] = seg
            out['risk'] = out['risk'][len(seg):].lstrip('，, 。')
    d = days_from(out.get('du', ''))
    if d:
        out['de'] = d
    tidy_guide(out)
    return out


# 逐条人工核对后的订正/说明（键 = 源站页 slug）
NOTES = {
    'shishapangma': '上面「全长」引的是公开记录的一次走法（9 个徒步日、约 96 公里，南坡一段、北坡一段，中间回聂拉木坐车）；本站这条轨迹是从头走到尾的连续线，量出来 163.6 公里，不是同一条走法。两边数字都放着，别混着看。',
}


if __name__ == '__main__':
    cat = json.load(open(os.path.join(ROOT, 'data', 'catalog.json')))
    # guides.json 以「源站线路页 slug」为键：catalog 里是 c.page，没有 page 的就是 c.slug（= 文件名基名）
    slugs = sorted({(c.get('page') or c['slug']) for c in cat} - {'abc-trek', 'maclehose-trail'})
    res, bad = {}, []
    for s in slugs:
        p = os.path.join(SRC, s + '.html')
        if not os.path.exists(p):
            bad.append(s)
            continue
        try:
            g = parse(p)
        except Exception as e:
            g = None
            print('parse err', s, e)
        if g and g.get('i'):
            if s in NOTES:
                g['note'] = NOTES[s]
            res[s] = g
        else:
            bad.append(s)
    json.dump(res, open(os.path.join(ROOT, 'data', 'guides.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    c = Counter()
    nv = 0
    for v in res.values():
        if 'variants' in v:
            nv += len(v['variants'])
        for f in ('i', 'se', 'tr', 'du', 'df', 'sf', 'sp', 'pm', 'sg', 'iters', 'de', 'risk', 'st', 'note'):
            if v.get(f):
                c[f] += 1
    print('pages', len(res), 'bad', len(bad), bad[:10], 'variants', nv)
    print(c)
    print('bytes', os.path.getsize(os.path.join(ROOT, 'data', 'guides.json')))
