# 内容锁验证 (CAP-CT-008)

## 定位
验证 slide_content_lock 的哈希链——对比锁中记录的源 outline SHA256 与实际源 outline，检测内容是否在锁定后被改动。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `lock` | ✅ | string | slide_content_lock JSON 路径 |

## 执行
本工具读取 lock，若含 `source_outline` 且存在，计算其 SHA256 与 `source_outline_sha256` 比对。

## 输出
返回 `detail.valid` + `detail.slide` + `detail.locked`。

## 门控规则
- **通过条件**：`locked=true` 且源 outline 哈希一致（源不存在则跳过哈希比对）。
- 源 outline 被篡改 → 哈希不一致 → `passed=false`。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/content-lock-validate` |
| MCP | `cyberppt_validate_content_lock` |