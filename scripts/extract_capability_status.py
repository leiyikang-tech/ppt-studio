#!/usr/bin/env python3
"""extract_capability_status.py —— ppt-studio 实现覆盖矩阵提取器（自解释数据源）。

用途:
  从 12 个 mcp_*.py server 提取全部工具 + 各自实现的 capability, 与能力全集.md
  的权威能力表比对, 生成一个"实现覆盖矩阵"。这是能力全集.md 中"实现覆盖矩阵"
  章节的数据底座 —— 文档与此脚本输出保持数据同源, 不会漂移。

保持更新:
  每新增/修改一个 mcp server 或能力, 重跑本脚本即可刷新覆盖矩阵。
  脚本是纯 stdlib + 只读探测, 不改动任何 server 代码。

输出三张表:
  A. 已实现的工具清单 (server × capability × skill × 描述)
  B. 能力全集已注册但【本工具尚未实现】的能力 (实现缺口)
  C. 已实现但能力全集未注册的工具 (文档缺口/越界)

状态标记:
  ✅ REAL    = 工具真正产出 (调用底层 CyberPPT 脚本/编译器, 非占位)
  🔷 STUB    = 契约存根 (参数校验 + passed 报告, 未接真实渲染引擎)
  ⬜ GAP     = 能力全集已注册, 但无对应 mcp 工具
"""

from __future__ import annotations

import importlib.util
import os
import pathlib
import re
import sys

SRC_DIR = pathlib.Path(__file__).resolve().parent
SKILLS_DIR = SRC_DIR.parent / "skills"

# 权威能力全集候选路径: 优先 ppt-studio 本地 docs, 其次 CYBERPPT_ROOT 环境变量指向的
# CyberPPT 生态根 (能力全集.md 实际维护在 CyberPPT 仓库)。无则跳过能力对齐。
_PPT_STUDIO_ROOT = SRC_DIR.parent
_cyberppt_root = pathlib.Path(os.environ["CYBERPPT_ROOT"]) if os.environ.get("CYBERPPT_ROOT") else None
_REGISTRY_CANDIDATES = [
    _PPT_STUDIO_ROOT / "docs" / "能力全集.md",              # ppt-studio 自建
    *([_cyberppt_root / "docs" / "能力全集.md"] if _cyberppt_root else []),  # CyberPPT (生态根, 需 env)
]
REGISTRY_DOC = next((p for p in _REGISTRY_CANDIDATES if p.exists()), None)

SERVERS = [
    "mcp_quality_gate",
    "mcp_generation",
    "mcp_content",
    "mcp_interface",
    "mcp_orchestrate",
    "mcp_assets",
    "mcp_infovisual",
    "mcp_media",
    "mcp_diagram",
    "mcp_motion",
    "mcp_mapping",
    "mcp_htmlppt",
    "mcp_designrule",
    "mcp_capture",
]

# 已知真正产出产物的 server (调用底层编译器/脚本), 其余为契约存根
REAL_SERVERS = {
    "mcp_generation": "svg_drawingml_bridge + OOXML 组装(可打开合法 PPTX,含 theme/master/layout) + gate_package.py + svg_pptx_editable.py(每页 SVG→可编辑原生形状,零 p:pic) + image_decompose.py(图片→IR→PptxGenJS 可编辑 deck)",
    "mcp_quality_gate": "validate_pptx + build_content_lock + build_component_signature + 相关 QA 脚本 + bbox 重叠/覆盖门禁(CAP-QG-016)",
    "mcp_assets": "select_icon.py (图标检索/同步/建索引)",
    "mcp_content": "build_content_lock + build_component_signature (复用)",
    "mcp_interface": "manifest 生成/校验 (复用模块A/B)",
    "mcp_orchestrate": "编排决策引擎(意图→技能/引擎/模板路由, 冲突消解, 约束门, 决策日志)",
    "mcp_htmlppt": "html_ppt_engine.py(theme token 解析 + HTML 语义块→原生 OOXML) + svg_pptx_editable.py(每页可编辑原生形状,零 p:pic), 复刻 html-ppt(MIT) 36 主题 × 15 模板设计系统",
    "mcp_designrule": "ai-design-skills/landing-page-design 规则编码 → 确定性布局决策 + 视觉/内容断言(纯 stdlib,无外部依赖)",
    "mcp_capture": "外壳到 iris(Rust CLI, 驱动真实 Chrome/CDP) → 可信网页/元素 PNG/JPEG/WebP; 供电 image_decompose(CAP-CG-012) 与真实 Chrome 渲染几何 QA",
}

# per-tool REAL 覆盖: 单个 server 内部分工具接入真实渲染引擎 (server 级默认 STUB 时用)
REAL_TOOLS = {
    "mcp_diagram": {
        "cyberppt_create_editorial_diagram": "本地 editorial SVG 生成 (27 类型, 16:9)",
        "cyberppt_create_drawio_diagram": "原生 mxGraph XML (drawio 可编辑)",
        "cyberppt_create_cloud_diagram": "diagrams 包 → 真实 PNG (graphviz 后端)",
        "cyberppt_create_mindmap": "markdown→SVG 思维导图 (stdlib)",
        "cyberppt_render_graphviz": "graphviz dot → 真实 SVG",
        "cyberppt_import_drawio_diagram": "解析 mxGraph XML → 单元格/标签结构",
        "cyberppt_brand_diagram": "品牌调色板重染色 SVG",
        "cyberppt_export_diagram_svg": "SVG 导出到文件",
        "cyberppt_export_mindmap_svg": "SVG 导出到文件",
        "cyberppt_edit_mindmap": "mindmap SVG 编辑 (重生成)",
        "cyberppt_embed_diagram": "PPT 可嵌入 <p:pic> OOXML 占位",
        "cyberppt_embed_mindmap": "PPT 可嵌入 <p:pic> OOXML 占位",
        "cyberppt_export_diagram_png": "真实 SVG→PNG 栅格化 (Pillow)",
        "cyberppt_render_diagram": "graphviz 路由 → 真实 SVG",
        "cyberppt_import_mermaid_diagram": "真实 mermaid 语法解析 → 节点/边/SVG",
        "cyberppt_render_mermaid": "本地 mermaid 解析 → 真实 SVG 流程图",
        "cyberppt_render_d2": "d2 二进帧 → 真实 SVG (dagre 布局)",
        "cyberppt_render_plantuml": "plantuml.jar → 真实 SVG (Java 渲染)",
    },
    "mcp_capture": {
        "cyberppt_capture_page": "真实 Chrome 网页/元素捕获 (iris → PNG/JPEG/WebP), 确定性等待字体/图片/动画/懒加载",
    },
    "mcp_infovisual": {
        "cyberppt_create_infographic": "本地 SVG 信息图 (list 模板, 16:9)",
        "cyberppt_create_drawio": "原生 mxGraph XML (科学图)",
        "cyberppt_export_infographic_svg": "SVG 导出到文件",
        "cyberppt_stylize_infographic": "SVG 重染色 (rough/pattern/gradient)",
        "cyberppt_edit_infographic": "SVG 编辑 (recolor/retitle)",
        "cyberppt_create_science_figure": "真实科学图 SVG (散点, 带坐标轴)",
        "cyberppt_embed_infographic": "PPT 可嵌入 <p:pic> OOXML 占位",
        "cyberppt_embed_science_figure": "PPT 可嵌入 <p:pic> OOXML 占位",
        "cyberppt_validate_science_figure": "科学图 QA 校验 (axes/units/source)",
        "cyberppt_export_infographic_png": "真实 SVG→PNG 栅格化 (Pillow)",
        "cyberppt_parse_infographic_dsl": "真实 AntV DSL 结构校验",
        "cyberppt_search_infographic": "真实模板目录检索 (8 类目)",
        "cyberppt_stream_infographic": "多片段聚合为流式 SVG 交付",
        "cyberppt_search_bioicon": "真实 bioicon 索引 JSON 检索",
        "cyberppt_sync_bioicon": "真实图标文件同步到项目",
        "cyberppt_update_infographic_template": "模板库 JSON 注册/更新 (写文件)",
        "cyberppt_create_molecule": "SMILES→2D 结构 SVG (stdlib 解析, 环/分支/芳香)",
    },
    "mcp_media": {
        "cyberppt_create_poster": "本地 SVG 海报 (6 布局, A3 纵向)",
        "cyberppt_check_poster_overflow": "真实文本溢出扫描",
        "cyberppt_nl2svg_illustration": "指令→主题插图 SVG",
        "cyberppt_embed_illustration": "PPT 可嵌入 <p:pic> OOXML 占位",
        "cyberppt_manage_illustration_style": "风格合法性与参数校验",
        "cyberppt_select_poster_layout": "布局合法性与几何参数校验",
        "cyberppt_list_illustration_templates": "插图模板目录查询",
        "cyberppt_poster_to_slide": "海报→单页 16:9 矢量 SVG",
        "cyberppt_create_illustration": "配置驱动图像模型 → 真实 PNG (需 IMAGE_MODEL_API_KEY)",
        "cyberppt_create_brand_illustration": "配置驱动图像模型(品牌调色板) → 真实 PNG",
        "cyberppt_skill_to_poster": "本地智能体执行海报 skill (hermes/opencode)",
        "cyberppt_poster_gradient_background": "Aura 渐变→blend-mode 背景 SVG (多层 mix-blend-mode + 高斯模糊)",
    },
    "mcp_motion": {
        "cyberppt_apply_transition": "真实 OOXML <p:transition>",
        "cyberppt_apply_animation": "真实 OOXML <p:timing> 动画",
        "cyberppt_apply_motion_path": "真实 OOXML motion path",
        "cyberppt_create_motion_path": "真实 OOXML 运动路径自由形",
        "cyberppt_validate_effect": "OOXML 合规性校验",
        "cyberppt_embed_animation": "PPT 可嵌入 <p:pic> OOXML 占位",
        "cyberppt_apply_morph_transition": "真实 OOXML <p:morph> 切换",
        "cyberppt_auto_animate": "真实 OOXML <p:timing> 动画单元序列",
        "cyberppt_create_manim_animation": "manim+ffmpeg → 真实 MP4 (公式需 latex)",
        "cyberppt_embed_subtitle": "ffmpeg → 真实烧录字幕 MP4",
        "cyberppt_convert_pptx_to_video": "LibreOffice 渲染帧 + ffmpeg → 真实 MP4 (需 soffice)",
        "cyberppt_generate_video": "脚本→SVG→PNG→ffmpeg → 真实 MP4",
        "cyberppt_generate_narration": "edge-tts → 真实 MP3 (本地免 key)",
        "cyberppt_sync_narration": "旁白→ffprobe 时长 + SRT 字幕同步",
        "cyberppt_run_presentation_agent": "本地智能体 (hermes/opencode) → 真实演示建议",
    },
    "mcp_mapping": {
        "cyberppt_create_choropleth": "folium → 真实 HTML 地图",
        "cyberppt_create_scatter_map": "folium → 真实 HTML 地图",
        "cyberppt_create_heatmap": "plotly → 真实 HTML 图层",
        "cyberppt_embed_map": "PPT 可嵌入 <p:pic> OOXML 占位",
    },
}


def load_tools(server: str) -> dict:
    """加载单个 mcp server, 返回 {tool: {capability, description, skill}}."""
    path = SRC_DIR / f"{server}.py"
    if not path.exists():
        return {}
    spec = importlib.util.spec_from_file_location(server, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tools = getattr(mod, "TOOLS", {})
    if hasattr(mod, "PUBLIC_TOOLS"):
        tools = {k: tools[k] for k in getattr(mod, "PUBLIC_TOOLS") if k in tools}
    out = {}
    for tool, meta in tools.items():
        if tool.startswith("_") or tool == "_list_tools":
            continue
        out[tool] = {
            "capability": meta.get("capability", "?"),
            "description": meta.get("description", ""),
            "skill": meta.get("skill", "?"),  # 部分 server 无此字段
        }
    return out


def collect_implemented() -> dict:
    """汇总全部 server 的已实现工具, 返回 {tool: meta+server}."""
    all_tools = {}
    for server in SERVERS:
        for tool, meta in load_tools(server).items():
            meta["server"] = server
            all_tools[tool] = meta
    return all_tools


def parse_registry_capabilities() -> dict:
    """从能力全集.md 提取已注册能力表: {cap_id: {name, skill, mcp, source, status}}."""
    cap = {}
    if not REGISTRY_DOC or not REGISTRY_DOC.exists():
        return cap
    text = REGISTRY_DOC.read_text(encoding="utf-8")
    # 匹配形如 "| CAP-XX-NNN | 名称 | skill | mcp | 来源 | 状态 |" 的行
    for line in text.splitlines():
        m = re.match(r"\|\s*(CAP-[A-Z]{2,3}-\d{3})\s*\|\s*([^|]+?)\s*\|\s*(`[^`]+`)\s*\|\s*(`[^`]+`)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
        if m:
            cap[m.group(1)] = {
                "name": m.group(2).strip(),
                "skill": m.group(3).strip("` "),
                "mcp": m.group(4).strip("` "),
                "source": m.group(5).strip(),
                "status": m.group(6).strip(),
            }
    return cap


def main() -> int:
    import argparse as _argparse

    parser = _argparse.ArgumentParser(description="生成 ppt-studio 实现覆盖矩阵")
    parser.add_argument("--out", default="", help="将标记矩阵写入 markdown 文件 (默认仅终端输出)")
    args = parser.parse_args()

    implemented = collect_implemented()
    registry = parse_registry_capabilities()

    lines = []
    def emit(s=""):
        lines.append(s)
        print(s)

    emit("# ppt-studio 实现覆盖矩阵")
    emit("")
    emit("> **自动生成文件** —— 不要手改。重新生成：`python3 scripts/extract_capability_status.py --out docs/实现状态矩阵.md`")
    emit("> 数据同源于 `能力全集.md`（权威底座）与各 `mcp_*.py` server（实现主体），重跑即与当前实现同步。")
    emit("")
    emit(f"- 文档底座: `{REGISTRY_DOC.name if REGISTRY_DOC else '(未找到)'}`")
    emit(f"- MCP server 数: {len(SERVERS)}")
    emit(f"- 已实现工具数: {len(implemented)}")
    emit(f"- 能力全集已注册能力数: {len(registry)}")
    emit("")
    emit("**状态标记**：`✅REAL` = 工具真正产出产物（调底层 CyberPPT 脚本/编译器）；`🔷STUB` = 契约存根（双形态已实现 + 校验，未接真实引擎）。")
    emit("")

    emit("## 表A：已实现工具清单 (按 server 分组)")
    emit("| Server | 工具 | 能力 | 描述 |")
    emit("|---|---|---|---|")
    by_server = {}
    for tool, meta in implemented.items():
        by_server.setdefault(meta["server"], {})[tool] = meta
    for server in SERVERS:
        tools = by_server.get(server, {})
        if not tools:
            continue
        for tool, meta in sorted(tools.items()):
            if tool in (REAL_TOOLS.get(server) or {}):
                mark = "✅REAL"
            elif server in REAL_SERVERS:
                mark = "✅REAL"
            else:
                mark = "🔷STUB"
            cap = meta["capability"]
            desc = meta["description"].replace("|", " ")[:46]
            emit(f"| {mark} `{server}.py` | `{tool}` | {cap} | {desc} |")

    emit()
    emit("## 表B：实现缺口 (能力全集已注册, 但无对应 mcp 工具)")
    emit("| 能力 | 名称 | MCP | 状态 |")
    emit("|---|---|---|---|")
    implemented_caps = {meta["capability"] for meta in implemented.values() if meta["capability"] != "?"}
    gaps = {cid: cap for cid, cap in registry.items() if cid not in implemented_caps}
    for cid, cap in sorted(gaps.items()):
        emit(f"| {cid} | {cap['name']} | {cap['mcp']} | {cap['status']} |")

    emit()
    emit("## 表C：越界工具 (已实现, 但能力全集未注册)")
    out_of_reg = {t: m for t, m in implemented.items() if m["capability"] not in registry}
    for tool, meta in sorted(out_of_reg.items()):
        emit(f"- {tool} (capability={meta['capability']})")

    emit()
    emit("-" * 72)
    real = sum(1 for t, m in implemented.items() if t in (REAL_TOOLS.get(m["server"]) or {}) or m["server"] in REAL_SERVERS)
    emit(f"总实现: {len(implemented)} 工具 | 真实可用: {real} | 契约存根: {len(implemented)-real} | 实现缺口: {len(gaps)} | 越界: {len(out_of_reg)}")
    emit("=" * 72)

    if args.out:
        out_path = SRC_DIR.parent / args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\n[written] {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())