# 表格嵌入 (CAP-TB-005)

## 定位
生成原生表格嵌入计划——确认表格以原生 `<a:tbl>` OOXML 嵌入（可编辑，非图片）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `cols` | ✅ | integer | 列数 |
| `rows` | ✅ | integer | 行数 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_embed_table --args '{"cols":4,"rows":10}'
```

## 输出
返回 `detail.cols` + `detail.rows` + `detail.embedded`。

## 门控规则
- cols/rows 必须为正，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_assets.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/table-embed` |
| MCP | `cyberppt_embed_table` |