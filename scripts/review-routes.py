#!/usr/bin/env python3
"""逐条审阅仓库中的轨迹和路书；不联网，不推断现实中已开放。"""
import argparse, collections, datetime, json, math, pathlib, re, sys
from urllib.parse import quote
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / 'data'
ARCHIVE = {'taniantaweng-2026', 'taniantaweng'}
HAND = {'taniantaweng-2026': 6, 'taniantaweng': 9, 'abc-trek': 6, 'maclehose-trail': 5}
# 逐项读过源路书中的范围描述；为产品采取保守仅浏览措施，不声称已核实实时法律状态。
HOLD = {
    'ercengshan':'来源记载本线路属于封闭范围，仅保存封闭前的资料。',
    'everest-east':'来源记载本线路封闭且资料仅作历史留存。',
    'meili-north-slope':'来源记载本线路资料为封闭前记录。',
    'tiger-leaping-gorge':'来源明确记载本线路属于禁止进入范围。',
    'yala-hot-spring':'来源记载该线路为管控前记录。',
    'zilong-secret-realm':'来源记载本线路处于未开放区域封闭范围。',
    'daiyun-mountain':'来源记载本轨迹经过公告所列未经审批禁入区域。',
    'taishan':'来源记载本路线包含封闭维修路段。',
    'huihang-qingliangfeng-traverse':'来源记载轨迹进入保护区内部道路，需核实每段允许范围。',
    'yubeng-village':'来源明确提示冰湖线涉及未开发开放线路区域。',
    'yubeng-village-19700028':'来源明确提示尼色线涉及未开发开放线路区域。',
}
ACCESS_TERMS = re.compile(r'管控|禁止|严禁|封闭|封山|禁入|禁行|不开放|未开放|非开放|未开发|不对外开放|许可|报备|审批')
DAY_RANGE = re.compile(r'\d\s*[—–\-~至到]\s*\d\s*天')
FIELDS = {'i':'简介','tr':'交通','du':'耗时','df':'难度','se':'季节','risk':'风险','sp':'补给','sf':'路面'}

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def finite(v):
    return isinstance(v, (int,float)) and not isinstance(v,bool) and math.isfinite(v)

def valid_pt(pt):
    return isinstance(pt,list) and len(pt)>=2 and finite(pt[0]) and finite(pt[1]) and -180<=pt[0]<=180 and -90<=pt[1]<=90

def hav(a,b):
    x1,y1,x2,y2=map(math.radians,[a[0],a[1],b[0],b[1]])
    h=math.sin((y2-y1)/2)**2+math.cos(y1)*math.cos(y2)*math.sin((x2-x1)/2)**2
    return 6371000*2*math.asin(math.sqrt(max(0,min(1,h))))

def review(checked_on):
    cat, guides = load(D/'catalog.json'), load(D/'guides.json')
    rows, errors = {}, []
    if len({c.get('file') for c in cat})!=len(cat): errors.append('catalog 轨迹文件名重复')
    if len({c.get('slug') for c in cat})!=len(cat): errors.append('catalog slug 重复')
    for c in cat:
        slug, file = c['slug'], c['file']; g=guides.get(slug); issues=[]
        path=D/'trails'/file
        try:
            gj=load(path); p=gj['properties']; geo=gj['geometry']; lines=geo['coordinates'] if geo['type']=='MultiLineString' else [geo['coordinates']] if geo['type']=='LineString' else []
            if not lines or any(not isinstance(l,list) or len(l)<2 or not all(valid_pt(pt) for pt in l) for l in lines): raise ValueError('轨迹坐标或几何类型无效')
        except (OSError,ValueError,KeyError,TypeError) as exc:
            errors.append(f'{slug}: {exc}');continue
        length=sum(hav(a,b) for line in lines for a,b in zip(line,line[1:])); gaps=sum(a[-1][:2]!=b[0][:2] for a,b in zip(lines,lines[1:])); profile=p.get('ele')
        valid_profile=isinstance(profile,list) and len(profile)>1 and all(finite(x) for x in profile)
        source=bool(isinstance(p.get('source'),str) and p['source'].strip())
        if not source: issues.append('轨迹原始来源待补')
        if not valid_profile: issues.append('海拔剖面缺失或不完整')
        if gaps: issues.append('轨迹有断段，导览不能连穿')
        if not finite(c.get('dist')) or c['dist']<=0 or length<=0: errors.append(f'{slug}: 轨迹里程无效');ratio=None
        else:
            ratio=round(abs(length-c['dist'])/c['dist']*100,1)
            if ratio>12: issues.append('简化轨迹与目录里程差超过12%')
        for ck,pk,tol in [('dist','dist',1),('gain','eleGain',2),('eleMin','eleMin',1),('eleMax','eleMax',1)]:
            if not finite(c.get(ck)) or not finite(p.get(pk)) or abs(c[ck]-p[pk])>tol: errors.append(f'{slug}: 目录和轨迹 {ck} 不一致')
        poi_file=D/'poi'/(slug+'.json');pois=load(poi_file) if poi_file.exists() else []
        if len(pois)!=(c.get('poi') or 0): errors.append(f'{slug}: POI 数量不一致')
        if any(not valid_pt([pt.get('lng'),pt.get('lat')]) for pt in pois): errors.append(f'{slug}: 存在非法 POI 坐标')
        if not pois: issues.append('无来源 POI')
        if len({pt.get('name') for pt in pois})!=len(pois): issues.append('存在同名 POI')
        if not (D/'covers'/(slug+'.jpg')).exists(): issues.append('缺少封面图')
        reviewed_guide=bool(g) or slug in HAND
        if not reviewed_guide: issues.append('缺少路书资料')
        missing=[label for key,label in FIELDS.items() if not (g or {}).get(key)] if slug not in HAND else [label for key,label in FIELDS.items() if key in ('df','risk','sp','sf') and not (g or {}).get(key)]
        if slug in HAND: issues.append('人工逐日路书的实际营地与风险仍需核验')
        if missing: issues.append('来源路书缺少：'+'、'.join(missing))
        risk_review=bool(ACCESS_TERMS.search((g or {}).get('risk','')))
        if risk_review: issues.append('来源风险文字涉及管控或许可，需另核')
        if slug in ARCHIVE: issues.append('本站既有非开放历史资料，不提供导航导出')
        if slug in HOLD: issues.append(HOLD[slug]+' 当前通行状态待复核，暂不提供 GPX。')
        days=HAND.get(slug,(g or {}).get('de'))
        raw_duration=f'{days}天（人工整理）' if slug in HAND else (g or {}).get('du','')
        duration_category='unknown' if not finite(days) or days<1 or (slug not in HAND and DAY_RANGE.search(raw_duration)) else 'single' if days==1 else 'multi'
        if duration_category=='unknown': issues.append('耗时区间或天数需核')
        if g and g.get('sg'):
            ends=[]; all_ranges=True
            for seg in g['sg']:
                m=re.search(r'(\d+(?:\.\d+)?)\s*[—–\-~]\s*(\d+(?:\.\d+)?)\s*公里',seg[1] or '')
                if not m: all_ranges=False;break
                ends.append(float(m.group(2)))
            if all_ranges and ends and abs(max(ends)-c['dist']/1000)/(c['dist']/1000)>0.15: issues.append('来源分段未覆盖全程或里程口径不同')
        rows[file]={'name':c['name'], 'status':'archival' if slug in ARCHIVE else 'restriction_review' if slug in HOLD else 'unverified','holdReason':HOLD.get(slug), 'trackSourcePresent':source, 'elevationProfilePresent':valid_profile, 'segments':len(lines),'gaps':gaps,'distanceDiffPct':ratio,'poiCount':len(pois),'guideType':'curated' if slug in HAND else 'source' if g else 'trackOnly','guideSourceUrl':('https://hikinginchina.com/zh/trails/'+quote(c.get('page') or slug,safe='')) if g else None,'durationText':raw_duration,'durationCategory':duration_category,'startEndGapM':round(hav(lines[0][0],lines[-1][-1])),'missingGuideFields':missing,'riskReview':risk_review,'issues':issues}
    if len(rows)!=len(cat): errors.append('未覆盖全部目录线路')
    summary={'routes':len(rows),'archive':sum(r['status']=='archival' for r in rows.values()),'restrictionReview':sum(r['status']=='restriction_review' for r in rows.values()),'unverified':sum(r['status']=='unverified' for r in rows.values()),'profiles':sum(r['elevationProfilePresent'] for r in rows.values()),'missingTrackSource':sum(not r['trackSourcePresent'] for r in rows.values()),'multiSegment':sum(r['segments']>1 for r in rows.values()),'withGaps':sum(r['gaps']>0 for r in rows.values()),'riskReview':sum(r['riskReview'] for r in rows.values()),'guideData':sum(r['guideType']!='trackOnly' for r in rows.values()),'durationUnknown':sum(r['durationCategory']=='unknown' for r in rows.values()),'missingPoi':sum(r['poiCount']==0 for r in rows.values())}
    return {'checkedOn':checked_on,'scope':'仓库内数据结构与资料完整性；非实地查勘、非当前官方通行核验；来源网址按现有映射记录，未逐一联网验证。','summary':summary,'routes':rows},errors

def generate_markdown(result):
    s=result['summary'];out=['# 山径 · 全量线路资料核对台账','',f"核对日期：{result['checkedOn']}。范围：{result['scope']}",'',f"共 {s['routes']} 条；{s['archive']} 条历史资料、{s['restrictionReview']} 条涉及具体限制而暂仅浏览、{s['unverified']} 条开放状态待核；{s['profiles']} 条海拔剖面有效；{s['missingTrackSource']} 条轨迹原始来源待补；{s['withGaps']} 条有断段；{s['riskReview']} 条来源风险文字涉及管控或许可。",'', '| 线路 | 开放状态 | 轨迹来源 | 原始段数 | 路书类型 | 待核项 |','|---|---|---|---:|---|---|']
    for file,r in result['routes'].items():
        kind={'curated':'人工整理','source':'来源路书','trackOnly':'仅轨迹'}[r['guideType']]
        name=r['name'].replace('|','／');issues='；'.join(r['issues']).replace('|','／') or '无额外数据提醒；通行仍待核'
        out.append(f"| {name} | {'历史资料' if r['status']=='archival' else '管控待复核／仅浏览' if r['status']=='restriction_review' else '待核'} | {'已记录' if r['trackSourcePresent'] else '待补'} | {r['segments']} | {kind} | {issues} |")
    out+=['','说明：台账不构成通行许可或安全保证。不能将未发现数据错误等同于路线可走。实际开放、临时封闭、交通及补给须另行核验。','']
    return '\n'.join(out)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--checked-on',default=datetime.date.today().isoformat());ap.add_argument('--write',action='store_true');args=ap.parse_args();datetime.date.fromisoformat(args.checked_on)
    result,errors=review(args.checked_on)
    print(json.dumps(result['summary'],ensure_ascii=False,indent=2))
    for e in errors: print('ERROR',e,file=sys.stderr)
    if errors: sys.exit(1)
    if args.write:
        (D/'route-review.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
        (ROOT/'docs').mkdir(exist_ok=True);(ROOT/'docs/route-review.md').write_text(generate_markdown(result),encoding='utf-8')
