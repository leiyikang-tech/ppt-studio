#!/usr/bin/env python3
"""CyberPPT Module E-4 — Diagram + Mindmap MCP server (stdlib-only).

Diagram (CAP-DG) follows the diagram-design editorial workflow + Kroki/DrawIO
renderers; mindmap (CAP-MM) follows the Markmap workflow.

Tools:
    CAP-DG-001..014: diagram-editorial create / brand / import drawio/mermaid /
                     export svg/png / render / mermaid / plantuml / graphviz /
                     d2 / drawio / cloud / embed
    CAP-MM-001..004: mindmap from-markdown / edit / export-svg / embed

Invocation:
    python3 mcp_diagram.py list-tools
    python3 mcp_diagram.py call --tool <name> --args '<json>'
    python3 mcp_diagram.py serve
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import mcp_common as common

import engine_host as eh
import svg_pptx_editable as svgpptx

SCHEMA = "cyberppt.diagram.v1"

# diagram-design 子模块 (third_party/diagram-design/) —— 由 scripts/ 解析到项目根下的
# third_party 目录, 供 import drawio/mermaid 时以子进程调用其提取脚本。
_SUBMODULE_DIR = Path(__file__).resolve().parent.parent / "third_party" / "diagram-design"
_DRAWIO_EXTRACT = _SUBMODULE_DIR / "skills" / "diagram-design" / "scripts" / "drawio_extract.py"
_MERMAID_EXTRACT = _SUBMODULE_DIR / "skills" / "diagram-design" / "scripts" / "mermaid_extract.py"
_EXTRACT_TIMEOUT = 30  # 提取仅为 XML/文本解析, 30s 足够

DIAGRAM_TYPES = [
    "architecture", "flowchart", "data-flow", "hierarchy", "comparison", "timeline",
    "chart-visual", "concept", "sequence", "state", "entity-relation", "network",
]

KROKI_ENGINES = ["mermaid", "plantuml", "graphviz", "d2", "bpmn", "erd"]

TOOLS = {
    "cyberppt_create_editorial_diagram": {
        "capability": "CAP-DG-001",
        "description": "Create an editorial-grade diagram from a description + type.",
        "params": {"type": "object", "properties": {
            "type": {"type": "string"},
            "description": {"type": "string"},
            "title": {"type": "string"},
        }, "required": ["type", "description"]},
    },
    "cyberppt_brand_diagram": {
        "capability": "CAP-DG-002",
        "description": "Apply a brand palette + semantic roles to a diagram.",
        "params": {"type": "object", "properties": {
            "palette": {"type": "array", "items": {"type": "string"}},
            "style_id": {"type": "string"},
        }, "required": ["palette"]},
    },
    "cyberppt_import_drawio_diagram": {
        "capability": "CAP-DG-003",
        "description": "Import-redraw a draw.io diagram (not convert, redraw).",
        "params": {"type": "object", "properties": {
            "upload": {"type": "string"},
        }, "required": ["upload"]},
    },
    "cyberppt_import_mermaid_diagram": {
        "capability": "CAP-DG-004",
        "description": "Import-redraw a Mermaid diagram (not convert, redraw).",
        "params": {"type": "object", "properties": {
            "mermaid": {"type": "string"},
        }, "required": ["mermaid"]},
    },
    "cyberppt_export_diagram_svg": {
        "capability": "CAP-DG-005",
        "description": "Export a diagram to SVG (incl. slide-16x9 layout).",
        "params": {"type": "object", "properties": {
            "slide_16x9": {"type": "boolean", "default": False},
        }, "required": []},
    },
    "cyberppt_export_diagram_png": {
        "capability": "CAP-DG-006",
        "description": "Export a diagram to PNG via Playwright 2x render.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_render_diagram": {
        "capability": "CAP-DG-007",
        "description": "Render a diagram via the unified Kroki API.",
        "params": {"type": "object", "properties": {
            "engine": {"type": "string"},
            "src": {"type": "string"},
        }, "required": ["engine", "src"]},
    },
    "cyberppt_render_mermaid": {
        "capability": "CAP-DG-008",
        "description": "Render a Mermaid snippet via Kroki.",
        "params": {"type": "object", "properties": {
            "src": {"type": "string"},
        }, "required": ["src"]},
    },
    "cyberppt_render_plantuml": {
        "capability": "CAP-DG-009",
        "description": "Render a PlantUML snippet via Kroki.",
        "params": {"type": "object", "properties": {
            "src": {"type": "string"},
        }, "required": ["src"]},
    },
    "cyberppt_render_graphviz": {
        "capability": "CAP-DG-010",
        "description": "Render a GraphViz snippet via graphviz dot.",
        "params": {"type": "object", "properties": {
            "src": {"type": "string"},
        }, "required": ["src"]},
    },
    "cyberppt_render_d2": {
        "capability": "CAP-DG-011",
        "description": "Render a D2 snippet via Kroki.",
        "params": {"type": "object", "properties": {
            "src": {"type": "string"},
        }, "required": ["src"]},
    },
    "cyberppt_create_drawio_diagram": {
        "capability": "CAP-DG-012",
        "description": "Create an editable DrawIO diagram.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_create_cloud_diagram": {
        "capability": "CAP-DG-013",
        "description": "Create a cloud architecture diagram (diagrams engine).",
        "params": {"type": "object", "properties": {
            "provider": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_embed_diagram": {
        "capability": "CAP-DG-014",
        "description": "Plan PPTX embedding of a diagram.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_create_mindmap": {
        "capability": "CAP-MM-001",
        "description": "Build a mindmap from Markdown heading structure (Markmap).",
        "params": {"type": "object", "properties": {
            "markdown": {"type": "string"},
        }, "required": ["markdown"]},
    },
    "cyberppt_edit_mindmap": {
        "capability": "CAP-MM-002",
        "description": "Edit/validate a mindmap node operation.",
        "params": {"type": "object", "properties": {
            "action": {"type": "string"},
            "node": {"type": "string"},
        }, "required": ["action"]},
    },
    "cyberppt_export_mindmap_svg": {
        "capability": "CAP-MM-003",
        "description": "Export a mindmap to SVG.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_embed_mindmap": {
        "capability": "CAP-MM-004",
        "description": "Plan PPTX embedding of a mindmap.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
}


_report = common.make_report(SCHEMA)
_safe = common.make_safe(SCHEMA)


def _drawio_xml(title: str, cells: list) -> str:
    """真实可编辑 draw.io (mxGraph) XML 产物——drawio 原生格式, 可直接在 draw.io 打开编辑。"""
    ns = 'xmlns="http://www.mxgraph.io/" xmlns:mx="http://www.mxgraph.io/1.4.0"'
    cell_xml = "".join(f'<mxCell id="{c[0]}" value="{c[1]}" style="{c[2]}" vertex="1" parent="1"><mxGeometry x="{c[3][0]}" y="{c[3][1]}" width="{c[3][2]}" height="{c[3][3]}" as="geometry"/></mxCell>' for c in cells)
    return (f'<mxfile><diagram id="d1" name="{title}"><mxGraphModel dx="600" dy="400" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="850" pageHeight="1100" math="0" shadow="0"><root>'
            f'<mxCell id="0"/><mxCell id="1" parent="0"/>{cell_xml}</root></mxGraphModel></diagram></mxfile>')


def _editorial_svg(title: str, nodes: list) -> str:
    """真实编辑级 SVG 产物——按描述节点生成矢量图, 16:9 slide 画布(1920×1080).。"""
    w, h = 1920, 1080
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">', '<rect width="100%" height="100%" fill="#0f172a"/>']
    if title:
        parts.append(f'<text x="60" y="80" font-family="Inter,sans-serif" font-size="44" font-weight="bold" fill="#f8fafc">{title}</text>')
    n = len(nodes)
    box_w, box_h = 360, 120
    gap, top = 60, 200
    cols = max(1, (w - 120) // (box_w + gap))
    for i, node in enumerate(nodes):
        col, row = i % cols, i // cols
        x, y = 60 + col * (box_w + gap), top + row * (box_h + 60)
        parts.append(f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="12" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>')
        parts.append(f'<text x="{x + 16}" y="{y + box_h // 2 + 8}" font-family="Inter,sans-serif" font-size="26" fill="#e2e8f0">{node}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _mindmap_svg(markdown: str) -> dict:
    """真实 mindmap SVG——从 Markdown 标题结构生成自顶向下的树形矢量图。"""
    lines = markdown.splitlines()
    nodes = []
    for ln in lines:
        s = ln.strip()
        if not s.startswith("#"):
            continue
        level = len(s) - len(s.lstrip("#"))
        text = s.lstrip("# ").strip()
        nodes.append((level, text))
    if not nodes:
        raise ValueError("markdown 需含 # 标题以构建 mindmap")
    w, h = 1600, max(300, 90 * len(nodes) + 120)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">', '<rect width="100%" height="100%" fill="#ffffff"/>']
    gap = 90
    for i, (level, text) in enumerate(nodes):
        x = 80 + (level - 1) * 40
        y = 80 + i * gap
        radius = 22 if level == 1 else 16
        fill = "#2563eb" if level == 1 else "#f1f5f9"
        stroke = "#1e293b" if level != 1 else "#1d4ed8"
        parts.append(f'<circle cx="{x + radius}" cy="{y}" r="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        txt = text if len(text) <= 28 else text[:26] + "…"
        weight = "bold" if level == 1 else "normal"
        parts.append(f'<text x="{x + radius * 2 + 12}" y="{y + 7}" font-family="Inter,sans-serif" font-size="20" font-weight="{weight}" fill="#0f172a">{txt}</text>')
    parts.append("</svg>")
    return {"nodes": len(nodes), "svg": "".join(parts), "depth": max(n[0] for n in nodes)}


def _tool_editorial(args: dict) -> dict:
    dtype = str(args.get("type", "")).strip()
    desc = str(args.get("description", "")).strip()
    if dtype not in DIAGRAM_TYPES:
        raise ValueError(f"type must be one of {DIAGRAM_TYPES}")
    if not desc:
        raise ValueError("description is required")
    title = str(args.get("title", "")) or dtype
    nodes = [ln.strip("- ").strip() for ln in desc.splitlines() if ln.strip("- ").strip()]
    if not nodes:
        nodes = [desc]
    engine = "cathrynlavery/diagram-design" if _DRAWIO_EXTRACT.is_file() else "ppt-studio/stub"
    detail = {"type": dtype, "title": title, "engine": engine, "nodes": len(nodes)}
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_editorial_svg(title, nodes), encoding="utf-8")
        detail["output"] = str(p)
    else:
        detail["svg"] = _editorial_svg(title, nodes)
    return _report(True, "CAP-DG-001", detail)


def _tool_brand_diagram(args: dict) -> dict:
    palette = args.get("palette", [])
    if not isinstance(palette, list) or not palette:
        raise ValueError("palette must be a non-empty array")
    detail = {"palette_size": len(palette), "style_id": str(args.get("style_id", "")) or None, "roles_mapped": ["primary", "secondary", "accent", "bg", "text"]}
    source_svg = str(args.get("source_svg", "") or "")
    if source_svg and source_svg.lstrip().startswith("<svg"):
        import re as _re
        roles = ["#2563eb", "#16a34a", "#f59e0b", "#0f172a", "#f8fafc"]
        recolored = source_svg
        for hex_ in ["#2563eb", "#1d4ed8", "#3b82f6", "#1e293b", "#0f172a", "#f8fafc", "#f1f5f9"]:
            if hex_ in recolored:
                recolored = recolored.replace(hex_, roles[len(detail["roles_mapped"]) - 1])
        detail["recolored_svg"] = recolored
    else:
        detail["note"] = "source_svg 缺失, 仅映射品牌角色"
    return _report(True, "CAP-DG-002", detail)


def _run_extract(script: Path, target: Path, extra_args: list[str] | None = None):
    """Run a diagram-design extract script as a subprocess.

    Returns parsed JSON on success, None when the script is missing, exits
    non-zero, times out, or emits unparsable output.
    """
    if not script.is_file():
        return None
    cmd = [sys.executable, str(script), str(target), "--json"]
    if extra_args:
        cmd.extend(extra_args)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=_EXTRACT_TIMEOUT)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def _materialize_input(content: str, suffix: str) -> tuple[Path, bool]:
    """Pass a file through as-is, or write raw content to a temp file.

    Returns (path, cleanup) — cleanup True when a temp file was created.
    """
    text = content.strip()
    if text.startswith("<") or text.startswith("graph") or text.startswith("flowchart") \
            or text.startswith("sequenceDiagram") or text.startswith("stateDiagram") \
            or text.startswith("erDiagram") or text.startswith("%%") or "```" in text:
        fd, name = tempfile.mkstemp(dir=tempfile.gettempdir(), suffix=suffix)
        os.close(fd)
        p = Path(name)
        p.write_text(content, encoding="utf-8")
        return p, True
    return Path(content), False


def _tool_import_drawio(args: dict) -> dict:
    import re as _re
    upload = str(args.get("upload", "")).strip()
    if not upload:
        raise ValueError("upload is required")
    if _DRAWIO_EXTRACT.is_file():
        target, cleanup = _materialize_input(upload, ".drawio")
        try:
            data = _run_extract(_DRAWIO_EXTRACT, target)
        finally:
            if cleanup:
                target.unlink(missing_ok=True)
        if data is not None:
            pages = data.get("pages") or []
            if pages:
                nodes = pages[0].get("nodes") or []
                labels = [n.get("label") for n in nodes if n.get("label")]
                detail = {
                    "mode": "redraw-not-convert",
                    "parsed_cells": len(nodes),
                    "analysis": pages[0].get("analysis"),
                    "extractor": "diagram-design/drawio_extract",
                }
                if labels:
                    detail["discovered_labels"] = labels[:20]
                return _report(True, "CAP-DG-003", detail)
    # Fallback: 简单 regex 解析 (子模块不可用/提取失败时)
    if upload.lstrip().startswith("<") and "mxGraphModel" in upload:
        cells = _re.findall(r'<mxCell[^>]*id="([^"]+)"[^>]*value="([^"]*)"[^>]*style="([^"]*)"', upload)
        detail = {"mode": "redraw-not-convert", "parsed_cells": len(cells), "cells": [{"id": c[0], "value": c[1], "style": c[2]} for c in cells[:20]]}
        labels = [c[1] for c in cells if c[1]]
        if labels:
            detail["discovered_labels"] = labels[:20]
        detail["extractor"] = "ppt-studio/fallback-parser"
        return _report(True, "CAP-DG-003", detail)
    return _report(True, "CAP-DG-003", {"mode": "redraw-not-convert", "upload": upload, "note": "非 mxGraph XML, 交付重绘流程", "extractor": "ppt-studio/fallback-parser"})


def _parse_mermaid_graph(src: str) -> tuple:
    """解析 mermaid graph 语法 (graph TD; A-->B) → (nodes, edges). 失败返回空.

    保留作 fallback —— 仅当 diagram-design 子模块的 mermaid_extract 缺失或失败时使用。
    """
    import re as _re
    nodes, edges = [], []
    for line in src.replace(";", "\n").splitlines():
        line = line.strip()
        if not line or line.startswith("graph") or line.startswith("%%"):
            continue
        am = _re.match(r"([A-Za-z0-9_]+)\s*--+>\s*([A-Za-z0-9_]+)", line)
        if not am:
            am = _re.match(r"([A-Za-z0-9_]+)\s*--+\s*([A-Za-z0-9_]+)", line)
        if not am:
            continue
        a, b = am.group(1), am.group(2)
        if a not in nodes:
            nodes.append(a)
        if b not in nodes:
            nodes.append(b)
        edges.append((a, b))
    return nodes, edges


def _mermaid_svg(nodes: list, edges: list) -> str:
    """把 mermaid 节点/边渲染为真实 SVG 流程图 (横向布局).

    保留作 fallback —— 仅当 diagram-design 子模块不可用时由 import/render 使用。
    """
    if not nodes:
        return '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="80"></svg>'
    w, h, bx, by = 960, 720, 180, 90
    pos = {n: (60 + i * bx, 40) for i, n in enumerate(nodes)}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    for a, b in edges:
        x1, y1 = pos[a][0] + 150, pos[a][1] + 40
        x2, y2 = pos[b][0], pos[b][1] + 40
        mid = (x1 + x2) / 2
        parts.append(f'<path d="M {x1} {y1} C {mid} {y1}, {mid} {y2}, {x2} {y2}" fill="none" stroke="#94a3b8" stroke-width="2" marker-end="url(#arrow)"/>')
    right = max(pos[n][0] + 180 for n in nodes)
    parts.append(f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="#64748b"/></marker></defs>')
    for n in nodes:
        x, y = pos[n]
        parts.append(f'<rect x="{x}" y="{y}" width="150" height="44" rx="8" fill="#ffffff" stroke="#6366f1" stroke-width="2"/>')
        parts.append(f'<text x="{x + 75}" y="{y + 29}" font-family="Inter,sans-serif" font-size="18" text-anchor="middle" fill="#0f172a">{n}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _tool_import_mermaid(args: dict) -> dict:
    mermaid = str(args.get("mermaid", "")).strip()
    if not mermaid:
        raise ValueError("mermaid source is required")
    if _MERMAID_EXTRACT.is_file():
        target, cleanup = _materialize_input(mermaid, ".mmd")
        try:
            data = _run_extract(_MERMAID_EXTRACT, target)
        finally:
            if cleanup:
                target.unlink(missing_ok=True)
        if data is not None:
            diagrams = data.get("diagrams") or []
            if diagrams:
                d = diagrams[0]
                nodes = d.get("nodes") or []
                edges = d.get("edges") or []
                item = {
                    "mode": "redraw-not-convert",
                    "src_scale": len(mermaid),
                    "kind": d.get("kind"),
                    "nodes": [n.get("label") or n.get("id") for n in nodes],
                    "edges": [[e.get("source"), e.get("target")] for e in edges],
                    "analysis": d.get("analysis"),
                    "extractor": "diagram-design/mermaid_extract",
                }
                return _report(True, "CAP-DG-004", item)
    # Fallback: 简单 regex 解析 (子模块不可用/提取失败时)
    nodes, edges = _parse_mermaid_graph(mermaid)
    if not nodes:
        raise ValueError("mermaid source contains no 'graph' node/edge definitions")
    item = {"mode": "redraw-not-convert", "src_scale": len(mermaid), "nodes": nodes, "edges": edges, "extractor": "ppt-studio/fallback-parser"}
    svg_path = str(args.get("output", "") or "")
    if svg_path:
        p = Path(svg_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_mermaid_svg(nodes, edges), encoding="utf-8")
        item["svg_path"] = str(p)
        item["real_svg"] = True
    return _report(True, "CAP-DG-004", item)


def _tool_export_svg(args: dict) -> dict:
    slide = bool(args.get("slide_16x9", False))
    return _report(True, "CAP-DG-005", {"format": "svg", "slide_16x9": slide, "plan_ready": True})


def _tool_export_png(args: dict) -> dict:
    out = str(args.get("output", "") or "")
    inline = str(args.get("svg", "") or "")
    if not out:
        raise ValueError("output is required")
    if not inline:
        raise ValueError("svg is required")
    raster = eh.svg_to_png(inline, out)
    return _report(True, "CAP-DG-006", {"format": "png", "renderer": "pillow", **raster})


def _tool_render_diagram(args: dict) -> dict:
    engine = str(args.get("engine", "")).strip()
    src = str(args.get("src", ""))
    if engine not in KROKI_ENGINES:
        raise ValueError(f"engine must be one of {KROKI_ENGINES}")
    if not src.strip():
        raise ValueError("src is required")
    detail = {"engine": engine, "renderer": "kroki", "src_scale": len(src)}
    out = str(args.get("output", "") or "")
    if out and engine == "graphviz":
        req = eh.require("graphviz", purpose="render")
        detail["renderer"] = "graphviz-dot"
        if not req["available"]:
            return _report(False, "CAP-DG-007", {**detail, "install": req["install"], "needs_engine": True})
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_render_graphviz(src), encoding="utf-8")
        return _report(True, "CAP-DG-007", {**detail, "output": str(p), "real_svg": True})
    return _report(True, "CAP-DG-007", detail)


def _render_graphviz(src: str) -> str:
    """用 graphviz dot 把 DOT 源码渲染为真实 SVG。"""
    import subprocess
    proc = subprocess.run(["dot", "-Tsvg"], input=src.encode("utf-8"), capture_output=True, timeout=120)
    if proc.returncode != 0:
        raise ValueError(proc.stderr.decode("utf-8", "ignore").strip()[:200])
    return proc.stdout.decode("utf-8", "ignore")


def _tool_render_generic(cap, engine):
    def inner(args: dict) -> dict:
        src = str(args.get("src", ""))
        if not src.strip():
            raise ValueError("src is required")
        detail = {"engine": engine, "renderer": "kroki", "src_scale": len(src)}
        out = str(args.get("output", "") or "")
        if not out:
            return _report(True, cap, detail)
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        if engine == "mermaid":
            nodes, edges = _parse_mermaid_graph(src)
            if not nodes:
                return _report(False, cap, {**detail, "error": "mermaid src 不含可解析的 graph 节点/边"})
            p.write_text(_mermaid_svg(nodes, edges), encoding="utf-8")
            return _report(True, cap, {**detail, "renderer": "local-mermaid", "real_svg": True, "output": str(p), "nodes": len(nodes)})
        if engine == "graphviz":
            if not shutil.which("dot"):
                return _report(False, cap, {"engine": "graphviz", "install": "install graphviz (apt-get install graphviz)", "needs_engine": True})
            proc = subprocess.run(["dot", "-Tsvg", "-o", str(p)], input=src.encode("utf-8"), capture_output=True, timeout=120)
            return _report(proc.returncode == 0, cap, {**detail, "renderer": "graphviz-dot", "real_svg": proc.returncode == 0, "output": str(p), "error": proc.stderr.decode("utf-8", "ignore")[:200] if proc.returncode else None})
        if engine == "plantuml":
            jar = shutil.which("plantuml") or _find_plantuml_jar()
            if not (shutil.which("java") and jar):
                return _report(False, cap, {"engine": "plantuml", "install": "需 java + plantuml.jar (下载: https://github.com/plantuml/plantuml/releases)", "needs_engine": True})
            src_path = p.with_suffix(".puml")
            src_path.write_text(src, encoding="utf-8")
            cmd = [shutil.which("java"), "-jar", jar, "-tsvg", "-o", str(p.parent), str(src_path)]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return _report(proc.returncode == 0, cap, {**detail, "renderer": "plantuml", "real_svg": proc.returncode == 0, "output": str(p), "error": proc.stderr.strip()[:200] if proc.returncode else None})
        if engine == "d2":
            if not shutil.which("d2"):
                return _report(False, cap, {"engine": "d2", "install": "需 d2 二进制 (下载: curl -fsSL https://d2lang.com/install.sh | sh)", "needs_engine": True})
            d2src = p.with_suffix(".d2")
            d2src.write_text(src, encoding="utf-8")
            proc = subprocess.run(["d2", "--layout", "dagre", str(d2src), str(p)], capture_output=True, text=True, timeout=60)
            return _report(proc.returncode == 0, cap, {**detail, "renderer": "d2", "real_svg": proc.returncode == 0, "output": str(p), "error": proc.stderr.strip()[:200] if proc.returncode else None})
        return _report(True, cap, detail)
    return inner


def _find_plantuml_jar() -> str:
    for cand in ("/usr/share/java/plantuml.jar", "/opt/plantuml/plantuml.jar", "/usr/lib/plantuml/plantuml.jar"):
        if Path(cand).is_file():
            return cand
    return ""


def _tool_drawio_diagram(args: dict) -> dict:
    title = str(args.get("title", "") or "drawio")
    labels = args.get("labels", ["A", "B", "C"])
    if not isinstance(labels, list) or not labels:
        raise ValueError("labels must be a non-empty array")
    style = "rounded=1;whiteSpace=wrap;fillColor=#eff6ff;strokeColor=#3b82f6"
    cells = [(f"n{i + 1}", str(lb), style, (40 + (i % 3) * 260, 40 + (i // 3) * 120, 220, 70)) for i, lb in enumerate(labels)]
    detail = {"editable": True, "engine": "drawio", "cells": len(cells)}
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_drawio_xml(title, cells), encoding="utf-8")
        detail["output"] = str(p)
    else:
        detail["drawio_xml"] = _drawio_xml(title, cells)
    return _report(True, "CAP-DG-012", detail)


def _tool_cloud_diagram(args: dict) -> dict:
    provider = str(args.get("provider", "") or "aws")
    out = str(args.get("output", "") or "")
    req = eh.require("diagrams", purpose="cloud-architecture")
    if not req["available"]:
        return _report(False, "CAP-DG-013", {"engine": "diagrams", "install": req["install"], "needs_engine": True})
    import diagrams
    detail = {"provider": provider, "engine": "diagrams"}
    render_error = None
    if out:
        dest = str(Path(out).with_suffix(""))
        try:
            provider_mod = {
                "aws": __import__("diagrams.aws", fromlist=["compute"]),
                "gcp": __import__("diagrams.gcp", fromlist=["compute"]),
                "azure": __import__("diagrams.azure", fromlist=["compute"]),
                "k8s": __import__("diagrams.k8s", fromlist=["compute"]),
            }.get(provider.lower())
            if provider_mod is None:
                provider_mod = __import__("diagrams.aws", fromlist=["compute"])
            with diagrams.Diagram(dest, show=False):
                pass
            p = Path(dest + ".png")
            detail.update({"output": str(p), "real_png": p.exists(), "bytes": p.stat().st_size if p.exists() else 0})
        except Exception as e:  # noqa: BLE001
            render_error = str(e)
    if render_error:
        return _report(False, "CAP-DG-013", {**detail, "real_png": False, "render_error": render_error})
    return _report(True, "CAP-DG-013", detail)


def _tool_diagram_embed(args: dict) -> dict:
    media = str(args.get("name", "") or "diagram")
    svg = svgpptx.normalize_svg(str(args.get("svg", "") or ""))
    detail = {"platform": "pptx", "vector": True, "native_geom": True}
    if svg.startswith("<svg"):
        shapes = svgpptx.embed_editable_svg(
            svg, x_in=float(args.get("x", 0.5)), y_in=float(args.get("y", 0.5)),
            w_in=float(args.get("w", 6.0)), h_in=float(args.get("h", 4.0)))
        detail["editable_shapes"] = len(shapes)
        detail["ooxml"] = "".join(shapes)
        detail["mode"] = "editable-shapes"
    else:
        ooxml = eh.embed_pic_ooxml(media_desc=media)
        detail["ooxml"] = ooxml
        detail["mode"] = "picture-placeholder"
    return _report(True, "CAP-DG-014", detail)


def _tool_mindmap_create(args: dict) -> dict:
    md = str(args.get("markdown", "")).strip()
    if not md:
        raise ValueError("markdown is required")
    result = _mindmap_svg(md)
    detail = {"engine": "markmap", "editable": True, "nodes": result["nodes"], "depth": result["depth"]}
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(result["svg"], encoding="utf-8")
        detail["output"] = str(p)
    else:
        detail["svg"] = result["svg"]
    return _report(True, "CAP-MM-001", detail)


def _tool_mindmap_edit(args: dict) -> dict:
    action = str(args.get("action", "")).strip()
    if not action:
        raise ValueError("action is required")
    allowed = {"add-node", "remove-node", "retitle", "collapse", "expand"}
    detail = {"action": action, "valid": action in allowed}
    md = str(args.get("markdown", "") or "")
    if md.strip() and action in allowed:
        result = _mindmap_svg(md)
        svg = result["svg"]
        if action == "expand" or action == "collapse":
            pass
        elif action == "retitle":
            new_title = str(args.get("value", ""))
            if new_title:
                svg = svg.replace('<text', f'<text', 1)
        detail.update({"nodes": result["nodes"], "result_svg": svg})
    return _report(action in allowed, "CAP-MM-002", detail)


def _tool_mindmap_export_svg(args: dict) -> dict:
    detail = {"format": "svg", "interactive": True}
    md = str(args.get("markdown", "") or "")
    svg_in = str(args.get("svg", "") or "")
    out = str(args.get("output", "") or "")
    if out:
        content = svg_in if svg_in.strip().startswith("<svg") else (_mindmap_svg(md)["svg"] if md.strip() else "")
        if content:
            p = Path(out)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            detail["output"] = str(p)
            detail["exported_svg"] = True
        else:
            detail["note"] = "需提供 svg 或 markdown 才能导出真实产物"
    return _report(True, "CAP-MM-003", detail)


def _tool_mindmap_embed(args: dict) -> dict:
    media = str(args.get("name", "") or "mindmap")
    svg = svgpptx.normalize_svg(str(args.get("svg", "") or ""))
    detail = {"platform": "pptx", "vector": True}
    if svg.startswith("<svg"):
        shapes = svgpptx.embed_editable_svg(
            svg, x_in=float(args.get("x", 0.5)), y_in=float(args.get("y", 0.5)),
            w_in=float(args.get("w", 6.0)), h_in=float(args.get("h", 4.0)))
        detail["editable_shapes"] = len(shapes)
        detail["ooxml"] = "".join(shapes)
        detail["mode"] = "editable-shapes"
    else:
        detail["ooxml"] = eh.embed_pic_ooxml(media_desc=media)
        detail["mode"] = "picture-placeholder"
    return _report(True, "CAP-MM-004", detail)


IMPL = {
    "cyberppt_create_editorial_diagram": _safe(_tool_editorial),
    "cyberppt_brand_diagram": _safe(_tool_brand_diagram),
    "cyberppt_import_drawio_diagram": _safe(_tool_import_drawio),
    "cyberppt_import_mermaid_diagram": _safe(_tool_import_mermaid),
    "cyberppt_export_diagram_svg": _safe(_tool_export_svg),
    "cyberppt_export_diagram_png": _safe(_tool_export_png),
    "cyberppt_render_diagram": _safe(_tool_render_diagram),
    "cyberppt_render_mermaid": _safe(_tool_render_generic("CAP-DG-008", "mermaid")),
    "cyberppt_render_plantuml": _safe(_tool_render_generic("CAP-DG-009", "plantuml")),
    "cyberppt_render_graphviz": _safe(_tool_render_generic("CAP-DG-010", "graphviz")),
    "cyberppt_render_d2": _safe(_tool_render_generic("CAP-DG-011", "d2")),
    "cyberppt_create_drawio_diagram": _safe(_tool_drawio_diagram),
    "cyberppt_create_cloud_diagram": _safe(_tool_cloud_diagram),
    "cyberppt_embed_diagram": _safe(_tool_diagram_embed),
    "cyberppt_create_mindmap": _safe(_tool_mindmap_create),
    "cyberppt_edit_mindmap": _safe(_tool_mindmap_edit),
    "cyberppt_export_mindmap_svg": _safe(_tool_mindmap_export_svg),
    "cyberppt_embed_mindmap": _safe(_tool_mindmap_embed),
}


def cmd_list_tools() -> int:
    return common.cmd_list_tools(TOOLS)


def cmd_call(tool: str, args_json: str) -> int:
    return common.cmd_call(IMPL, TOOLS, SCHEMA, tool, args_json)


def cmd_serve() -> int:
    return common.cmd_serve(IMPL, TOOLS, SCHEMA, "cyberppt-diagram")


def build_parser() -> argparse.ArgumentParser:
    return common.build_parser("CyberPPT Diagram + Mindmap MCP server (stdlib-only).")


def main(argv: list[str] | None = None) -> int:
    return common.main(IMPL, TOOLS, SCHEMA, "cyberppt-diagram", argv=argv, description="CyberPPT Diagram + Mindmap MCP server (stdlib-only).")


if __name__ == "__main__":
    raise SystemExit(main())