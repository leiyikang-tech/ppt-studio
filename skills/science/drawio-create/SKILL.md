# 可编辑图表生成 (CAP-SC-005)

## 定位
规划基于 drawio-skill（11 预设 + 36 工具）的可编辑图表，产出原生可编辑 DrawIO 结构。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `preset` | — | string | drawio 预设名（默认 default） |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_create_drawio --args '{"preset":"flowchart"}'
```

## 输出
返回 `detail.preset` + `detail.editable` + `detail.engine="drawio-skill"`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/drawio-create` |
| MCP | `cyberppt_create_drawio` |