# 思维导图交互编辑 (CAP-MM-002)

## 定位
验证思维导图节点操作——add-node / remove-node / retitle / collapse / expand。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `action` | ✅ | string | add-node / remove-node / retitle / collapse / expand |
| `node` | — | string | 目标节点 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_edit_mindmap --args '{"action":"add-node","node":"X"}'
```

## 输出
返回 `detail.action` + `detail.valid`。

## 门控规则
- action 必须属于允许集合，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/mindmap-edit` |
| MCP | `cyberppt_edit_mindmap` |