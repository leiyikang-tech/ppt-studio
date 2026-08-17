# 表格数据绑定 (CAP-TB-004)

## 定位
把数据源文件（JSON 等）与列映射绑定到表格，建立数据→表格的可追溯关联。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `data_path` | ✅ | string | 数据源文件路径 |
| `columns` | ✅ | array[string] | 要绑定的列 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_bind_table_data --args '{"data_path":"<sales.json>","columns":["region","revenue"]}'
```

## 输出
返回 `detail.data_source` + `detail.columns` + `detail.bindings`。

## 门控规则
- data 必须存在，columns 非空，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_assets.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/table-bind-data` |
| MCP | `cyberppt_bind_table_data` |