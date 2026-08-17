# Skill→海报转换 (CAP-PS-003)

## 定位
基于指定海报 skill，经**本地智能体**（hermes/opencode）把内容转为结构化海报文案。本质是 skill-run 管道的本地化执行。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `skill_name` | ✅ | string | 待执行的海报 skill |
| `content` | ✅ | string | 待转海报的内容 |

## 前置配置
- 本地智能体于 PATH（`opencode` / `hermes`），或设 `AGENT_BIN`
- 已配置 LLM provider（智能体运行所需）

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_skill_to_poster --args '{"skill_name":"posterskill-technical","content":"AI芯片市场增长40%"}'
```

## 输出
`detail.draft`（智能体产出的结构化海报文案）+ `agent`。无智能体 → `needs_agent`；缺 content → `needs_content`。

## 门控规则
- skill_name / content 必填，否则 `passed=false`。
- 智能体不可用 → `passed=false` + `needs_agent`（诚实）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/skill-to-poster` |
| MCP | `cyberppt_skill_to_poster` |