# 技能选择 (CAP-OR-001)

## 定位
**编排决策域核心** —— 把需求描述映射到正确的技能（Skill+引擎），并做冲突消解。这是回答"接到需求该用哪个技能"的确定性入口。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `requirement` | ✅ | string | 需求描述，如"帮我做一份新能源汽车行业信息图" |
| `asset_type` | — | string | 资产类型，如 chart / svg / diagram |

## 执行
内置意图规则表（关键词→能力权重），对 requirement 打分选优：
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_select_skill --args '{"requirement":"做一份新能源汽车行业信息图"}'
```

## 输出
返回 `detail.best_capability` + `detail.primary`（含 skill/mcp/source/status）+ `detail.matches[]`。

## 门控规则
- requirement 必填；无意图匹配 → `passed=false`（提示描述交付物类型）。
- 权重：信息图 IG-003(20) > 科学 SC-001(18) > 流程 DG-001(18) > 插图 IL-001(16) > 海报 PS-001(14) > 思维导图 MM-001(14) > 图标 IC-001(12)。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`（INTENT_RULES + CAP_REGISTRY 数据源，同源于 `能力全集.md`）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/skill-select` |
| MCP | `cyberppt_select_skill` |