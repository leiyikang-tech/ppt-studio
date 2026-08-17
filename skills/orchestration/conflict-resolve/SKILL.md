# 冲突消解 (CAP-OR-004)

## 定位
解决多引擎/多技能重叠时的选优——给出 primary + 优先级排序 + 依据（引擎来源）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `candidates` | ✅ | array[string] | 候选能力 ID，如 ["CAP-DG-001","CAP-DG-007","CAP-DG-012"] |
| `asset_type` | — | string | 资产类型（可选注记） |

## 执行
按引擎优先级排序候选：
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_resolve_conflict --args '{"candidates":["CAP-DG-001","CAP-DG-007","CAP-DG-012"]}'
```

## 输出
返回 `detail.primary` + `detail.primary_source` + `detail.ranked[]`（能力、来源、优先级）。

## 门控规则
- candidates 必须非空；未知能力 ID 被跳过。
- 示例：diagram-design(DD,75) 优先于 kroki(54) 和 drawio(55)——编辑级图表首选 DD。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`（ENGINE_PRIORITY + CAP_REGISTRY）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/conflict-resolve` |
| MCP | `cyberppt_resolve_conflict` |