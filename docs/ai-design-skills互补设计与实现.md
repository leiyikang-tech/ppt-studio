# ai-design-skills 功能描述 + 作为 ppt-studio 互补元素的设计与实现

> **文档定位**：本文档双向服务——
> 1. 完整描述 `ai-design-skills` 仓库的能力（功能描述部分）；
> 2. 论证 `ai-design-skills` 与 `ppt-studio`（`/root/work/office/ppt-ecosystem/ppt-studio`）的互补关系，并给出已在 ppt-studio 中落地的具体实现（设计与实现部分）。

---

## 第一部分 · ai-design-skills 功能描述

### 1. 项目是什么

**ai-design-skills** 是一个 MIT 许可的、纯 Markdown 的设计技能集合仓库。它为 AI 编码工具（Claude Code、Cursor、Codex、Windsurf、Cline 等）提供可复制的、自包含的设计规则文件（`SKILL.md`）。仓库本身零代码、零构建、零测试——全部是可被 AI 代理解释执行的规范文本，消费者把某个技能文件夹复制进自己工具的规则路径即可让该工具获得这套设计判断力。

### 2. 核心设计哲学

| 原则 | 说明 |
|---|---|
| **一技能 = 一文件夹 = 一 `SKILL.md`** | 每个技能是独立文件夹，内仅一个 `SKILL.md`，该文件即完整安装物 |
| **自包含，无兄弟耦合** | 一个技能绝不允许引用/依赖另一个技能文件夹——消费者只复制一个文件夹 |
| **可定制化集中区** | 每个技能的视觉值（字体/颜色/间距/动效）集中在文件底部一个可编辑区块，fork 分叉即可一键个性化整套技能 |
| **触发式 frontmatter** | `description` 写得宽泛且有触发导向，任何相关请求（即使不显式提设计/转化）都应触发该技能 |
| **规则层级边界** | 规则覆盖框架默认值，但用户显式 prompt 覆盖规则 |
| **反 AI 味** | 严禁 Lorem Ipsum、"John Doe"、占位品牌、整数假数字、AI 套话 |

### 3. 目录结构

```
ai-design-skills/
├── skills/                          # 技能集合
│   ├── AGENTS.md                    # 技能目录运维规则（如何新增/编辑）
│   └── landing-page-design/
│       └── SKILL.md                 # 当前唯一正式技能（403 行严格规则，范式来源）
├── AGENTS.md                        # 仓库级知识库
├── README.md                        # 安装说明 + 技能目录表
├── LICENSE                          # MIT
└── .gitignore
```

### 4. 核心技能：landing-page-design

这是仓库目前唯一、也是后续所有技能的范式。它是一套构建**高转化落地页**的完整系统，分两大部分：

#### Part A —— 策略与结构（先做）
| 模块 | 能力 |
|---|---|
| **A1 Intake** | 构建前必问：主行动/Offer/转化定义、ICP、三大反对理由、流量来源、证言材料、约束；无法回答则做合理假设并显式声明 |
| **A2 页面结构** | 首屏（标题/副标题/主 CTA/证言/视觉）→ 中段（问题/收益/三步/社会证明）→ 底部（FAQ/风险反转/最终 CTA） |
| **A3 布局选择** | A 经典 Hero / B 长文叙事 / C 极简转化 / D 对比页；需选一个并说明理由 |
| **A4 转化规则** | 信源匹配、单一主 CTA、先收益后功能、具体数字、降风险、反对理由成节 |
| **A5 文案** | 标题公式、CTA＝动词+所得、"Learn more/Submit" 禁用 |
| **A6 构建顺序** | 逐节 Hero→Benefits→How→Proof→FAQ→Final CTA，绝不整页重建 |
| **A7 SEO/AEO** | 广告页 noindex、常青页索引、FAQ 问答式做 AEO |
| **A8 陷阱清单** | 首屏多 CTA、模糊价值主张、无结局功能列表、证据埋在底部等 |

#### Part B —— 视觉系统（不可谈判的硬规则）
| 模块 | 能力 |
|---|---|
| **B1 排版** | 字体白名单（Geist/Manrope/Poppins/Geist Mono）+ 黑名单（Inter/Roboto/Arial/Open Sans/Helvetica）；禁斜体、禁 ultrabold；字号**必须**落在 Tailwind 刻度；禁句子内连字符；禁孤词（`text-wrap: balance/pretty`） |
| **B2 间距** | 严格 Token 表（0/2/4/8/12/16/24/32/40/48/64/80/96px），禁任意值 |
| **B3 圆角** | 仅 Tailwind 圆角；嵌套圆角公式 `内圆角 = 外圆角 − 间距`（结果须 >2） |
| **B4 边框背景** | 禁单边卡片边框、禁背景渐变；暗色背景白名单 `#000000 #181818 #1F1F1F #272727 #313131 #131209` |
| **B5 Hero** | 标题文字渐变（仅文字处允许，暗色 `#FFF→#9B9B9B`，亮色 `#000→#666`）、680px 最大宽度、有意义换行 |
| **B6 图标** | 白名单 Phosphor/Solar/Iconamoon；禁 Material Icons/Symbols |
| **B7 动效** | 全部物理缓动 `cubic-bezier(0.32,0.72,0,1)`；滚动揭示用 IntersectionObserver，禁裸 `window.addEventListener('scroll')` |
| **B8 内容真实感** | 禁 Lorem Ipsum、占位品牌、"John Doe"、整数假数字（用 `47.2%`、`$99.00`）、AI 套话（Elevate/Seamless/Unleash/Next Gen/Game changer/Delve/Tapestry/In the world of）、感叹号 |
| **B9 状态** | Hover/Active/Focus/Loading/Empty/Error 六态齐全；无死链 |
| **B10 上线要求** | 隐私条款、自定义 404、表单校验、跳转链接、Cookie、favicon、OG 标签、语义 HTML |
| **B11 Tagline 揭示节** | 必选大字标语区，随滚动逐词点亮 |

### 5. 应用场景

1. **技能注入**：复制 `SKILL.md` 进 Claude/Cursor/Codex/Windsurf/Cline 等工具的规则路径，让本地 AI 获得规范级设计判断。
2. **无终端/云端**：上传到 Claude.ai Project 或聊天附件，附注"请遵循此文件"。
3. **团队沉淀规范**：fork 仓库 + 修改底部视觉值区块，把公司品牌规范编码成可复用 AI 设计规则。
4. **改版现有站点**：由外部仓库 `elayadesign/redesign-skill`（`redesign-existing-projects`）承接，不在本仓库重建。

### 6. 反 AI 味清单（可直接被下游消费的核心资产）

价值断言可程序化的 B8 停用词与"真实性信号"，是后续与 ppt-studio 互补时最重要的输入之一：

- 停用词：`elevate / seamless / unleash / next gen / game changer / delve / tapestry / in the world of / learn more / submit / optimize / streamline`
- 占位品牌模式：`Acme Corp / Nexus / SmartFlow`
- 姓名占位：`John Doe / Jane Smith`
- 假数字信号：`99.99% / 50% / $100.00`（整数无误差尾数）

---

## 第二部分 · 与 ppt-studio 的互补设计与实现

### 7. 互补定位（不是竞争）

| 维度 | ai-design-skills（规范侧） | ppt-studio（实现侧） |
|---|---|---|
| 本质 | 纯 Markdown 规则（what/why） | Python MCP 可执行工具层（how/verify） |
| 载体 | `SKILL.md` 规则文件 | `mcp_*.py` 工具 + `SKILL.md` 双形态 |
| 领域 | 落地页设计方法论 | PPT 全覆盖：生成/质量门控/模板/17 专精域 |
| 验证 | 无（纯文本） | 17 道质量门控 + 渲染几何像素断言 + unittest |
| 反 AI 味 | B8 停用词/真实感清单 | CAP-CT 反编造溯源审计 |

两者是**同一硬币的两面**：`ai-design-skills` 定义"该做成什么样、为什么"，`ppt-studio` 定义"怎么程序化做出来、怎么断言对"。互补的核心价值，是把 `ai-design-skills` 的规则**喂给 ppt-studio 已有的质量门控与 html-ppt 渲染域去执行与验证**。

### 8. 互补实现设计

为让上述互补落到可运行、可测试、可复现，并严格遵循 ppt-studio 的既有模式（`mcp_htmlppt.py` 集成第三方设计系统的先例），实现方案是：**新建一个 ppt-studio 的 MCP 专精域 `mcp_designrule`（CAP-DR: Design Rule）**，把 `landing-page-design` 的可程序化规则编码为确定性工具。

#### 8.1 新增 MCP 模块 `scripts/mcp_designrule.py`

| 能力码 | 工具名 | 编码来源 | 功能 |
|---|---|---|---|
| **CAP-DR-001** | `cyberppt_design_rule_pick_layout` | A3 + A1 | 意图→落地页/单页布局选择器（Classic/Long-form/Minimal/Comparison），给出理由；供 html-ppt 主题/版式路由决策 |
| **CAP-DR-002** | `cyberppt_design_rule_check_visual` | B1–B7 | 对生成 spec 的可运行视觉断言器：字号 API 刻度、禁用字体/斜体/超粗、暗色背景白名单、间距 Token、禁单边边框、禁背景渐变、标题 680px 上限 |
| **CAP-DR-003** | `cyberppt_design_rule_check_content` | B8 + 文案规则 | 内容保真闸：AI 套话停用词 / 占位品牌 / John Doe / 假整数数字 / 句内连字符 / 感叹号；与既有 CAP-CT 反编造互补 |
| **CAP-DR-004** | `cyberppt_design_rule_dump_rulebank` | 全技能值 | 输出机器可读规则库（字体/间距/圆角/暗色色板/图标/CTA 公式），供其它工具（quality gate、html-ppt theme_spec）消费 |

设计约束（与 ppt-studio 一致）：**stdlib-only 硬线**、`mcp_common` 契约（`TOOLS` dict + `_tool_*` + `list-tools`/`call`/`serve`）、`_report`/`_safe`、`CAP-DR-XXX` 能力码、中文 docstring。

#### 8.2 新增测试 `scripts/test_designrule.py`

与源模块同目录的 unittest（importlib 动态加载），覆盖：每个工具的 clean/精到 sample、违反 sample、`cmd_list_tools` 工具数、CLI 与进程内双形态一致性。

#### 8.3 新增技能说明 `skills/design/design-rule-apply/SKILL.md`

遵循 `skills/AGENTS.md` 规定的 8 段式规范（定位/输入/执行/输出/门控规则/复用的基础脚本/双形态），并把 `cyberppt_design_rule_*` 工具映射为该技能的 MCP 后端——符合"skill 是规范、mcp server 是实现"的分层。

#### 8.4 注册与矩阵同步

把 `mcp_designrule` 加进 `extract_capability_status.py` 的 `SERVERS` 与 `REAL_SERVERS`，重跑脚本自动刷新 `docs/实现状态矩阵.md`（数据同源，杜绝手工漂移）。

### 9. 落地的实现（本仓库已完成的修改）

> 以下实现位于 ppt-studio 仓库，作为本设计文档的执行结果。

- 新增 `scripts/mcp_designrule.py` —— CAP-DR-001~004 四个工具的实现。
- 新增 `scripts/test_designrule.py` —— 与源模块同目录的测试套件。
- 新增 `skills/design/design-rule-apply/SKILL.md` —— 新能力域的技能规范（8 段式 + 双形态）。
- 更新 `scripts/extract_capability_status.py` —— 注册新 server，重跑生成 `docs/实现状态矩阵.md`。
- 校验命令：
  ```bash
  python -m unittest discover -s scripts -p "test_designrule.py" -v
  python scripts/extract_capability_status.py --out docs/实现状态矩阵.md
  python scripts/mcp_designrule.py list-tools
  python scripts/mcp_designrule.py call --tool cyberppt_design_rule_check_content --args '{...}'
  ```

### 10. 后续演进（可选）

- 把 CAP-DR-002 的视觉断言进一步并入 `validate_pptx.py` 的 strict QA 检查码（当前已实现为独立 spec 断言器，可再进一步桥接）。
- 将 CAP-DR-001 的布局决策接入 `mcp_interface.py`/`mcp_htmlppt.py` 的主题/版式路由。
- 在 ai-design-skills 的 README 增加一行指向 ppt-studio 的"实现侧"交叉引用，反之亦然。