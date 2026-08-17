# 地图→PPTX 嵌入 (CAP-MP-004)

## 定位
规划地图→PPTX 嵌入——folium HTML → Playwright 截图 → PPTX image（非原生矢量）。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_mapping.py call --tool cyberppt_embed_map
```

## 输出
返回 `detail.platform="pptx"` + `detail.mode="html_screenshot"` + `detail.vector=false` + `detail.note`。

## 门控规则
- 恒通过；注意：地图以截图嵌入，非原生矢量（见 AGENTS.md 反模式）。

## 来源
🔴 缺口自建能力：无专用地图嵌入工具，用 folium HTML→截图→PPTX image（能力全集.md CAP-MP-004）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/map-embed` |
| MCP | `cyberppt_embed_map` |