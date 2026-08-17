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
  mcp_assets.py            # 图标/表格 CAP-IC / CAP-TB
  render_geometry_gate.py  # CAP-QG-017 渲染几何门控（soffice→PNG 真实像素断言）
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

# 健康检查 CLI（校验 11 个 MCP server 模块可加载并报告工具数）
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
```

## 状态

- 11 个 MCP server，134 个工具（134 REAL / 0 STUB / 0 GAP / 0 越界）
- 489 个 unittest 全过
- 实现状态矩阵由 `scripts/extract_capability_status.py` 自动生成到 `docs/实现状态矩阵.md`

## License

MIT — 与 CyberPPT 同源（Copyright (c) 2026 CyberPPT contributors）。