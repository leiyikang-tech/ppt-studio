# 排版刻度验证 (CAP-QG-007)

## 定位
验证内容排版遵循 15 级排版刻度（C0/T1-T14）——C0 封面色 32-44pt，正文/表格/页脚各自落在规定字号区间，由 validator 强制最小字号。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `analysis` | ✅ | string | 排版分析 JSON 路径（含 `failures` 数组） |

## 执行
本工具内置判定逻辑，读取 analysis 的 `failures` 数组。

## 输出
返回 JSON，`detail.failures[]` 列出违反排版刻度的项（含检查码如 T2/T7/T14）。

## 门控规则
- **通过条件**：`failures` 为空。
- 15 级刻度强制下限：C0≥32pt、T2≥22pt、T7≥9.5pt、T14≥6.5pt（全局最小值）。
- 表格语义排版（CAP-QG-013）是独立门控，勿与之混淆。

## 复用的基础脚本
判定消费 `scripts/validate_pptx.py` 的排版检查码输出。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-typography` |
| MCP | `cyberppt_validate_typography` |