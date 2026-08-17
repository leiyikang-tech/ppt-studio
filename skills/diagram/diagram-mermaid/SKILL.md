# Mermaid 渲染 (CAP-DG-008)

## 定位
把 Mermaid 源码经**本地真解析**渲染为真实 SVG 流程图（零依赖）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `src` | ✅ | string | Mermaid 源码（`graph TD; A-->B`） |
| `output` | — | string | 输出 SVG 路径（提供则产出真实文件） |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_render_mermaid --args '{"src":"graph TD; A-->B; B-->C","output":"/tmp/m.svg"}'
```

## 输出
提供 output → `detail.real_svg=true` + `output` + `nodes`（真实 SVG）。src 不可解析 → `passed=false` + error。

## 门控规则
- src 非空；若 output 提供则须可解析出 graph 节点/边。
- Kroki 不再是渲染后端（本地 stdlib 解析）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-mermaid` |
| MCP | `cyberppt_render_mermaid` |