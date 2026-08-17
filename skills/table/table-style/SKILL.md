# 表格样式配置 (CAP-TB-002)

## 定位
为表格应用命名样式预设（minimal / striped / accent / tufte），统一视觉风格。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `mode` | ✅ | string | inspect（查看可用样式）/ apply（应用样式） |
| `style` | — | string | 样式名（apply 模式必填） |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_style_table --args '{"mode":"apply","style":"accent"}'
```

## 输出
inspect → `detail.available[]`；apply → `detail.style` + `detail.preset`。

## 门控规则
- apply 未知样式 → `passed=false`。

## 复用的基础脚本
`scripts/mcp_assets.py`（STYLE_PRESETS）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/table-style` |
| MCP | `cyberppt_style_table` |