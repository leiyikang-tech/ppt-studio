# 信息图编辑 (CAP-IG-008)

## 定位
验证信息图编辑操作是否合法——允许 retitle / recolor / swap-template / update-data。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `action` | ✅ | string | retitle / recolor / swap-template / update-data |
| `target` | — | string | 编辑目标 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_edit_infographic --args '{"action":"retitle","target":"t"}'
```

## 输出
返回 `detail.action` + `detail.valid`。

## 门控规则
- action 必须属于允许集合，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-edit` |
| MCP | `cyberppt_edit_infographic` |