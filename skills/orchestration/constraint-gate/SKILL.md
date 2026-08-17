# 约束门控 (CAP-OR-005)

## 定位
执行项目反模式门控——检查 plan/code/target 是否违反硬约束（禁用 python-pptx、禁止批量化、禁止 blueprint 作背景、禁用 ImageGen 证据等）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `plan` | — | array[string] | 计划/代码片段列表 |
| `target` | — | string | 扫描文件路径（可选，自动读内容） |

## 执行
对输入全文做黑名单扫描：
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_apply_constraints --args '{"plan":["use python-pptx to build the deck"]}'
```

## 输出
返回 `detail.violations[]`（约束名+规则+文档+命中的黑词）+ `detail.checked`。

## 门控规则
- 任一违反 → `passed=false` 并列出违规约束。
- 约束集（源于 AGENTS.md / 能力全集反模式）：python-pptx、batch-generate、blueprint-as-bg、icon-lib-mix、imagegen-evidence、fabricate-data。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`（CONSTRAINTS）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/constraint-gate` |
| MCP | `cyberppt_apply_constraints` |