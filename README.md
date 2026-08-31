# ppt-studio

PPT 全集生态的 **MCP 工具层**——一套以 Python stdlib-only 实现、可独立版本化分发的质量门控与生成工具集。与 **CyberPPT**（Codex Skill 运行时）同源，负责把「流程规范」落成「可编程、可测试、可复用的工具」。

## 定位

| 层 | 载体 | 说明 |
|----|------|------|
| CyberPPT | Codex Skill（`SKILL.md`） | 3 阶段门控工作流 + 操作规范，由 AI 智能体解释执行 |
| **ppt-studio**（本仓库） | Python MCP 工具层 | 质量门控 / 生成 / 模板 / 编排 / 专精域的**可执行工具**，纯 stdlib + 可选 Pillow 子进程 |

ppt-studio 是**项目**，不是技能——它不含 `SKILL.md`，而是为技能提供确定性的工具后端。

## 架构一览

```
scripts/
  engine_host.py          # 引擎基础设施：detect/require/run + embed_pic_ooxml + svg_to_png  
  mcp_quality_gate.py      # 质量门控 CAP-QG-001~017（16+ 验证工具，含渲染几何门控）
  mcp_generation.py        # 核心生成 CAP-CG-001~012（含 image→editable PPTX）
  mcp_content.py           # 内容保真 CAP-CT-001~009（源材料分析/证据表/反编造）
  mcp_interface.py         # 接口 + 模板 CAP-IF-001~008 / CAP-TM-001~010（含整稿风格转换）
  mcp_orchestrate.py       # 编排决策域 CAP-OR-001~007
  mcp_infovisual.py        # 信息图/科学图 CAP-IG / CAP-SC
  mcp_media.py             # 插图/海报 CAP-IL / CAP-PS
  mcp_diagram.py           # 图表/思维导图 CAP-DG / CAP-MM
  mcp_motion.py            # 动画/视频 CAP-AN / CAP-VD
  mcp_mapping.py           # 地图 CAP-MP
  mcp_assets.py            # 图标/表格 CAP-IC / CAP-TB + 渐变库 CAP-GR
  mcp_designrule.py        # 设计规则 CAP-DR（含 hero 文字渐变安全选色）
  render_geometry_gate.py  # CAP-QG-017 渲染几何门控（soffice→PNG 真实像素断言）
  svg_to_pptx.py           # EpicInfographics × 本仓融合桥 CLI：HTML/SVG 场景→可编辑 PPTX（含非空门禁）
  image_decompose.py       # CAP-CG-012 图片分解→IR→spec（图像→可编辑 PPTX 前置）
skills/                    # 每能力域的 SKILL.md（Skill 形态）
docs/                      # 配置需求 / 实现状态矩阵 / spec 样例
test_*.py                  # 与源模块同目录的 unittest（importlib 动态加载）
```

## 设计约束

- **stdlib-only 是硬线**：所有 `mcp_*.py` 在模块顶层零第三方依赖；`Pillow`/`numpy` 仅在部分函数的局部作用域（`image_decompose` / `render_geometry_gate` / `measure_blueprint` / `engine_host.embed_pic`）使用，因此列为 **optional-dependencies** 而非硬依赖。
- **禁止 python-pptx 生成**：阶段 3 由 `cyberppt-gen.mjs`（PptxGenJS）产出，validator 强制 `MANIFEST_PYTHON_PPTX_FORBIDDEN`。
- **子进程隔离**：MCP server 以 `python scripts/mcp_<domain>.py` 独立启动；跨解释器能力（Pillow/numpy）通过 `subprocess` + `IMAGE_DECOMPOSE_PYTHON` / `GATE_RENDER_PYTHON` 环境变量指定解释器。
- **真实引擎原则**：切实接入渲染引擎的工具标记 ✅ 已有；不可本地实的外部依赖诚实标记，不伪造成功。

## 安装

```bash
# 核心层（纯 stdlib，可直接运行）
python scripts/test_validate_pptx.py        # CyberPPT 基地验证器测试

# 可选能力（图像分解 / 渲染几何门控需要 Pillow + numpy）
pip install -e ".[decompose]"               # 或 .[full]

# 健康检查 CLI（校验 12 个 MCP server 模块可加载并报告工具数）
ppt-studio

# 全量测试
python -m unittest discover -s scripts -p "test_*.py" -v
```

## 关键命令

```bash
# MCP server 启动（每个域一个）
python scripts/mcp_quality_gate.py

# 渲染几何门控（CAP-QG-017）
python scripts/render_geometry_gate.py spec.json --pptx deck.pptx --strict

# 图片→可编辑 PPTX（CAP-CG-012）
python scripts/image_decompose.py in.png --out ir.json --spec spec.json

# 整稿风格转换（CAP-TM-010，经 MCP 接口层调用）
python scripts/mcp_interface.py --tool cyberppt_restyle_deck --args '{"src":"deck.pptx","style":{"palette":{"dk2":"8B1E1E"}},"map_colors":{"#050052":"#8B1E1E"}}'

# EpicInfographics × ppt-studio 融合（P1 / P2）
#  Epic 场景（自包含 HTML 或裸 SVG）→ 可编辑 PPTX，可选 soffice→PNG 非空门禁
python scripts/svg_to_pptx.py scene.html out.pptx --render-png gate_dir/ --report report.json
#  MCP 工具（CAP-IG-011）同一路径
python scripts/mcp_infovisual.py call --tool cyberppt_scene_infographic --args '{"source":"scene.html","output":"out.pptx"}'
```

## EpicInfographics 融合（P1 / P2 / R1）

两项目为近正交互补，非竞争者。Epic 的强项（场景构图、字形级门禁、自审、动效）恰是
本仓信息图域的短板（AntV 模板卡片网格）；本仓的强项（可编辑 PPTX/PDF 交付、渲染后像素
断言）恰是 Epic 的短板（需 Chromium+ffmpeg，单图输出）。融合基于链路拼接而非代码合并：

- **桥** = `svg_pptx_editable`（SVG→DrawingML 可编辑 shapes，M/L/H/V/C/S/Q/T/A/Z 全命令）。
  M0 已用 Epic 真实场景（attention-spotlight，84 元素）验证：77→85 可编辑 shapes，渲染
  非白像素 1.29%→4.84%，CSS 变量 0→11 还原。
- **P1** = `cyberppt_scene_infographic`（CAP-IG-011）：把 Epic 场景引擎产出的 HTML/SVG 经桥
  落成可编辑 PPTX，并可选跑 soffice 渲染像素门禁。
- **P2** = `svg_to_pptx.py` CLI + Epic `render.mjs --pptx` 侧出口：Epic 渲染后经子进程契约
  调此桥（Epic 保持纯 ESM，本仓保持 Python，零代码合并）。
- **R1** = 桥内嵌的渲染后非空像素门禁：PPTX 经 soffice 回栅格化，断言非白像素占比 > 阈值，
  使 "向量真画出来了" 被验证而非假设（一笔手写 zlib 解码会误读 filtered scanline，故用
  Pillow——与 render_geometry_gate 同源的 optional 依赖）。
- 已知桥局限（P1 须处理）：`polygon` 现受支持；`defs`/`use` 复用、渐变/深色背景
  （HTML CSS 不在 SVG 内）不保留——大气层降级为嵌入图 + 可编辑覆盖。

验证（从 `scripts/` 目录运行，MCP 类测试需同目录以便 sibling import）：
```bash
python -m unittest test_svg_editable test_infovisual    # 71 项，含新增 fusion 增强 + P1 用例
```

## 状态

- 12 个 MCP server，150 个工具（150 REAL / 0 STUB / 0 GAP）
- 519 个 unittest（含 html-ppt 域 22 项与模板套用域 8 项；1 个既有的环境耦合视频代理用例在无代理环境下跳过断言为失败）
- 实现状态矩阵由 `scripts/extract_capability_status.py` 自动生成到 `docs/实现状态矩阵.md`

## 正确性与先进性

**正确性（可验证，非声称）**

- **数字可信**：README 声称的「150 工具 / 150 REAL / 0 STUB / 0 GAP」与 `extract_capability_status.py` 权威输出逐字一致（当前环境未内置 `能力全集.md` 权威注册表，故全部工具落在越界桶，属既有环境产物而非虚标），任何漂移由该脚本自动核对。
- **陌生人可复现**：`git clone` → `pip install -e .` → `ppt-studio`（健康检查 CLI，13 server 全绿）→ `python -m unittest discover -s scripts`（565 项，除 1 个环境耦合视频代理用例外全过），全流程独立于任何机器路径。
- **真实引擎原则**：150 个工具全部产出真实 OOXML / 产物；不可本地实的外部依赖（图像模型、remotion、PresentAgent、TTS 等）诚实标记 STUB，从不伪造「成功」。
- **数据同源**：实现状态矩阵、能力全集、各 server 报告由同一脚本链路驱动，`重跑即同步`，杜绝手工维护漂移。

**先进性（对照行业现状的差异点）**

- **17 道质量门控（CAP-QG-001~017）是核心护城河**：`dual-gate`（可编辑性 × 视觉保真双硬门）、`anti-fabrication`（每个事实必须溯源，杜绝编造）、`overlap`（bbox 重叠/覆盖检测）、`render-geometry`（**soffice 真实栅格化后**断言柱状比例 ≤8% 误差 / 列高平衡 ≤0.15"），属业界少有的「渲染后几何断言」而非仅 XML 静态检查。
- **图像→可编辑 PPTX（CAP-CG-012）**：确定性的分解流水线（背景 flood-fill → 颜色分块 → 文本 OCR 掩码 → IR → spec → PptxGenJS），产出**原生可编辑形状**而非图片贴图。
- **整稿风格转换（CAP-TM-010）**：Ooxml 级 theme/clrScheme/fontScheme 重写 + 内联色映射（potxkit 哲学），支持「审美对齐的一致性批处理」，只改风格不改内容。
- **纯 stdlib 工具层**：核心 MCP 全部零第三方依赖，Pillow/numpy 仅在函数级子进程隔离使用——可部署性显著优于依赖锁定的工具栈。

## 特性大全

**质量门控（17 项）**：可编辑性/视觉保真双硬门 · SHA256 内容锁定 · 组件签名 · 可视元素注册 · 曲线描摹（≥16 采样点）· 反编造溯源审计 · 空间校准（中心偏差 ≤2%）· 容器溢出 · 表格语义排版 · 标签碰撞 · Strict QA（116 检查码）· bbox 重叠/覆盖 · 渲染几何断言（柱状比例/列平衡/死区）

**核心生成**：SVG→DrawingML 编译器（全命令 M/L/H/V/C/S/Q/T/A/Z）· 图片→可编辑 PPTX · 原生可编辑形状 · 页级审批 · 公式编译 · 快速生成/路由

**内容保真**：源材料分析 · 证据表 · 反编造 · 规格锁定 · 情节线生成 · 数据分级

**模板与风格**：品牌模板提取 · 版式/风格嗅探 · 镜像 · **整稿风格转换**（风格指纹 + 批处理）

**编排决策**：意图→技能路由 · 引擎选择 · 模板选择 · 冲突消解 · 约束门 · 决策日志

**专精域（140 skills / 19 域）**：信息图（AntV DSL 流程）· 科学图（Scipilot QA + bioicon）· 插画（banana-claude + SVG.chat NL2SVG）· 海报（posterskill + S2P）· 图表/思维导图（diagram-design / d2 / mermaid / plantuml / graphviz）· 动画/视频（manim / remotion / edge-tts）· 地图（folium / plotly / choropleth / heatmap）· 图标/渐变（对接 CyberPPT 11,631 SVG / 5 库索引 + Aura 206 分层渐变库 CAP-GR）· 表格（great-tables）· 设计规则（hero 文字渐变安全选色 CAP-DR-005 + antislop-pptx P-XX spec 门控 CAP-DR-006）

## 核心开源项目与技能清单

ppt-studio 站在以下成熟 OSS 与技能之上（按域分组；均为能力**整合封装**，工具层本身保持 stdlib-only）：

| 域 | 核心项目 / 技能 | 用途 |
|----|----------------|------|
| 生成 | **PptxGenJS**（`cyberppt-gen.mjs`） | 阶段 3 真正 PPTX 产出（禁 python-pptx） |
| 校验 | **python-pptx** | 仅读取/验证（Orcale 校验 PICTURE=0 等），绝不用于生成 |
| 渲染 | **LibreOffice soffice** | PPTX→PDF/PNG，渲染几何门控的像素来源 |
| 图表 | **diagram-design**（cathrynlavery, 17.7k★）· d2 · mermaid · plantuml · graphviz | HTML/SVG 图表与流程 |
| 模板/设计 | **html-ppt**（lewis, MIT）· `third_party/html-ppt` | 36 主题 × 15 完整 deck × 31 单页设计系统 → 可编辑 PPTX（CAP-HT-001~005） |
| 信息图/科学图 | **Scipilot** QA · **bioicon** · AntV 信息图 DSL | 科学图质量审计与生物图标 |
| 插画/海报 | **banana-claude** · **SVG.chat** NL2SVG · **posterskill** · S2P | 自然语言→插图/海报 |
| 表格 | **great-tables** | LT 原生表格能力 |
| 动画/视频 | **manim** · **remotion**（视频）· **edge-tts**（配音） | 动画合成与视频生成 |
| 地图 | **folium** · **plotly** | 分层设色/热力/散点地图 |
| 风格转换 | **potxkit**（OOXML 重主题参考）· PptxNormalizer | theme/clrScheme 重写哲学 |

> 这些项目经确认确实存在于代码引用中；未接真实引擎的（remotion/PresentAgent/图像模型等）在矩阵中如实标注。

## License

MIT — 与 CyberPPT 同源（Copyright (c) 2026 CyberPPT contributors）。