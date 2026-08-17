# Mermaid 导入重绘 (CAP-DG-004)

## 定位
导入 Mermaid 图并**重绘**（非转换）为编辑级图表，保留结构、提升视觉质量。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `mermaid` | ✅ | string | Mermaid 源码 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_import_mermaid_diagram --args '{"mermaid":"graph TD; A-->B"}'
```

## 输出
返回 `detail.mode="redraw-not-convert"` + `detail.src_scale`。

## 门控规则
- mermaid 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-import-mermaid` |
| MCP | `cyberppt_import_mermaid_diagram` |