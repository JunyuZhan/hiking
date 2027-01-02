'use strict';
// No browser, network or real tracks needed. Exercise the same inline functions as the site.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const script = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1].split('/* ================= 启动 ================= */')[0];
const nodes = new Map();
function element(id) {
  if (!nodes.has(id)) nodes.set(id, { innerHTML:'', textContent:'', style:{}, classList:{add(){},remove(){},toggle(){},contains(){return false;}}, addEventListener(){}, querySelectorAll(){return [];}, setAttribute(){}});
  return nodes.get(id);
}
const ctx = vm.createContext({console:{warn(){}}, document:{getElementById:element,querySelectorAll(){return [];}},window:{addEventListener(){},innerWidth:1000},location:{hash:''},setTimeout(){}});
vm.runInContext(script, ctx);
const run = code => vm.runInContext(code, ctx);
function fixture() {
  run(`Object.assign(S,{cat:[{file:'taniantaweng-2026.json',name:'虚构历史线',dist:4000},{file:'normal.json',name:'虚构普通线',dist:4000}],file:'normal.json',loadedFile:'normal.json',view:'route',loading:false,map:null,segStart:new Set([2]),route:{properties:{name:'虚构普通线',source:'虚构来源 & 记录',dist:4000,eleGain:300,eleMax:400,eleMin:100,ele:[100,200,400,300]},geometry:{type:'MultiLineString',coordinates:[[[1,1],[1.01,1]],[[2,2],[2.01,2]]]}},flat:[[1,1],[1.01,1],[2,2],[2.01,2]],cum:[0,2000,2000,4000],total:4000,pois:[{name:'来源点位',lat:1,lng:1,ele:100,type:'water',km:0,off:0},{name:'推算垭口',lat:2,lng:2,ele:400,type:'peak',pass:true,km:2,off:0}],days:[{n:1,i1:1,km:2,stay:'未标营地',unk:true},{n:2,i1:3,km:4,stay:'终点',final:true}],guides:{}})`);
}

test('archive status and panel output: visible before stats, no export or visit CTA',()=>{
  fixture(); run(`S.file=S.loadedFile='taniantaweng-2026.json'; S.days=[]; renderPanel(S.route,{intro:'虚构史料',seasons:[['季节','资料']],transport:'虚构交通'})`);
  const panel=element('rScroll').innerHTML;
  assert.match(panel,/历史资料／非开放/);
  assert.ok(panel.indexOf('历史资料／非开放') < panel.indexOf('class="stats"'));
  assert.doesNotMatch(panel,/id="btnGpx"|什么时候去|怎么到起点/);
  assert.equal(run('buildGPX()'),null);
  run(`S.file=S.loadedFile='taniantaweng.json'`);assert.equal(run('buildGPX()'),null);
});

test('home excludes archive as featured recommendation and displays archive card status',()=>{
  fixture(); run('renderHome()');
  assert.match(element('pick').innerHTML,/虚构普通线/);
  assert.doesNotMatch(element('pick').innerHTML,/虚构历史线/);
  assert.match(element('grid').innerHTML,/历史资料／非开放/);
  assert.match(element('grid').innerHTML,/开放状态待核/);
});

test('ordinary routes are not presumed open; export control remains',()=>{
  fixture(); run(`S.days=[];renderPanel(S.route,{intro:'虚构资料',auto:true,seasons:[]})`);
  const panel=element('rScroll').innerHTML;
  assert.match(panel,/开放状态待核/); assert.match(panel,/id="btnGpx"/);
  assert.ok(panel.indexOf('开放状态待核') < panel.indexOf('id="btnGpx"'));
});

test('GPX preserves physical segments, source data and omits derived navigation waypoints',()=>{
  fixture(); const g=run('buildGPX()');
  assert.equal((g.match(/<trkseg>/g)||[]).length,2);
  assert.equal((g.match(/<trkpt /g)||[]).length,4);
  assert.match(g,/虚构来源 &amp; 记录/);
  assert.match(g,/来源点位/); assert.doesNotMatch(g,/推算垭口|未标营地|D1 宿|D2 宿/);
  assert.equal((g.match(/<wpt /g)||[]).length,1);
});

test('ordinary single-line GPX has exactly one segment',()=>{
  fixture(); run(`S.route.geometry={type:'LineString',coordinates:S.flat}; S.segStart=new Set()`);
  assert.equal((run('buildGPX()').match(/<trkseg>/g)||[]).length,1);
});

test('download cannot use a previous route during loading or outside route view',()=>{
  fixture(); run(`S.file='taniantaweng.json'`);assert.equal(run('buildGPX()'),null);
  run(`S.file='normal.json'; S.loading=true`);assert.equal(run('buildGPX()'),null);
  run(`S.loading=false; S.view='home'`);assert.equal(run('buildGPX()'),null);
});

test('map day colour overlay respects gaps, even with partial section',()=>{
  fixture(); assert.equal(run('JSON.stringify(dayGeometry(0,3).coordinates)'), '[[[1,1],[1.01,1]],[[2,2],[2.01,2]]]');
  assert.equal(run('JSON.stringify(dayGeometry(1,3).coordinates)'), '[[[2,2],[2.01,2]]]');
});

test('non-camp POI is never suggested as overnight accommodation',()=>{
  fixture(); run(`S.pois=[{name:'虚构湖泊',type:'water',km:2,off:0}]`);
  assert.equal(run('estDays(2)[0].stay'),'未标营地');
  run(`S.pois=[{name:'虚构来源营地',type:'hut',km:2,off:0}]`);
  assert.match(run('estDays(2)[0].stay'),/营地标记，未核实/);
  run(`S.pois=[{name:'虚构偏远营地',type:'hut',km:2,off:6000}]`);
  assert.equal(run('estDays(2)[0].stay'),'未标营地');
});


test('actual route entry point works without WebGL and failed fetch offers retry', async()=>{
  fixture(); const payload=run('JSON.stringify(S.route)');
  ctx.fetch=async url => url.includes('normal.json') ? {ok:true,json:async()=>url.includes('/trails/')?JSON.parse(payload):[]} : {ok:false,json:async()=>({})};
  run(`S.view='home'; S.loadedFile=null`);
  await run(`openRoute('normal.json',true)`);
  assert.equal(run('S.loadedFile'),'normal.json');
  assert.match(element('rScroll').innerHTML,/3D 地图当前不可用/);
  assert.match(element('rScroll').innerHTML,/id="btnGpx"/);
  assert.ok(run('buildGPX()'));
  await run(`openRoute('missing.json',true)`);
  assert.match(element('rScroll').innerHTML,/id="retryRoute"/);
  assert.equal(run('buildGPX()'),null);
});

test('all catalog routes render their text panel with local data and no WebGL', async()=>{
  const root=path.join(__dirname,'..');
  const catalog=JSON.parse(fs.readFileSync(path.join(root,'data/catalog.json'),'utf8'));
  const guides=JSON.parse(fs.readFileSync(path.join(root,'data/guides.json'),'utf8'));
  ctx.catalog=catalog;ctx.guides=guides;
  run(`S.cat=catalog; S.guides={}; Object.keys(guides).forEach(k=>S.guides[k]=normGuide(guides[k])); S.view='home'; S.loadedFile=null;`);
  ctx.fetch=async url=>{ const filename=path.join(root,url); if(!fs.existsSync(filename)) return {ok:false}; return {ok:true,json:async()=>JSON.parse(fs.readFileSync(filename,'utf8'))}; };
  for(const route of catalog){
    await run(`openRoute(${JSON.stringify(route.file)},true)`);
    assert.equal(run('S.loadedFile'),route.file,`local data render failed: ${route.file}`);
    const markup=element('rScroll').innerHTML;
    assert.match(markup,/route-status/);
    assert.equal(markup.includes('id="btnGpx"'),!run('isArchiveRoute(S.file)'));
  }
});
