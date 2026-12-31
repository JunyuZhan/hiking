# 山径 SHANJING · 3D 徒步路书

把中国经典徒步线路做成「站在它上面看」的 3D 路书：3D 地形 + 卫星影像 + 逐日行程 + 关键点实景照片，打开就能看清
**从哪个村子进山、往哪走、翻哪几道垭口、每天走多少公里、住哪个营地、哪几个月能去**，并且可以把线路导出 GPX 导入两步路 / Garmin / COROS / SUUNTO。

线上：https://hiking-9qy.pages.dev/ （自定义域 hiking.albertzhan.top）
联系：397791043@qq.com

## 当前功能

- **线路库首页**：136 条线路的封面卡片（卫星影像 + 轨迹线，`data/covers/*.jpg`），可搜索、按里程、地区、强度筛选；卡片显示省份、里程、爬升和强度点（●○○○○）；底部叠一条海拔缩略曲线。
- **3D 地图**：MapLibre GL JS 5.6（本地 vendored）+ Esri World Imagery 卫星 + AWS Terrain Tiles（terrarium）地形，terrain exaggeration 1.0。
- **手势 / 视角**：单指拖动平移、双指捏合缩放、双指扭转旋转、双指上下拖俯仰；电脑右键（或 Ctrl+左键）拖动旋转/俯仰；右上角一个半透明圆形方向盘（四向箭头 + 指南针，悬停变实，空白处拖动=旋转/俯仰）；右下角 俯视、正北。
- **路书面板**：简介 → 里程/爬升/最高/最低 → 行程安排（逐日：起止、公里、↑爬升 ↓下降、宿营地及海拔）→ 海拔剖面（悬停读数、垭口标注、D1..Dn 分界线）→ 沿途关键点 → 季节 → 管控提醒。
- **地图标注**：轨迹线（每日分段着色）、起点/终点、每天宿营点 D1..Dn、每 5/10 公里里程标签（随缩放显隐）、POI 标记（海子/山峰/营地/村落）。
- **3D 沿线导览**：🚶 小人沿轨迹从起点走到终点，镜头跟随并自动转向，HUD 显示已走里程/进度/当前海拔；用户拖动或调角度立即停止。
- **GPX 导出**：面板顶部「⬇ 下载 GPX」，含整条轨迹（逐点海拔）+ 营地/垭口/POI 航点，可导入两步路、六只脚、Garmin、COROS、SUUNTO。
- **站务文档**：用户条款 / 隐私政策 / 免责声明 / 使用说明 / 关于（`#/p/terms|privacy|disclaimer|help|about`）。

## 路书（guides）

- 只有 `index.html` 里 `GUIDES` 的 4 条是逐日实测行程（他念他翁两条、ABC、麦理浩径）。
- 其余 134 条用 `data/guides.json`：简介、怎么到起点、耗时和路况、路线分段、最佳季节，都来自同一数据源 hikinginchina.com 对应线路页的中文原文。
- 逐日行程：按源页「耗时」里的总天数、把总里程均分，日终点的住宿取轨迹旁最近的营地 POI（≤2.5 km），没有就取最近的任意 POI（≤1 km），再没有写「就近扎营」。页面上明确标了这是参考值。
- 要加新线路：`fetch-guides.py` → `parse-guides.py` → `enrich-catalog.py` → `make-covers.py`。


## 数据校对记录（2026-12）

- **slug 撞车**：`catalog.json` 的 slug 一律等于轨迹文件名基名（138 条全部唯一）。之前 29 条线路和别的线路共用 slug（崂山 7 条共用 `laoshan`、峨眉山 2 条共用 `emeishan`、九华山 2 条…），前端 fallback 到别人的路书（崂山五顶四瀑 49 km 显示 15.5 km 的八仙墩路书）、共用同一个 POI 文件、搜索里同名。现在每条线路有自己的 slug；原来对应源站哪一页记在 `page` 字段里，`guides.json` 的键改成这条轨迹的基名（`scripts/rekey-pages.py`，按页上「全长」对里程取最近匹配）。
- 因此 **115 条有源站文字路书，21 条国内线路 + 2 条境外（手写）没有源站页**；没页的线路面板上写明「源站没有单独的线路页，只有轨迹」，不再借别人的文字。
- **里程口径**：轨迹被源站简化过，折线长度比 `properties.dist`（按原始 GPX 量的）短 0.3%–10%，有 27 条差 0.2–1.0 km（千湖山 12.56→11.4）。**以源站 dist 为准**，前端算累计里程时按 `dist/折线长` 整体缩放（`index.html` 里 `S.cum` 那段），这样目录里程、逐日里程、分段刻度、路书里「本页轨迹 X 公里」是同一套数。千湖山两步路作者标 12.7 km 的原文留在 `properties.source`。
- **简介抓错**：61 条路书的「简介」抓成了配图说明（“湖面倒映着森林…Unsplash 摄影”）。`parse-guides.py` 现在跳过含 `配图 / Wikimedia / CC BY / Unsplash / Photo: / 图：` 的段落。
- **分段/耗时漏抓**：`经典路线 / 最佳路线 / 主要路线` 三个标题别名 + `交通与返程` + 「半天 / 一整天」都补上了。
- **多走法页面（16 页 37 条）**：源站有些页在讲同一片山的几种走法——崂山 7 条（巨峰环线/五顶四瀑/流清河—巨峰/北九水/东西穿越/南北穿越/八仙墩）、峨眉山两条（经一线天/经万年寺）、九华山、神农架、阳新之巅、军嶂、冠嶂、九连尖、灵白线、龙洞、南太行、大别山、雨崩、念青东、伯舒拉岭、他念他翁各两条。以前整页只当一条线用，37 条轨迹里只有 16 条拿到路书、其余 21 条空白。现在 `parse-guides.py` 按「速览」里的分组 + `路线 · X` 小节拆成 37 条独立路书（各自的全长/耗时/难度/分段/一句话说明），`rekey-pages.py` 按「全长」和走法名对到对应轨迹文件。136 条国内线路全部有路书（另 2 条境外是手写）。
- **风险与合规**：每页都有一段「难度、风险与合规/路线现状与合规」讲管控、封山、处罚、事故，以前没抓。现在存 `risk` 字段并在面板单独一张卡显示；「起点与终点」`st` 放进「耗时和路况」；多段的「怎么到起点」「风险与合规」用换行分隔（`white-space:pre-line`），不再是糊成一团的字。
- **没有路书的线路**：面板不借用别人的文字，只写「源站没有单独的线路页，只有轨迹」，下面给一张「轨迹读数」卡（环线/穿越、海拔区间与最高点位置、平均每公里爬升），全是按轨迹算的；原有统计、剖面、POI 照常显示。
- **首屏竞态**：第一次开线路时地图才 init，若等 `map.once('load')` 才渲染面板，慢网/无 GPU 下面板会空几秒。现在 `openRoute` 直接 `loadRouteData`：面板、剖面、标记、视角先落地，地图 source（`route`/`days`）在 `load` 后由 `putData()` 再塞线（`S.map.getSource('route')` 不为空就立刻塞，否则 `once('load')` 重试）。
- **POI 类型**：源站把圣水门/双飞桥/龙门/三望桥/仰天湖/横溪桥这类景点标成 `village`，麦理浩径 9 个段起点也是 `village` → 改成 `place` / `trail`。
- **英文名**：26 条没有 `nameEn`，`enrich-catalog.py` 用 slug 拼一个（Gongga Loop 这种），不留空。
- **峨眉山两条同名**：`emeishan.json` 19.6 km 和 `emeishan-13567762.json` 21.6 km 是同一路线（报国寺—金顶）的两次实测，原来都叫「峨眉山」→ 改叫「峨眉山（报国寺—金顶）」和「…（另一条轨迹）」；路书归 19.6 km 那条。
- **天数取「徒步本身 N 天」**：希夏邦马页上写「行程 10—14 天，徒步本身 9 天」，现在先找「徒步…N 天」再退回总行程。
- **POI 显示规则**：只显示轨迹 900 m 内的点；若不足 3 个（源页 POI 常是周边山峰/村子，如博格达 20 个点全在 1.7 km 外），退而取最近的 6 个并在卡片上标「离轨迹约 x km」。
- **希夏邦马**：路书里的「96 公里」是公开记录的一次走法（南北坡两段、中间坐车），本站轨迹是连续 163.6 km，两者在路书里都写明。

## 国际 / 境外线路

| 线路 | 文件 | 轨迹来源 | 强度 | 备注 |
|---|---|---|---|---|
| 安纳普尔纳大本营（ABC） | `abc-trek.json` | keitreks.com 实测 GPX（Ohana 路线，2025-10），Siwai 起 6 天 | ●●●●○ 强线（SAC T2 / Moderate） | 47.6 km / +3805 m / 最高 4136 m |
| 麦理浩径 | `maclehose-trail.json` | Hong-Kong-Trails-GPX-KML 仓库（对照渔护署分段），98.1 km | ●●●●● 硬核 | 5 天 4 晚，23 个 POI（9 个段界 + 14 个营地） |

导入工具：`scripts/import-gpx.py <gpx> <slug> --name 中文 --name-en English --source 说明`（输出 `data/trails/<slug>.json`，海拔按里程重采样 400 点）。`scripts/enrich-catalog.py` 的 `OVERRIDE` 里给不按国内省界判的线路写死地区（尼泊尔、香港）。

## 数据

| 目录 | 内容 |
| --- | --- |
| `data/trails/*.json` | 94 个轨迹文件（GeoJSON LineString/MultiLineString，properties: name/nameEn/source/s/e/ele[]/dist/eleMin/eleMax/eleGain） |
| `data/poi/*.json` | 85 个 POI 文件（name/name_en/type: water|peak|hut|village/lat/lng，运行时用轨迹插值补海拔） |
| `data/poi-salt.json` / `data/poi-2026.json` | 他念他翁两条线路的 POI（含 ele） |
| `data/catalog.json` | 线路目录：file/slug/name/nameEn/dist/gain/eleMin/eleMax/s/e/poi/spark（80 点海拔缩略曲线）/prov（省份）/level（强度 1–5） |
| `data/guides.json` | 135 条国内线路的路书文本（简介/怎么到起点/耗时/难度/路面/补给/分段/最佳季节），由 `scripts/fetch-guides.py` 抓 hikinginchina.com 的中文线路页、`scripts/parse-guides.py` 解析生成；手写的 4 条（他念他翁两条、ABC、麦理浩径）仍在 index.html 的 GUIDES 里，优先用 |
| `data/photos.json` | 实景照片登记：只对真正有照片的线路登记（目前他念他翁 19 张，来源＝昌都市旅游发展局 2024-02-20 文章）。没有照片的线路不借图，卡片上显示本线路封面并注明是本站绘制 |
| `data/geo/provinces.json` | 阿里 DataV 全国省界，用来给线路判省份（`scripts/enrich-catalog.py`） |
| `data/covers/*.jpg` | 136 张 480×270 封面图（Esri 卫星瓦片拼接 + 轨迹叠加），由 `scripts/make-covers.py` 生成 |
| `data/photos/` | 19 张实景照片（昌都市旅游发展局公开文章，标注来源，侵删） |
| `vender/` | maplibre-gl.js / .css 5.6.0 |

轨迹来源：两步路等平台用户公开实测 GPX（hikinginchina.com 收录）。地形：AWS Terrain Tiles；影像：Esri World Imagery。
照片来自昌都市旅游发展局公开文章，版权归原作者，页面已标注来源；如侵权请联系 397791043@qq.com 删除。

## 攻略数据（写在 index.html 的 `GUIDES`）

目前有两条完整路书：

- `taniantaweng-2026.json` 他念他翁 看海线 47.7km — 6 天 5 晚（拉岗 3437m → 加曲隆 → 切坛 → 南加曲隆 → 乌格曲隆错 → 双湖 → 出山）
- `taniantaweng.json` 他念他翁 盐曲线 96.1km — 9 天 8 晚（拉岗 → 一字泵 → 切坛 → 地泵 → 胸龚曲隆 → 木多改 → 拉同 → 纳布公扔 → 胸龙达 → 登巴村）

每天终点营地由海拔剖面在目标公里 ±1.2km 内吸附到最低点得出（营地多在水边低处），垭口按「第几天 + 段内比例」落在轨迹上。

## 管控提醒

他念他翁：**芒康县自 2026-06-21 起将高海拔无人区列为非开放生态管控区，禁止经营性进山**。页面已放警示卡，本站为历史资料记录，不组织、不引导进入。

## 部署

Cloudflare Pages 直连 GitHub 仓库 `JunyuZhan/hiking`（分支 main）：
- 框架预设：None
- 构建命令：留空（表单强制则 `exit 0`）
- 输出目录：`/`

纯静态，push 即自动部署。本地预览：`python3 -m http.server 8765`。

## 后续

- [ ] 其余 134 条线路补攻略（交通/行程/季节）
- [ ] 照片按线路归属，而不是按类型轮播
- [ ] 手机端实机触控回归（双指旋转/俯仰）
- [ ] 封面图重生成：`python3 scripts/make-covers.py`（已存在且 >3KB 的跳过，删掉即可重做）
- [x] 线路库按强度（●○○○○–●●●●●）筛选
