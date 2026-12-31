#!/usr/bin/env python3
"""解析 /tmp/hic 下的 hikinginchina 中文线路页，生成 data/guides.json。

字段（键压缩过，省体积）：
  n  线路名   i  简介   tr 怎么到起点   se 最佳季节   du 耗时   df 难度   sf 路面
  sp 补给与住宿   pm 许可与向导   sg 路线分段 [[标题, 里程/海拔, 说明], ...]   de 估计天数
"""
import json, os, re, sys
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = '/tmp/hic'

KEYMAP = {'路线形态': 'shape', '全长与爬升': 'len', '海拔区间': 'alt', '耗时': 'du', '难度': 'df',
          '路面': 'sf', '补给与住宿': 'sp', '营地和补给': 'sp', '营地与补给': 'sp', '补给': 'sp',
          '许可与向导': 'pm', '通行要求': 'pm', '进山手续': 'pm'}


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

    # 速览
    for sib in blocks_after(art, lambda t: t == '速览'):
        blocks = sib.find_all(class_='my-5') if 'my-5' not in (sib.get('class') or []) else [sib]
        for d in blocks:
            k = d.find('dt') or d.find(class_=re.compile('font-bold|font-semibold'))
            if not k:
                continue
            key = clean(k.get_text())
            dd = d.find('dd')
            val = clean(dd.get_text(' ')) if dd else clean(d.get_text(' ')).replace(key, '', 1).strip()
            if key in KEYMAP and val:
                out[KEYMAP[key]] = val

    # 路线分段（可能多个 variant 的 h2）
    segs = []
    for u in blocks_after(art, lambda t: '路线' in t):
        for li in u.find_all('li'):
            t = clean(li.get_text(' '))
            if not t:
                continue
            mm = re.match(r'(.*?)[（(]([^）)]+)[）)][：:](.*)', t)
            if mm:
                segs.append([clean(mm.group(1)), clean(mm.group(2)), clean(mm.group(3))[:160]])
            else:
                segs.append(['', '', t[:160]])
    if segs:
        out['sg'] = segs[:12]

    # 季节 / 难度（含 "难度与风险"）/ 到达
    for pred, key in ((lambda t: t in ('最佳季节', '季节与天气'), 'se'), (lambda t: t.startswith('难度'), 'df2'),
                      (lambda t: t in ('如何到达', '怎么到达', '交通', '交通与补给', '交通与返程'), 'tr')):
        b = blocks_after(art, pred)
        txt = ' '.join(clean(x.get_text()) for x in b if x.name in ('p', 'div', 'ul'))
        if txt and key not in out:
            out[key] = txt
    if not out.get('df') and out.get('df2'):
        out['df'] = out['df2']
    out.pop('df2', None)

    # 地区：配图说明里 "黄山 — 安徽，中国"
    for cap in art.find_all(['p', 'figcaption']):
        t = clean(cap.get_text(' '))
        mm = re.search(r'—\s*([^，,]{1,10})[，,]\s*中国', t)
        if mm and len(t) < 40:
            out['rg'] = mm.group(1)
            break

    # 估计天数
    du = out.get('du', '')
    zh = {'一': 1, '两': 2, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
    nh = r'([0-9一二两三四五六七八九十]+)'
    du_zh = du
    for k, v in zh.items():
        du_zh = du_zh.replace(k, str(v)) if len(k) == 1 else du_zh
    # 先找「徒步本身 N 天」这种更准的说法（例：希夏邦马 全程 10—14 天，徒步本身 9 天）
    m2 = re.search(r'徒步[^0-9]{0,10}' + nh + r'(?:\s*[—\-–~～]\s*' + nh + r')?\s*天', du_zh)
    nums = [(m2.group(1), m2.group(2)) for m2 in [m2]] if m2 else []
    nums = nums or re.findall(nh + r'(?:\s*[—\-–~～]\s*' + nh + r')?\s*天', du_zh)
    if nums:
        a = int(nums[0][0])
        b = int(nums[0][1]) if nums[0][1] else a
        out['de'] = max(1, min(a, b))
    elif '小时' in du or '半天' in du or '整天' in du:
        out['de'] = 1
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
    for v in res.values():
        for f in ('i', 'se', 'tr', 'du', 'df', 'sf', 'sp', 'pm', 'sg', 'de'):
            if v.get(f):
                c[f] += 1
    print('ok', len(res), 'bad', len(bad), bad[:10])
    print(c)
    print('bytes', os.path.getsize(os.path.join(ROOT, 'data', 'guides.json')))
