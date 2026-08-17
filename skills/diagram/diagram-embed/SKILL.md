# 图表→PPTX 嵌入 (CAP-DG-014)

## 定位
把图表 SVG 以**原生可编辑形状**嵌入 PPTX（rect→prstGeom、path→custGeom、text→可编辑文本体）——不是扁平化图片。

## 输入
| 参数 | 必填 | 说明 |
|------|------|------|
| `svg` | 否 | 图表 SVG 内容字符串；提供时输出可编辑形状 |
| `x`/`y` | 否 | 嵌入框左上角（英寸，默认 0.5/0.5） |
| `w`/`h` | 否 | 嵌入框尺寸（英寸，默认 6.0/4.0） |
| `name` | 否 | 无 SVG 时的占位名 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_embed_diagram \
  --args '{"svg":"<svg ...>","x":1.0,"y":1.0,"w":4.0,"h":2.0}'
```

## 输出
- 提供 `svg` → `detail.mode="editable-shapes"`，`detail.editable_shapes=N`，`detail.ooxml` 为可编辑 `p:sp`（无 `p:pic`）
- 未提供 `svg` → `detail.mode="picture-placeholder"`（仅占位）

## 门控规则
- 提供 SVG 时，产出必须是可编辑 `p:sp` 原生形状，禁止 `p:pic`。

## 复用的基础脚本
`scripts/mcp_diagram.py` + `scripts/svg_pptx_editable.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-embed` |
| MCP | `cyberppt_embed_diagram` |