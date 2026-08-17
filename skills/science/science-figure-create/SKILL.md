# 科学数据图生成 (CAP-SC-001)

## 定位
从数据 + 坐标轴构建科学图规格（scipilot 引擎）——含坐标轴、单位、标题，产出可编辑结构。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `data` | ✅ | array | 数据点 |
| `axes` | — | array[string] | 坐标轴（默认 ["x","y"]） |
| `title` | — | string | 标题 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_create_science_figure --args '{"data":[[0,0],[1,1]],"axes":["time","temp"]}'
```

## 输出
返回 `detail.axes` + `detail.points` + `detail.engine="scipilot"` + `detail.editable`。

## 门控规则
- data 必须非空，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/science-figure-create` |
| MCP | `cyberppt_create_science_figure` |