# html-ppt 设计系统转可编辑 PPTX (CAP-HT-001~005)

## 定位
**模板/设计系统集成** — 把第三方 `third_party/html-ppt`（lewis, MIT）的 36 主题 × 15 完整 deck × 31 单页设计系统，经确定性引擎转成**可编辑原生 PPTX**（零 `p:pic` 位图贴图），复刻其设计语义（卡片/指标/药丸/渐变标题）而非像素截图。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `deck` | ✅(render_deck) | string | 完整 deck 模板名（pitch-deck / tech-sharing / product-launch / weekly-report / presenter-mode-reveal / ...） |
| `layout` | ✅(render_layout) | string | 单页布局名（cover / kpi-grid / comparison / timeline / ...） |
| `theme` | — | string | 主题名（corporate-clean / dracula / cyberpunk-neon / neo-brutalism / swiss-grid / ...，默认 corporate-clean） |
| `out` | ✅ | string | 输出 `.pptx` 路径 |

## 执行
```
选取 deck/theme → html_ppt_engine 解析 HTML 语义块 + 主题 token → 原生 OOXML 形状 → svg_pptx_editable 组装 → 可编辑 .pptx
```
经 `scripts/mcp_htmlppt.py` 的 `cyberppt_htmlppt_*` 工具执行：

1. `cyberppt_htmlppt_list_themes`（CAP-HT-001）→ 列出可用主题。
2. `cyberppt_htmlppt_list_decks`（CAP-HT-002）→ 列出可用 deck 模板 + 单页布局。
3. `cyberppt_htmlppt_theme_spec`（CAP-HT-004）→ 查看某主题的设计 token（颜色/字体/圆角）。
4. `cyberppt_htmlppt_render_deck`（CAP-HT-003）→ 完整 deck + 主题 → 可编辑 PPTX。
5. `cyberppt_htmlppt_render_layout`（CAP-HT-005）→ 单页布局 + 主题 → 可编辑 PPTX。

```bash
python3 scripts/mcp_htmlppt.py call --tool cyberppt_htmlppt_render_deck \
  --args '{"deck":"pitch-deck","theme":"corporate-clean","out":"deck.pptx"}'
```

## 输出
- 可编辑 `.pptx` 文件：每个卡片/标题/指标/药丸都是**原生形状 + 可编辑文本运行**，无 `p:pic`（`detail.pictures == 0`）。
- `detail`：`{out, slides, shapes, skipped, deck, theme, engine:"html-ppt", editable:true}`。
- 16:9 画布（13.333×7.5 in），主题 token 精确复刻（含深色/浅色主题）。

## 门控规则
- **可编辑硬门**：产出必须零 `p:pic`（位图贴图）；所有文字为原生文本运行，禁止栅格化。由 `validate_pptx.py` 复核 `PICTURE=0`。
- **主题忠实**：背景/表面/强调色/边框/文本层级严格取自所选主题 CSS token，不自行配色。
- **越界守卫**：所有形状须落在 16:9 画布内（`build_deck` 自适应压缩卡片/指标网格高度），`validate_pptx` 的 `SHAPE_OUTSIDE_SLIDE` 为 0。
- **真实引擎原则**：不可解析的 slide 如实标记 `skipped`，不得伪造成功；`passed=false` + 原因。
- **安全**：主题/deck/layout 名经白名单 `resolve().is_relative_to()` 校验，杜绝路径穿越。

## 复用的基础脚本
- `third_party/html-ppt/`（主题 CSS + deck 模板，MIT，vendored 子模块）。
- `scripts/html_ppt_engine.py`（主题 token 解析 + HTML 语义块→原生 OOXML）。
- `scripts/svg_pptx_editable.py`（可编辑 deck 组装：master/layout/theme 骨架复用）。
- `scripts/mcp_common.py`（MCP 基建：双形态、dispatch 边界、安全路径）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/htmlppt` |
| MCP | `cyberppt_htmlppt_list_themes` / `_list_decks` / `_theme_spec` / `_render_deck` / `_render_layout`（mcp_htmlppt.py） |