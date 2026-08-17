# 原生表格生成 (CAP-CG-007)

## 定位
创建 PowerPoint 原生表格（语义排版感知）——正文按 prose 角色使用适当字号，产物可编辑。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `rows` | ✅ | integer | 行数（≥1） |
| `cols` | ✅ | integer | 列数（≥1） |
| `data` | ❌ | array[array] | 表格数据 |
| `out` | ❌ | string | 输出 table XML 路径 |

## 执行
本工具内置 `<a:tbl>` OOXML 组装。

## 输出
返回 `detail.rows` + `detail.cols` + `detail.out`。

## 门控规则
- rows/cols ≥ 1，否则 `passed=false`。
- 单元格文字用适合表格的较小字号（sz=1100 对应表格正文语义）。
- 配合 CAP-QG-013（表格语义排版）校验 prose/T11 规则。

## 复用的基础脚本
本工具内置逻辑。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/table-create` |
| MCP | `cyberppt_create_table` |