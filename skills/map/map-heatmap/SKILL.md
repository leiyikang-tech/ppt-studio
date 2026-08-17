# 热力地图 (CAP-MP-003)

## 定位
生成热力地图（Plotly 引擎）——带权重经纬度点的热力可视化。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `points` | ✅ | array | 热力点数组，每项 [lat, lon, weight] |

## 执行
```bash
python3 scripts/mcp_mapping.py call --tool cyberppt_create_heatmap --args '{"points":[[39.9,116.4,10],[31.2,121.5,20]]}'
```

## 输出
返回 `detail.engine="plotly"` + `detail.heatmap_points` + `detail.embed`。

## 门控规则
- points 必填且非空，否则 `passed=false`。

## 来源
🔴 缺口自建能力：封装 Plotly 热力图为 MCP skill（能力全集.md CAP-MP-003）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/map-heatmap` |
| MCP | `cyberppt_create_heatmap` |