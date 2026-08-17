# 散点地图 (CAP-MP-002)

## 定位
生成散点地图（Folium 引擎）——经纬度点列表的可视化。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `points` | ✅ | array | 经纬度点数组，每项 [lat, lon] |

## 执行
```bash
python3 scripts/mcp_mapping.py call --tool cyberppt_create_scatter_map --args '{"points":[[39.9,116.4],[31.2,121.5]]}'
```

## 输出
返回 `detail.engine="folium"` + `detail.scatter_points` + `detail.embed`。

## 门控规则
- points 必填且非空；每个 point 必须为 [lat, lon]，否则 `passed=false`。

## 来源
🔴 缺口自建能力：封装 folium 为 MCP skill（能力全集.md CAP-MP-002）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/map-scatter` |
| MCP | `cyberppt_create_scatter_map` |