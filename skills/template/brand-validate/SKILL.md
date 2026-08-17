# 品牌一致性验证 (CAP-TM-007)

## 定位
验证 deck 使用的颜色与选定品牌调色板一致——检测任何偏离品牌 hex 的 off-brand 颜色，确保品牌一致性。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `style` | ✅ | string | 8 套风格之一 |
| `used_colors` | ✅ | string | 实际使用的颜色 hex 数组 JSON 路径（含 `colors[]`） |

## 执行
本工具读取 used_colors，逐一比对是否属于 style 调色板（accent/neutral/bg/secondary）。

## 输出
返回 `detail.off_brand_colors[]`（偏离品牌的颜色）+ `detail.style`。

## 门控规则
- **通过条件**：无 off-brand 颜色。
- 任一使用的颜色不在品牌调色板 → `passed=false` 并列出偏离色。
- style 非法或 used_colors 缺失 → `passed=false`。

## 复用的基础脚本
`scripts/mcp_content.py`（STYLES 常量）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/brand-validate` |
| MCP | `cyberppt_validate_brand` |