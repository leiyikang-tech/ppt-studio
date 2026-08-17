# 信息图嵌入 (CAP-IG-009)

## 定位
把信息图 SVG 以**原生可编辑形状**嵌入 PPTX（以 SVG 源变换编译为可编辑 `p:sp`），保持可编辑、不扁平化。

## 输入
| 参数 | 必填 | 说明 |
|------|------|------|
| `svg` | 否 | 信息图 SVG 内容字符串；提供时输出可编辑形状 |
| `x`/`y` | 否 | 嵌入框左上角（英寸，默认 0.5/0.5） |
| `w`/`h` | 否 | 嵌入框尺寸（英寸，默认 6.0/4.0） |
| `name` | 否 | 无 SVG 时的占位名 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_embed_infographic \
  --args '{"svg":"<svg ...>","x":0.5,"y":0.5,"w":6.0,"h":4.0}'
```

## 输出
- 提供 `svg` → `detail.mode="editable-shapes"`，`detail.ooxml` 为可编辑 `p:sp`（无 `p:pic`）
- 未提供 `svg` → `detail.mode="picture-placeholder"`

## 门控规则
- 提供 SVG 时，产出必须是可编辑 `p:sp`，禁止 `p:pic`。

## 复用的基础脚本
`scripts/mcp_infovisual.py` + `scripts/svg_pptx_editable.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-embed` |
| MCP | `cyberppt_embed_infographic` |