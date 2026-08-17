# 快速生成模式 (CAP-CG-011)

## 定位
Quick 模式生成——跳过逐页审批，直接产出完整 PPTX（适用于用户明确要一次性生成、无逐页交互需求的场景）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `outline` | ✅ | string | outline manifest JSON 路径 |
| `out` | ✅ | string | 输出 PPTX 路径 |

## 执行
调用 generate_pptx 管线并跳过审批门。等价命令行：
```bash
python3 scripts/mcp_generation.py call --tool cyberppt_quick_generate --args '{"outline":"<o.json>","out":"<deck.pptx>"}'
```

## 输出
生成完整 PPTX。返回 `detail.quick=true` + `detail.per_page_approval="skipped"` + `detail.slide_count`。

## 门控规则
- outline 必须存在且含非空 slides。
- 跳过逐页审批（这是与 generate 的唯一差异）。

## 复用的基础脚本
`scripts/mcp_generation.py`（`_tool_quick_generate` → `_tool_generate_pptx`）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/quick-generate` |
| MCP | `cyberppt_quick_generate` |