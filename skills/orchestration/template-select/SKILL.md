# 模板选择 (CAP-OR-003)

## 定位
按视觉风格或内容/受众自动选择咨询模板——8 套固定调色板或按内容类型自动匹配。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `style` | — | string | 显式指定：KPMG-01 / McKinsey-02 / BCG-03 / Deloitte-04 / Accenture-05 / EY-06 / PwC-07 / Bain-08 |
| `content_type` | — | string | 内容类型（与 audience 二选一自动匹配） |
| `audience` | — | string | 受众（与 content_type 二选一自动匹配） |

## 执行
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_select_template --args '{"style":"KPMG-01"}'
```

## 输出
返回 `detail.style` + `detail.family` + `detail.accent` + `detail.template_kind`。

## 门控规则
- 显式 style 必须属于 8 套之一，否则 `passed=false`。
- 自动模式：finance/bank→KPMG、strategy/consulting→McKinsey、tech→Accenture，其余→BCG。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`（CONSULTING_STYLES，源于 `references/visual-system.md`）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/template-select` |
| MCP | `cyberppt_select_template` |