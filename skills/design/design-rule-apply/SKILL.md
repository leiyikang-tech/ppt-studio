# 设计规则套用 (CAP-DR-001~004)

## 定位
把 `ai-design-skills/landing-page-design`（github.com/elayadesign/ai-design-skills）的落地页设计规则，作为确定性、可运行的断言与决策注入 ppt-studio：生成前选对布局类型，生成中按视觉系统（字体/间距/圆角/暗色背景/图标）自查，生成后做内容保真闸（反 AI 味/假数字/占位符），并提供机器可读规则库供其它工具消费。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `intent` | 视场景 | string | 页/单页的目标描述（free-text） |
| `signals` | ❌ | string[] | 上下文信号（screenshot/education/waitlist/vs/alternative…） |
| `traffic` | ❌ | string | search / ads / social / email |
| `spec` | CAP-DR-002 | string | 生成 spec.json 路径（slides[] 可声明 `designrule` 字段） |
| `copy` / `items` / `heading` | CAP-DR-003 | 见下 | 待审计的文案；`items` 为 `{text, cta?, id?}` 对象列表 |

## 执行
按工具调用，等价命令行：
```bash
# CAP-DR-001 布局选择（生成前）
python3 scripts/mcp_designrule.py call --tool cyberppt_design_rule_pick_layout \
  --args '{"intent":"转化型落地页","signals":["waitlist"],"traffic":"email"}'

# CAP-DR-002 视觉断言（生成中自查 spec）
python3 scripts/mcp_designrule.py call --tool cyberppt_design_rule_check_visual \
  --args '{"spec":"deck.spec.json"}'

# CAP-DR-003 内容保真闸（生成后审计文案）
python3 scripts/mcp_designrule.py call --tool cyberppt_design_rule_check_content \
  --args '{"copy":["Trusted by 47.2% of teams"]}'

# CAP-DR-004 规则库转储（供其它工具消费）
python3 scripts/mcp_designrule.py call --tool cyberppt_design_rule_dump_rulebank --args '{}'
```

## 输出
- CAP-DR-001：`selected` 布局键 + `reason` + `intent_score` + 候选排序 + 标题公式建议。
- CAP-DR-002：`violations[]`（B1 字号刻度/禁止字体/斜体/超粗，B2 间距 Token，B3 圆角，B4 暗色背景/边框/渐变，B5 标题宽度，B6 图标），`violation_count`，`passed`。
- CAP-DR-003：`violations[]`（B8 套话/占位品牌/John Doe/假整数数字/感叹号/句内连字符，A5 通用 CTA），`violation_count`，`passed`。
- CAP-DR-004：机器可读规则库对象（typography/spacing/corner_radius_px/dark_background_whitelist/hero/icons/content）。

## 门控规则
- CAP-DR-002/003：存在任何 violation 即 `passed=false`；`passed=false` 时不得直接进入生成本体，须先修正。
- 所有字号必须落在 Tailwind 字号刻度；间距必须落在 Token 表；圆角必须落在 Tailwind 圆角集——绝不允许任意值（与 ai-design-skills 反模式一致）。
- 暗色背景仅允许白名单 6 色；禁止背景渐变、单边边框、斜体、超粗黑；禁 Material 图标集。
- CAP-DR-003 优先放过有机数据（`47.2%`、`$99.00`）；仅整数统计（`100%`、`50%`）判为可疑。

## 复用的基础脚本
`scripts/mcp_designrule.py`（_tool_pick_layout、_tool_check_visual、_tool_check_content、_tool_dump_rulebank；规则库常量编码自 ai-design-skills/landing-page-design Part A/B）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/design-rule-apply` |
| MCP | `cyberppt_design_rule_pick_layout` / `_check_visual` / `_check_content` / `_dump_rulebank` |