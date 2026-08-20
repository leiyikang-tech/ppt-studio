# Hero 文字渐变安全选色 (CAP-DR-005)

## 定位
从 Aura 渐变库为 hero 文字选取对比安全的渐变端点色（仅用于文字，背景保持 flat——B4 约束）。保留渐变主色相，对比度不足时兜底中性端（深底#e8e8e8 / 浅底#2e2e2e）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `gradient_id` | ✅ | string | Aura 渐变 id |
| `background_mode` | — | string | dark / light（默认 dark） |
| `min_contrast` | — | number | WCAG 最小对比（默认 3.0） |
| `index` | — | string | 可选渐变库 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_designrule.py call --tool cyberppt_design_rule_hero_text_gradient --args '{"gradient_id":"arctic-frost","background_mode":"dark"}'
```

## 输出
返回 `detail.endpoints[]`（2 个端点）+ `detail.contrast_ratios[]` + `detail.compliant` + `detail.reference`。

## 门控规则
- gradient_id 必填；background_mode 仅 dark/light。
- 端点按背景亮度方向排序（dark→亮优先，light→暗优先）；对参考背景对比 < min 的端点被中性端替换。
- **B4 约束**：只产出文字渐变，幻灯片背景必须平铺（绝不把该渐变当背景）。

## 复用的基础脚本
`scripts/mcp_designrule.py`（设计规则域；根植于 httpt-studio B 系列视觉规则 B5 hero text gradient）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/hero-text-gradient` |
| MCP | `cyberppt_design_rule_hero_text_gradient` |