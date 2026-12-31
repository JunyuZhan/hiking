# 他念他翁 · 3D 徒步路线导览

像 Google Earth 一样看懂一条徒步线：3D 地形 + 卫星影像 + 沿线关键点照片 + 海拔剖面 + 3D 沿线导览。

## 当前线路

- **他念他翁（看海线）** 47.7 km · 4–6 天 · 轻装
- **他念他翁（盐曲线）** 96.1 km · 7–10 天 · 重装穿越

> ⚠️ 2026-06-21 起芒康县对他念他翁沿线实施生态管控，列为非开放区域。本页仅为线路资料记录。

## 技术

- [MapLibre GL JS](https://maplibre.org/)（本地 vendored，无外部 JS 依赖）
- 卫星影像：Esri World Imagery（在线瓦片）
- 地形高程：AWS Terrain Tiles（terrarium，在线瓦片）
- 轨迹 / POI 数据：`data/*.json`（来源 hikinginchina.com 收录的 两步路 用户实测轨迹）
- 照片：`data/photos/`（来源：昌都市旅游发展局公开文章，正式使用前需确认授权）

## 本地运行

```bash
python3 -m http.server 8765
# 打开 http://127.0.0.1:8765/
```

## 部署

纯静态站点。Cloudflare Pages：框架预设 `None`，构建命令留空，输出目录 `/`。

## 文件结构

```
index.html            页面（MapLibre 地图、左侧面板、导览动画）
vender/               maplibre-gl.js / maplibre-gl.css
data/taniantaweng*.json   轨迹 GeoJSON（含逐点海拔 ele 数组）
data/poi-*.json       POI（含采样海拔）
data/photos/          实景照片
```
