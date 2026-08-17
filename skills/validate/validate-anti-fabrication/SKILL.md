# 反编造验证 (CAP-QG-009)

## 定位
反数据编造审计——校验 PPTX 中的每个事实声明都能回溯到源材料的 fact_id；ImageGen 生成的文本/数字**永远不算证据**。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `source_analysis` | ✅ | string | source-analysis 证据 JSON 路径（含 `facts[]`，每元素带 `fact_id`） |
| `deck_claims` | ✅ | string | deck 声明 JSON 路径（含 `claims[]`，每元素带 `fact_id` + 可选 `evidence_type`） |

## 执行
本工具内置判定逻辑：
1. 从 source_analysis 提取合法 fact_id 集合。
2. 逐一检查 deck_claims：`fact_id` 不在合法集合 → untraced。
3. `evidence_type == "imagegen"` → 违规（ImageGen 文本不算证据）。

## 输出
返回 JSON，`detail.untraced_claims` + `detail.imagegen_evidence` + `detail.violations[]`（去重后的违规 fact_id）。

## 门控规则
- **通过条件**：无 untraced claims 且无 imagegen-evidence 声明。
- 不虚构市场数据/增长/排名/调研结果。
- 所有事实必须 trace 到源材料。

## 复用的基础脚本
本工具内置逻辑；源数据来自 `references/source-analysis.md` 阶段的证据清单。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-anti-fabrication` |
| MCP | `cyberppt_validate_anti_fabrication` |