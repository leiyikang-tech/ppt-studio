# Markdown→思维导图 (CAP-MM-001)

## 定位
从 Markdown 标题结构构建思维导图（Markmap 引擎）——`#` 层级映射思维导图节点。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `markdown` | ✅ | string | Markdown 源码 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_create_mindmap --args '{"markdown":"# Root\n## A\n## B"}'
```

## 输出
返回 `detail.nodes` + `detail.engine="markmap"` + `detail.editable`。

## 门控规则
- markdown 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/mindmap-from-markdown` |
| MCP | `cyberppt_create_mindmap` |