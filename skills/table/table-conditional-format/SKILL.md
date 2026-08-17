# 表格条件格式化 (CAP-TB-003)

## 定位
给表格添加条件格式化规则——文本规则（gt/lt/eq/contains）或 data_bar / color_scale。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `type` | ✅ | string | text / data_bar / color_scale |
| `column` | ✅ | string | 目标列 |
| `expr` | — | string | 文本规则表达式（含 gt/lt/gte/lte/eq/neq/contains） |
| `color` | — | string | 高亮色 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_conditional_format_table --args '{"type":"text","column":"region","expr":"eq East"}'
```

## 输出
返回 `detail.type` + `detail.column` + `detail.applied`。

## 门控规则
- type 必须合法；text 模式 expr 必须含条件函数；column 必填，违规 `passed=false`。

## 复用的基础脚本
`scripts/mcp_assets.py`（CONDITION_FUNCS）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/table-conditional-format` |
| MCP | `cyberppt_conditional_format_table` |