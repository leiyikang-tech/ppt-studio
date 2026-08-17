# 图表 SVG 导出 (CAP-DG-005)

## 定位
导出图表为 SVG，支持 slide-16x9 版式（可直接嵌入 PPT）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `slide_16x9` | — | boolean | 是否用 16:9 幻灯片版式（默认 false） |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_export_diagram_svg --args '{"slide_16x9":true}'
```

## 输出
返回 `detail.format="svg"` + `detail.slide_16x9` + `detail.plan_ready`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-export-svg` |
| MCP | `cyberppt_export_diagram_svg` |