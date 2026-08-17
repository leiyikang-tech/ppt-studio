# 逐页审批门控 (CAP-QG-010)

## 定位
强制 PPTX 以单页模式逐页生成并逐页审批——禁止批量化一次性生成最终成品，每页须经用户同意后才进入下一页。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `manifest` | ✅ | string | slide_manifest.json 路径（必须含 `page_execution.mode`） |
| `pptx` | ❌ | string | 如果提供，须为已存在文件 |

## 执行
本工具读取 manifest 的 `page_execution.mode` 字段判定生成模式。

## 输出
返回 JSON，`detail.page_execution_mode` + `detail.single_page`。

## 门控规则
- **通过条件**：`page_execution.mode == "single_page"`。
- `batch`（批量化）模式 → `passed=false`，阻止一次性生成。
- 每个已产生的页必须附页级审批记录；未审批的成品阻断交付。

## 复用的基础脚本
本工具内置逻辑；约束源为 `references/ppt-production.md`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-page-approval` |
| MCP | `cyberppt_validate_page_approval` |