# 从零生成 PPTX (CAP-CG-002)

## 定位
编排完整 PPTX 生成流程——读取 stage-1 outline manifest，编排出可编辑的原生 PPTX（封面/内容/结尾页）。走 4 路由之一分发。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `outline` | ✅ | string | stage-1 outline manifest JSON 路径（含 `slides[]`） |
| `out` | ✅ | string | 输出 PPTX 路径 |
| `mode` | ❌ | string | 路由：generate / create-template / fill-native / enhance-native，默认 generate |
| `gate_out_dir` | ❌ | string | 可选：高保真门控包输出目录（产出 content_lock / component_signature / manifest，供 `validate_pptx.py --strict` 校验） |

## 执行
调用底层 `scripts/mcp_generation.py` 的生成管线，等价命令行：
```bash
python3 scripts/mcp_generation.py call --tool cyberppt_generate_pptx --args '{"outline":"<o.json>","out":"<deck.pptx>","mode":"generate","gate_out_dir":"<gates/>"}'
```

## 输出
生成真实、可打开的 PPTX（zipfile 组装完整 OOXML，含 theme/slideMaster/slideLayout/原生 sp/txBody 可编辑形状 + 完整 rels 链）。返回 `detail.out` + `detail.slide_count` + `detail.route`；传入 `gate_out_dir` 时另返回 `detail.gate_package` + `detail.gate_slides`。

## 门控规则
- 每个 slide 渲染为原生文本框形状（`<a:txBox>`），非图片。
- outline 必须含 `slides[]` 且非空，否则 `passed=false`。
- 高保真交付需 `gate_out_dir` 产出门控包后过 `validate_pptx.py --strict --manifest --visual-qa`（CAP-QG-002）方可交付；real 渲染证据（blueprint/ppt 渲染图）由独立渲染比对管线补齐。

## 复用的基础脚本
`scripts/mcp_generation.py`（`_build_package` / `_slide_from_outline`）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/generate` |
| MCP | `cyberppt_generate_pptx` |