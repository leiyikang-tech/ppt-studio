# 视觉风格选择 (CAP-TM-006)

## 定位
从 8 套固定咨询风格中选一套——每套有精确 hex 调色板（accent/neutral/bg/secondary），供 PPTX 重建阶段统一应用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `style` | ✅ | string | KPMG-01 / McKinsey-02 / BCG-03 / Deloitte-04 / Accenture-05 / EY-06 / PwC-07 / Bain-08 |

## 执行
本工具内置 8 套固定调色板，返回所选风格的 hex 色彩。

## 输出
返回 `detail.style` + `detail.palette`（含 accent/neutral/bg/secondary hex）。

## 门控规则
- style 必须属于 8 套之一，否则 `passed=false`。
- 与 CAP-TM-007（品牌一致性验证）联动，确保重建只用该调色板内的颜色。

## 复用的基础脚本
`scripts/mcp_content.py`（STYLES 常量）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/style-select` |
| MCP | `cyberppt_select_style` |