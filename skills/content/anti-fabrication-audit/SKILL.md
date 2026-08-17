# 反编造审计 (CAP-CT-009)

## 定位
审计整份 deck 的编造风险——检查声明是否有 fact_id 引用、是否把 ImageGen 内容当作证据，识别 unreferenced_data / imagegen_as_evidence 等风险。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `manifest` | ✅ | string | slide manifest JSON 路径 |
| `sources` | ✅ | array[string] | 源材料路径列表（非空） |

## 执行
本工具遍历 manifest 的 slides 声明：
- `claim` 无 `fact_id` → unreferenced_data 风险。
- `claim.evidence_type == "imagegen"` → imagegen_as_evidence 风险。

## 输出
返回 `detail.fabrication_risks[]` + `detail.risk_count`。

## 门控规则
- **通过条件**：无任何编造风险（risk_count == 0）。
- manifest 或 sources 缺失 → `passed=false`。
- 所有事实必须 trace 到源材料；ImageGen 文本/数字永不算证据。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/anti-fabrication-audit` |
| MCP | `cyberppt_audit_anti_fabrication` |