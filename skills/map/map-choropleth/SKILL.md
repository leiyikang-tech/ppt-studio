# Choropleth 分级地图 (CAP-MP-001)

## 定位
生成 Choropleth 分级地图（Folium 引擎）——地理区域→数值的可视化。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `data` | ✅ | object | 地理区域→数值映射 |
| `geo_column` | — | string | 地理区域列名（默认 geo_region） |

## 执行
```bash
python3 scripts/mcp_mapping.py call --tool cyberppt_create_choropleth --args '{"data":{"北京":100,"上海":200}}'
```

## 输出
返回 `detail.engine="folium"` + `detail.choropleth=true` + `detail.data_rows` + `detail.embed`。

## 门控规则
- data 必填且非空，否则 `passed=false`。

## 来源
🔴 缺口自建能力：folium 是库不是 Skill，已封装为 MCP skill（能力全集.md CAP-MP-001）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/map-choropleth` |
| MCP | `cyberppt_create_choropleth` |