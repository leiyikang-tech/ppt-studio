# 容器溢出检查 (CAP-QG-012)

## 定位
检查文本是否溢出其所在容器边界——以容器（shape/txBox/占位符）为准，而非画布边界，防止文字越界或截断。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `analysis` | ✅ | string | 容器布局分析 JSON 路径（含 `overflows[]`） |

## 执行
本工具内置判定逻辑，读取 analysis 的 `overflows` 数组。

## 输出
返回 JSON，`detail.overflows[]` 列出溢出项（容器、文本、偏移量）。

## 门控规则
- **通过条件**：`overflows` 为空。
- 溢出判定以容器边界为参照，不是画布。

## 复用的基础脚本
判定消费 `scripts/validate_pptx.py` 的容器溢出检查码。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-container-overflow` |
| MCP | `cyberppt_validate_container_overflow` |