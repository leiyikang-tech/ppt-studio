# 可编辑 Deck 构建 (CAP-CG-011)

## 定位
一页一 SVG，把每页的矢量内容全部编译为**原生可编辑形状**（rect→prstGeom、path→custGeom、text→可编辑文本体）组装成整个 PPTX —— 全程零 `p:pic` 位图。这是满足"双硬门控·可编辑"的 deck 级能力。

## 输入
| 参数 | 必填 | 说明 |
|------|------|------|
| `slides` | 是 | `[{name, svg}]`；每项一个 SVG → 一页可编辑幻灯片（自动铺满 16:9 画布） |
| `out` | 是 | 输出 `.pptx` 路径 |

## 执行
```bash
python3 scripts/mcp_generation.py call --tool cyberppt_build_editable_deck \
  --args '{"slides":[{"name":"arch","svg":"<svg ...>"}],"out":"out.pptx"}'
```

## 输出
`detail.mode="editable-shapes"`，`detail.editable_shapes=N`（全为可编辑 `p:sp`）、`detail.slides`、`detail.out`。

## 门控规则
- 每页产出的形状必须是可编辑 `p:sp`，deck 内禁止 `p:pic`。
- `slide[i]` 必须提供 SVG 内容（自动剥离 `<?xml?>`/注释前缀后校验）。

## 复用的基础脚本
`scripts/mcp_generation.py` + `scripts/svg_pptx_editable.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/edit-deck` |
| MCP | `cyberppt_build_editable_deck` |