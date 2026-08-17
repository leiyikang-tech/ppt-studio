# 组件签名验证 (CAP-CT-009)

## 定位
验证 blueprint_component_signature 的锁定状态——确认蓝图组件已被 SHA256 签名锁定，防止重建时组件类型漂移。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `signature` | ✅ | string | blueprint_component_signature JSON 路径 |

## 执行
本工具读取 signature，校验 `locked` 状态与组件列表。

## 输出
返回 `detail.valid` + `detail.slide` + `detail.components`。

## 门控规则
- **通过条件**：`locked=true`。
- 未锁定（locked=false）→ `passed=false`。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/component-signature-validate` |
| MCP | `cyberppt_validate_component_signature` |