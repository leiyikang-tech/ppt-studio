# GraphViz 渲染 (CAP-DG-010)

## 定位
通过 Kroki 渲染 GraphViz 源码为图。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `src` | ✅ | string | GraphViz 源码 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_render_graphviz --args '{"src":"digraph G {A->B}"}'
```

## 输出
返回 `detail.engine="graphviz"` + `detail.renderer="kroki"`。

## 门控规则
- src 非空，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-graphviz` |
| MCP | `cyberppt_render_graphviz` |