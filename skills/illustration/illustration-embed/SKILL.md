# 插图嵌入 (CAP-IL-006)

## 定位
把插图 SVG 以**原生可编辑形状**嵌入 PPTX（矢量 SVG 源 + 透明背景，非扁平化图片）。

## 输入
| 参数 | 必填 | 说明 |
|------|------|------|
| `svg` | 否 | 插图 SVG 内容字符串；提供时输出可编辑形状 |
| `x`/`y` | 否 | 嵌入框左上角（英寸，默认 0.5/0.5） |
| `w`/`h` | 否 | 嵌入框尺寸（英寸，默认 6.0/4.0） |
| `name` | 否 | 无 SVG 时的占位名 |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_embed_illustration \
  --args '{"svg":"<svg ...>","x":0.5,"y":0.5,"w":6.0,"h":4.0}'
```

## 输出
- 提供 `svg`（SVG.chat NL2SVG 矢量）→ `detail.mode="editable-shapes"`，`detail.ooxml` 为可编辑 `p:sp`（无 `p:pic`）
- 未提供 `svg`（或来自图像模型的位图插图 → 属媒体例外）→ `detail.mode="picture-placeholder"`

## 门控规则
- 矢量 SVG 必须产出可编辑 `p:sp`；位图插图（图像模型输出）允许 `p:pic`——那图片本身就是交付物。

## 复用的基础脚本
`scripts/mcp_media.py` + `scripts/svg_pptx_editable.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/illustration-embed` |
| MCP | `cyberppt_embed_illustration` |