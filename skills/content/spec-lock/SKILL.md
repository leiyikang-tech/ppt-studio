# Spec Lock (CAP-CT-004)

## 定位
锁定生成规格（canvas + style + divergence）——对规格 JSON 生成 SHA256 锁，使下游任何偏离锁定的规格都会被拒绝。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `spec` | ✅ | string | 规格 JSON 路径 |
| `out` | ✅ | string | 输出 spec-lock JSON 路径 |

## 执行
本工具读取 spec JSON，计算 SHA256，生成锁定文件。

## 输出
生成 `cyberppt.spec_lock.v1` JSON，含 `spec_sha256` + `canvas/style/divergence` + `locked=true`。返回 `detail.out` + `detail.spec_sha256`。

## 门控规则
- spec 必须存在，否则 `passed=false`。
- 锁定后任何规格偏离（canvas/style/divergence 被改）→ 哈希不匹配 → 阻断。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/spec-lock` |
| MCP | `cyberppt_lock_spec` |