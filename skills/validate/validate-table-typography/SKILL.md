# 表格语义排版 (CAP-QG-013)

## 定位
验证表格内的语义排版符合规则——表格正文按 prose 角色须用 T7/T10 级别；T11 仅用于坐标轴/图例，禁止误用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `analysis` | ✅ | string | 表格排版分析 JSON 路径（含 `failures[]`） |

## 执行
本工具内置判定逻辑，读取 analysis 的 `failures` 数组。

## 输出
返回 JSON，`detail.failures[]` 列出违反表格排版规则的项。

## 门控规则
- **通过条件**：`failures` 为空。
- prose 角色须用 T7/T10 字号；T11 仅限坐标轴/图例。
- 与 CAP-QG-007（通用排版刻度）正交，独立判定。

## 复用的基础脚本
判定消费 `scripts/validate_pptx.py` 的表格语义排版检查码。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-table-typography` |
| MCP | `cyberppt_validate_table_typography` |