# 统一图表 API (CAP-DG-007)

## 定位
通过统一 Kroki API 渲染图表——支持 mermaid / plantuml / graphviz / d2 / bpmn / erd。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `engine` | ✅ | string | mermaid / plantuml / graphviz / d2 / bpmn / erd |
| `src` | ✅ | string | 图表源码 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_render_diagram --args '{"engine":"plantuml","src":"@startuml"}'
```

## 输出
返回 `detail.engine` + `detail.renderer="kroki"` + `detail.src_scale`。

## 门控规则
- engine 必须合法；src 非空，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`（KROKI_ENGINES）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-render` |
| MCP | `cyberppt_render_diagram` |