# 海报渐变背景 (CAP-PS-006)

## 定位
把 Aura 渐变按原始渲染模型渲染为多层 `mix-blend-mode` + 高斯模糊的全幅矢量 SVG（海报/封面背景图）。忠实复现 blend+blur 雾感（路线 B），区别于可编辑 `gradFill`（无法还原混合模糊）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `gradient_id` | ✅ | string | Aura 渐变 id |
| `width` | — | integer | SVG 宽（默认 1920） |
| `height` | — | integer | SVG 高（默认 1080） |
| `output` | — | string | 可选 SVG 输出路径 |
| `index` | — | string | 可选渐变库 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_poster_gradient_background --args '{"gradient_id":"aurora-borealis","output":"bg.svg"}'
```

## 输出
返回 `detail.svg`（或 `detail.svg_path`）+ `detail.layers` + `detail.fidelity`（"full (blend modes + gaussian blur)"）+ `detail.editable_text`（false）。

## 门控规则
- gradient_id 必填；width/height 须为正数。
- base 色置于最底层 `<rect>`；每层 `<g>` 带 `mix-blend-mode`；模糊半径按 Aura `scaleBlurFull`（blur×3.6，≤260px）缩放到桌面容量。
- 该资产是**背景图**（矢量，可再渲染 PNG / 插入 PPTX/PDF 背景），非 PPTX 原生可编辑渐变——需要可编辑色板请用 CAP-GR-003。

## 复用的基础脚本
`scripts/mcp_media.py`（地基：海报/插画域；渐变库数据见 assets/gradients/gradients.json）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/poster-gradient-background` |
| MCP | `cyberppt_poster_gradient_background` |