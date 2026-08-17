# 演示代理 (CAP-VD-006)

## 定位
演示代理——3 模式（coach 演讲教练 / auto_present 自动演示 / q_and_a 问答），经**本地智能体**（hermes/opencode）针对主题给出真实演示建议。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `mode` | — | string | coach / auto_present / q_and_a（默认 coach） |
| `topic` | ✅ | string | 演示主题/材料 |

## 前置配置
- 本地智能体于 PATH（`opencode` / `hermes`），或设 `AGENT_BIN`
- 已配置 LLM provider

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_run_presentation_agent --args '{"mode":"coach","topic":"AI产品发布会开场如何抓住听众"}'
```

## 输出
`detail.output`（智能体真实 LLM 演示建议）+ `agent`。无智能体 → `needs_agent`；缺 topic → `needs_topic`。

## 门控规则
- mode ∈ coach/auto_present/q_and_a；topic 必填，否则 `passed=false`。
- 智能体不可用 → 诚实 `needs_agent`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/presentation-agent` |
| MCP | `cyberppt_run_presentation_agent` |