# anti-slop 功能描述 + 作为 ppt-studio 互补元素的设计与实现

> **文档定位**：本文档双向服务——
> 1. 完整描述 `anti-slop`（`/root/work/office/anti-slop`）的 `antislop-pptx` 技能能力（功能描述部分）；
> 2. 论证 `antislop-pptx` 与 `ppt-studio`（`/root/work/office/ppt-ecosystem/ppt-studio`）的互补关系，并给出已在 ppt-studio 中落地的具体实现（设计与实现部分）。

---

## 第一部分 · anti-slop / antislop-pptx 功能描述

### 1. 项目是什么

**anti-slop** 是"反 AI 味"规则的能力仓库。核心是 `antislop.md`（web UI 规则 R-01..R-38）加一组 additive 子技能，以 Markdown `SKILL.md` 形态分发，由 AI 编程智能体在生成时解释执行。它是**过滤器，不是风格指南**——不规定颜色/字体/版式，而是拒绝"没有目的的技巧"，并要求活力和明确性。

### 2. 核心技能：antislop-pptx

`antislop-pptx` 是把 core 的机制从响应式 web UI 迁移到**固定画布静态设计**（PPT/海报/信息图）的 additive 技能，源真相在根 `antislop-pptx.md`，规则编号 **P-01..P-17**，三层级加三拨盘加交付门。

#### 三层级规则
| 层级 | 规则 | 含义 |
|---|---|---|
| **Hard Gate**（绝对） | P-01..P-10 | 单页单焦点 / 无 em dash·无 AI 词 / 承诺必存在 / 禁 script 补丁 / 不溢出 / 超链接真实 / 数据真实 / 对比度 AA / 真实占位 / 方向必需 |
| **Purpose-Gate**（技巧需理由） | P-11..P-16 | 渐变/阴影/光晕、透明/圆角、图标箭头、图表、动效、插画——允许但有剂量上限，理由必须写下来 |
| **Quality Locks**（一致性） | P-17 | 单一身份、配色预算（≤2-3 核心 + 1 强调）、节奏一致、每个决策一行动理由 |

#### 三拨盘（liveliness）与交付门
- **ENERGY / RHYTHM / MOTION** 三个拨盘，每个三级（1-3，而非 10），使"活力"可被模型与审查者可靠判定。
- **Delivery Gate**：交付前 PASS/FAIL 自查，任何 FAIL 不交付。

### 3. 机制本质

antislop-pptx 是**生成侧软约束**：它指导 AI *在生成时*避免坏决策。它不含任何代码，是规则文档。它自己声明（见 `Relationship to the Core` 段）那些规则"read together with the core"由智能体解释执行——**没有确定性的校验器**。这正是与 ppt-studio 互补的接口点。

### 4. 反 AI 味机器可校验子集

P-01..P-17 中，以下可被程序化判定（其余如"阅读顺序""叙事节奏"是主观的，需要 AI 判断）：

| P-XX | 机器可校验点 |
|---|---|
| P-01 | 每页是否声明唯一焦点 |
| P-02 | 文案是否含 em dash / AI 套话（已由 `check_content` 覆盖） |
| P-08 | 前景/背景对比度是否达 WCAG AA |
| P-15 | 拨盘值是否合法、且与声明自洽 |
| P-17 | 活跃配色是否超预算 |

---

## 第二部分 · 与 ppt-studio 的互补设计与实现

### 5. 互补定位（同一硬币的两面）

| 维度 | antislop-pptx（规范侧） | ppt-studio（实现侧） |
|---|---|---|
| 本质 | 纯 Markdown 规则（what/why） | Python MCP 可执行工具层（how/verify） |
| 载体 | `antislop-pptx.md` / `SKILL.md` | `mcp_*.py` 工具（`mcp_designrule.py`） |
| 领域 | 固定画布设计方法论 | PPT 全覆盖：质量门控/生成/模板/专精域 |
| 验证 | 无（纯文本，交付门靠 AI 自查） | 确定性工具 + unittest 断言 |
| 反 AI 味 | P-02/P-07/P-09 文案与数据约束 | CAP-DR-003 `check_content` + CAP-CT 反编造 |

两套规则高度同构：antislop-pptx 定义"该做成什么样、为什么"，ppt-studio 定义"怎么程序化做出来、怎么断言对"。互补把 antislop-pptx 的**可机器判定子集喂给 ppt-studio 落地为可测试工具**，把不可判定的（单页语义、叙事）留在规则文档让 AI 执行——O一对一映射，规则源与工具不漂移。

### 6. 互补实现设计

遵循 ppt-studio 既有模式（`mcp_designrule.py` 集成 ai-design-skills 先例），对 `mcp_designrule.py` **扩展**，而非新建模块——因为 antislop-pptx 与 ai-design-skills 是同一设计规则域（DR），共用该 MCP server。

#### 6.1 `mcp_designrule.py` 新增 `CAP-DR-006`：antislop spec 门控
| 能力码 | 工具名 | 编码来源 | 功能 |
|---|---|---|---|
| **CAP-DR-006** | `cyberppt_design_rule_antislop_spec` | P-01/P-08/P-15/P-17 | 对生成 spec 的 antislop P-XX 断言器：焦点声明完整性 / 前景-背景对比度 AA / 拨盘合法性 / 活跃配色预算；输出每条违例带 `P-XX` 引用 |

顶层 `antislop` 块（spec 可选声明）：
```json
{
  "antislop": {
    "dials": {"ENERGY": 2, "RHYTHM": 3, "MOTION": 1},
    "palette": {"core": ["#050052", ...], "accent": ["#FFE600"], "neutral": [...]}
  },
  "slides": [{"id": 1, "designrule": {"focal": "headline", "foreground": "...", "background": "...", "accent": "...", "on_accent": "..."}}]
}
```

#### 6.2 `mcp_orchestrate.py` CONSTRAINTS 新增拨盘反模式（CAP-OR-005）
- `dials-mismatch`：声明的 ENERGY/RHYTHM/MOTION 与幻灯片结构自相矛盾的文本信号。
- `dials-absent`：生成计划未声明三拨盘（P-10 要求生成前设置拨盘）。

#### 6.3 `dump_rulebank`（CAP-DR-004）输出 P-XX 映射
`cyberppt_design_rule_dump_rulebank` 的 `detail["antislop"]` 段输出 `ANTISLOP_RULES`（P-XX → tier/title/machine_checkable）+ 配色预算 + 对比度最小值 + 拨盘档位，作为**机器可读的规则源真相对齐**，供下游消费并防止两套规则漂移。

### 7. 落地的实现（ppt-studio 仓库已完成的修改）

> 执行结果，位于 ppt-studio 仓库。

- `scripts/mcp_designrule.py`：
  - 新增模块常量 `ANTISLOP_RULES`（P-XX 权威映射，单一来源）、配色预算、WCAG 对比度最小值、拨盘档位。
  - 新增 `_tool_antislop_spec`（CAP-DR-006）+ helpers `_collect_color_pairs` / `_collect_slide_accents` / `_collect_slide_colors`。
  - `_tool_dump_rulebank` 增补 `antislop` 段。
  - 注册进 `TOOLS` / `IMPL`。
- `scripts/test_designrule.py`：更新 registry 断言 5→6，新增 `TestAntislopSpec`（含双形态 in-proc vs CLI）。
- `scripts/mcp_orchestrate.py`：CONSTRAINTS 新增 `dials-mismatch` / `dials-absent`。
- `scripts/test_orchestrate.py`：新增两个 dials 约束测试。
- `extract_capability_status.py` / `docs/实现状态矩阵.md`：重跑同步（若映射现状含 CAP-DR-006）。

校验命令：
```bash
python scripts/test_designrule.py                    # -v
python scripts/test_orchestrate.py -v
python scripts/mcp_designrule.py list-tools          # 6 工具
python scripts/mcp_designrule.py call --tool cyberppt_design_rule_antislop_spec --args '{"spec":"..."}'
python scripts/extract_capability_status.py          # 刷新矩阵
```

### 8. 后续演进（可选）

- 把 P-08 对比度并入 `validate_pptx.py` strict QA 的整稿扫描（当前 CAP-DR-006 只做 spec 声明对）。
- 把三拨盘作为顶层 spec 字段喂给 `cyberppt-gen.mjs`（PptxGenJS），让 `dials-absent` 门控接生成前校验。
- 在 anti-slop 的 `antislop-pptx.md` 增补"机器落地"交叉引用段（已加，见 `Relationship to CAP-DR`），反之亦然。