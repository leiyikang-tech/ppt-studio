# 模板套用 (CAP-TM-011)

## 定位
把已学习到的公司模板库应用到一个生成的 PPTX 上——重写主题（调色板/字体）、重部署 master/布局背景、注入公司媒体（logo/水印）并套用公司页式骨架。生成的内容文本与数据值保持不变。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `template_dir` | ✅ | string | 公司模板库（brand/style/layout/deck JSON + media/），可用 `CYBERPPT_TEMPLATE_DIR` 环境变量兜底 |
| `src` | ✅ | string | 要套用模板的目标 PPTX |
| `out` | ✅ | string | 输出 PPTX 路径 |
| `apply_bg` | ❌ | boolean | 是否重部署公司 master/布局背景（默认 true） |
| `inject_media` | ❌ | boolean | 是否每页注入公司 logo 媒体（默认 true） |
| `apply_layout` | ❌ | boolean | 是否把页面重指到公司版式骨架 cover/toc/body/closing（默认 false） |

## 执行
调用底层套用逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_apply_template --args '{"template_dir":"<templates/>","src":"<deck.pptx>","out":"<out.pptx>","apply_layout":true}'
```

## 输出
返回 `detail`：`palette_slots_changed` / `font_slots_changed` / `backgrounds_applied` / `media_staged` / `slides_injected` / `layouts_applied`，且 `content_untouched=true`。

## 门控规则
- template_dir 必须存在（含 JSON），src 必须存在，out 必填，否则 `passed=false`。
- 只改主题/背景/媒体/版式引用，绝不改写内容文本与数据。
- 版式投影只重指 `sldLayoutId` + 关系目标，不搬移文本运行——避免逆布局错位。

## 复用的基础脚本
`scripts/mcp_interface.py`（_tool_apply_template、_set_clr_scheme、_set_master_backgrounds、_stage_media、_inject_logo、_apply_layout_skeleton）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/template-apply` |
| MCP | `cyberppt_apply_template` |