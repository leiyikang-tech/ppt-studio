# 数据类标签 (CAP-CT-002)

## 定位
为数据项标注语义类别——fact/estimate/assumption/projection/derived，使下游能区分"已验证事实"与"推断/假设"，支撑内容分歧谱系决策。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `data` | ✅ | string | 数据项 JSON 路径（含 `items[]` 或裸数组） |

## 执行
本工具内置分类逻辑：
- 数字/布尔 → fact
- 含 estimate/预计/~ 等 → estimate
- 含 assume/假设/if 等 → assumption
- 含 project/目标/预测 等 → projection
- 其余 → fact

## 输出
返回 `detail.classified[]`，每项附 `class` 标签。

## 门控规则
- data 必须为数组，否则 `passed=false`。
- 分类标签支撑内容分歧谱系（CAP-CT-003）——fact 必须 Stay close，assumption 可 free。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/data-classify` |
| MCP | `cyberppt_classify_data` |