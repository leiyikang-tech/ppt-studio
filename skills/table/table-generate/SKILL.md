# 高质量表格生成 (CAP-TB-001)

## 定位
从行/列数据构建原生表格规格（great-tables LT 格式），保证原生可编辑。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `rows` | ✅ | array[array] | 数据行 |
| `headers` | — | array[string] | 列头（缺省自动生成 col1/col2...） |
| `title` | — | string | 表格标题 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_generate_table --args '{"rows":[[1,2],[3,4]],"headers":["Q1","Q2"],"title":"Sales"}'
```

## 输出
返回 `detail.headers` + `detail.row_count` + `detail.row_span` + `detail.editable`。

## 门控规则
- rows 必须非空，否则 `passed=false`。
- 原生表格（非图片），`editable=true`。

## 复用的基础脚本
`scripts/mcp_assets.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/table-generate` |
| MCP | `cyberppt_generate_table` |