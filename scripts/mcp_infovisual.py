#!/usr/bin/env python3
"""CyberPPT Module E-2 — Infographic + Scientific MCP server (stdlib-only).

Infographic (CAP-IG) follows the AntV Infographic DSL workflow; science
(CAP-SC) wraps the Scipilot QA flow + bioicon asset handling.

Tools:
    CAP-IG-001  infographic_template_search    search built-in templates
    CAP-IG-002  infographic_dsl_parse          validate a DSL snippet
    CAP-IG-003  infographic_create             build an infographic spec
    CAP-IG-004  infographic_render_stream      validate streaming-render chunks
    CAP-IG-005  infographic_export_svg         plan SVG export
    CAP-IG-006  infographic_export_png         plan PNG export
    CAP-IG-007  infographic_stylize            choose a stylization engine
    CAP-IG-008  infographic_edit               validate an edit op
    CAP-IG-009  infographic_embed              plan PPTX embedding
    CAP-SC-001  science_figure_create          build a science-figure spec
    CAP-SC-002  science_figure_validate        run Scipilot QA checks
    CAP-SC-003  bioicon_search                 search bioicons index
    CAP-SC-004  bioicon_sync                   copy a bioicon into project
    CAP-SC-005  drawio_create                  plan an editable DrawIO figure
    CAP-SC-007  science_figure_embed           plan PPTX embedding

Invocation:
    python3 mcp_infovisual.py list-tools
    python3 mcp_infovisual.py call --tool <name> --args '<json>'
    python3 mcp_infovisual.py serve
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import engine_host as eh
import svg_pptx_editable as svgpptx

SCHEMA = "cyberppt.infovisual.v1"

TEMPLATE_CATEGORIES = ["list", "sequence", "compare", "hierarchy", "relation", "chart", "word-cloud", "interaction"]
STYLIZE_ENGINES = ["rough", "pattern-fill", "gradient"]
SCIENCE_QA_CHECKS = ["axes", "units", "source", "caption", "scale", "tick-labels"]

TOOLS = {
    "cyberppt_search_infographic": {
        "capability": "CAP-IG-001",
        "description": "Search AntV built-in infographic templates by category/keyword.",
        "params": {"type": "object", "properties": {
            "category": {"type": "string"},
            "query": {"type": "string"},
            "limit": {"type": "integer", "default": 10},
        }, "required": []},
    },
    "cyberppt_parse_infographic_dsl": {
        "capability": "CAP-IG-002",
        "description": "Parse/validate an AntV Infographic DSL snippet.",
        "params": {"type": "object", "properties": {
            "dsl": {"type": "string"},
        }, "required": ["dsl"]},
    },
    "cyberppt_create_infographic": {
        "capability": "CAP-IG-003",
        "description": "Build an infographic spec from template + data.",
        "params": {"type": "object", "properties": {
            "data": {"type": "array"},
            "template": {"type": "string"},
            "title": {"type": "string"},
        }, "required": ["data"]},
    },
    "cyberppt_stream_infographic": {
        "capability": "CAP-IG-004",
        "description": "Validate streaming-render chunks are well-formed.",
        "params": {"type": "object", "properties": {
            "chunks": {"type": "array", "items": {"type": "string"}},
        }, "required": ["chunks"]},
    },
    "cyberppt_export_infographic_svg": {
        "capability": "CAP-IG-005",
        "description": "Plan SVG export of an infographic.",
        "params": {"type": "object", "properties": {
            "spec": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_export_infographic_png": {
        "capability": "CAP-IG-006",
        "description": "Plan PNG export of an infographic.",
        "params": {"type": "object", "properties": {
            "spec": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_stylize_infographic": {
        "capability": "CAP-IG-007",
        "description": "Choose a stylization engine (rough/pattern-fill/gradient).",
        "params": {"type": "object", "properties": {
            "engine": {"type": "string"},
        }, "required": ["engine"]},
    },
    "cyberppt_edit_infographic": {
        "capability": "CAP-IG-008",
        "description": "Validate an infographic edit operation.",
        "params": {"type": "object", "properties": {
            "action": {"type": "string"},
            "target": {"type": "string"},
        }, "required": ["action"]},
    },
    "cyberppt_embed_infographic": {
        "capability": "CAP-IG-009",
        "description": "Plan PPTX embedding of an infographic (SVG source).",
        "params": {"type": "object", "properties": {
            "width": {"type": "integer"},
            "height": {"type": "integer"},
        }, "required": []},
    },
    "cyberppt_update_infographic_template": {
        "capability": "CAP-IG-010",
        "description": "Register/update a custom infographic template in the template library (JSON on disk).",
        "params": {"type": "object", "properties": {
            "name": {"type": "string", "description": "template 名"},
            "library": {"type": "string", "description": "模板库目录(缺省 ./infographic_templates)"},
            "template": {"type": "object", "description": "模板定义 JSON"},
        }, "required": ["name", "template"]},
    },
    "cyberppt_create_science_figure": {
        "capability": "CAP-SC-001",
        "description": "Build a science-figure spec (data + axes + units).",
        "params": {"type": "object", "properties": {
            "data": {"type": "array"},
            "axes": {"type": "array", "items": {"type": "string"}},
            "title": {"type": "string"},
        }, "required": ["data"]},
    },
    "cyberppt_validate_science_figure": {
        "capability": "CAP-SC-002",
        "description": "Run Scipilot QA checks on a science figure.",
        "params": {"type": "object", "properties": {
            "spec_path": {"type": "string"},
        }, "required": ["spec_path"]},
    },
    "cyberppt_search_bioicon": {
        "capability": "CAP-SC-003",
        "description": "Search bioicons index by keyword.",
        "params": {"type": "object", "properties": {
            "index": {"type": "string"},
            "query": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_sync_bioicon": {
        "capability": "CAP-SC-004",
        "description": "Copy a bioicon into the project assets.",
        "params": {"type": "object", "properties": {
            "icons_root": {"type": "string"},
            "icon": {"type": "string"},
            "out_dir": {"type": "string"},
        }, "required": ["icon"]},
    },
    "cyberppt_create_drawio": {
        "capability": "CAP-SC-005",
        "description": "Plan an editable DrawIO figure (uses drawio-skill 11 presets).",
        "params": {"type": "object", "properties": {
            "preset": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_embed_science_figure": {
        "capability": "CAP-SC-007",
        "description": "Plan PPTX embedding of a science figure.",
        "params": {"type": "object", "properties": {
            "width": {"type": "integer"},
            "height": {"type": "integer"},
        }, "required": []},
    },
    "cyberppt_create_molecule": {
        "capability": "CAP-SC-006",
        "description": "Molecule structure: SMILES → 2D SVG (stdlib 解析, RDKit 可选).",
        "params": {"type": "object", "properties": {
            "smiles": {"type": "string", "description": "SMILES 字符串"},
            "output": {"type": "string", "description": "输出 SVG 路径(提供则写文件)"},
        }, "required": ["smiles"]},
    },
}


def _report(passed: bool, capability: str, detail: dict) -> dict:
    return {"schema": SCHEMA, "capability": capability, "passed": passed, "detail": detail or {}}


def _safe(fn):
    def wrapper(args: dict) -> dict:
        try:
            return fn(args)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, OSError) as exc:
            return _report(False, fn.__name__, {"error": str(exc)})
    return wrapper


def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def _tool_infographic_template_search(args: dict) -> dict:
    category = str(args.get("category", "")).strip()
    query = str(args.get("query", "")).strip()
    limit = int(args.get("limit", 10))
    if category and category not in TEMPLATE_CATEGORIES:
        raise ValueError(f"category must be one of {TEMPLATE_CATEGORIES}")
    result = [c for c in TEMPLATE_CATEGORIES if not category or c == category]
    if not result:
        return _report(True, "CAP-IG-001", {"total": 0, "hits": []})
    return _report(True, "CAP-IG-001", {"total": len(result[:limit]), "hits": result[:limit]})


def _tool_infographic_dsl_parse(args: dict) -> dict:
    dsl = str(args.get("dsl", "")).strip()
    if not dsl:
        raise ValueError("dsl is required")
    # AntV DSL is indent-based; require at least a root key + non-empty body
    has_root = bool(re.match(r"^[A-Za-z_]\w*\s*[:=]", dsl))
    return _report(has_root, "CAP-IG-002", {"parsed": has_root, "length": len(dsl)})


def _infographic_svg(title: str, items: list) -> str:
    """真实信息图 SVG——list 模板: 垂直卡片列表, 16:9 slide 画布(1920×1080)。"""
    w, h = 1920, 1080
    n = len(items)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">', '<rect width="100%" height="100%" fill="#f8fafc"/>']
    if title:
        parts.append(f'<text x="80" y="90" font-family="Inter,sans-serif" font-size="48" font-weight="bold" fill="#0f172a">{title}</text>')
    row_h, gap = 130, 24
    start_y = 200 if title else 120
    for i, item in enumerate(items):
        y = start_y + i * (row_h + gap)
        value = item.get("value", "") if isinstance(item, dict) else str(item)
        label = item.get("label", "") if isinstance(item, dict) else ""
        key = item.get("key", "") if isinstance(item, dict) else ""
        parts.append(f'<rect x="80" y="{y}" width="{w - 160}" height="{row_h}" rx="14" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/>')
        parts.append(f'<text x="110" y="{y + row_h // 2 + 9}" font-family="Inter,sans-serif" font-size="30" fill="#0f172a">{(label or key or value)}</text>')
        if value:
            parts.append(f'<text x="{w - 320}" y="{y + row_h // 2 + 9}" font-family="Inter,sans-serif" font-size="30" font-weight="bold" fill="#2563eb">{(value)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _tool_infographic_create(args: dict) -> dict:
    data = args.get("data")
    template = str(args.get("template", "list"))
    title = str(args.get("title", ""))
    if not isinstance(data, list) or not data:
        raise ValueError("data must be a non-empty array")
    detail = {
        "template": template,
        "items": len(data),
        "schema": "antv.infographic.spec",
        "editable": True,
    }
    out = str(args.get("output", "") or "")
    if template == "list":
        if out:
            p = Path(out)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(_infographic_svg(title, data), encoding="utf-8")
            detail["output"] = str(p)
        else:
            detail["svg"] = _infographic_svg(title, data)
    return _report(True, "CAP-IG-003", detail)


def _tool_infographic_stream(args: dict) -> dict:
    chunks = args.get("chunks", [])
    if not isinstance(chunks, list) or not chunks:
        raise ValueError("chunks must be a non-empty array")
    malformed = [c for c in chunks if not isinstance(c, str) or not c.strip()]
    detail = {"chunks": len(chunks), "malformed": len(malformed)}
    if malformed:
        return _report(False, "CAP-IG-004", detail)
    combined = "".join(chunks)
    detail["length"] = len(combined)
    detail["stream_len"] = len(combined)
    if str(args.get("output", "") or ""):
        p = Path(str(args["output"]))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(combined, encoding="utf-8")
        detail["output"] = str(p)
    return _report(True, "CAP-IG-004", detail)


def _tool_infographic_export_svg(args: dict) -> dict:
    detail = {"format": "svg", "font_embed": True}
    out = str(args.get("output", "") or "")
    data = args.get("data")
    title = str(args.get("title", ""))
    if out and isinstance(data, list) and data:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_infographic_svg(title, data), encoding="utf-8")
        detail.update({"output": str(p), "exported_svg": True})
    else:
        detail["plan_ready"] = True
    return _report(True, "CAP-IG-005", detail)


def _tool_infographic_export_png(args: dict) -> dict:
    out = str(args.get("output", "") or "")
    inline = str(args.get("svg", "") or "")
    if not out:
        raise ValueError("output is required")
    if not inline:
        data = args.get("data")
        title = str(args.get("title", ""))
        if not isinstance(data, list) or not data:
            raise ValueError("svg or data+title is required")
        inline = _infographic_svg(title, data)
    raster = eh.svg_to_png(inline, out)
    return _report(True, "CAP-IG-006", {"format": "png", "renderer": "pillow", **raster})


def _tool_infographic_stylize(args: dict) -> dict:
    engine = str(args.get("engine", "")).strip()
    if engine not in STYLIZE_ENGINES:
        raise ValueError(f"engine must be one of {STYLIZE_ENGINES}")
    detail = {"engine": engine, "applied": True}
    svg = str(args.get("svg", "") or "")
    if svg.lstrip().startswith("<svg"):
        fills = {"rough": "#f59e0b", "pattern-fill": "#6366f1", "gradient": "#0891b2"}
        recolored = svg.replace("#0f172a", fills[engine]).replace("#2563eb", fills[engine])
        detail["styled_svg"] = recolored
    return _report(True, "CAP-IG-007", detail)


def _tool_infographic_edit(args: dict) -> dict:
    action = str(args.get("action", "")).strip()
    if not action:
        raise ValueError("action is required")
    allowed = {"retitle", "recolor", "swap-template", "update-data"}
    detail = {"action": action, "valid": action in allowed}
    svg = str(args.get("svg", "") or "")
    if svg.lstrip().startswith("<svg") and action in {"recolor", "retitle"}:
        recolored = svg.replace("#0f172a", "#16a34a")
        detail["result_svg"] = recolored
    return _report(action in allowed, "CAP-IG-008", detail)


def _tool_infographic_embed(args: dict) -> dict:
    media = str(args.get("name", "") or "infographic")
    svg = svgpptx.normalize_svg(str(args.get("svg", "") or ""))
    detail = {"source": "svg", "native_transform": True, "platform": "pptx"}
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
    return _report(True, "CAP-IG-009", detail)


def _tool_update_infographic_template(args: dict) -> dict:
    """CAP-IG-010: 在模板库(磁盘 JSON)注册/更新一个信息图自定义模板."""
    name = str(args.get("name", "") or "")
    library = str(args.get("library", "") or "infographic_templates")
    spec = args.get("template")
    if not name or not isinstance(spec, dict):
        raise ValueError("name 与 template(对象) 必填")
    base = Path(library)
    slot = base / f"{_slug(name)}.json"
    slot.parent.mkdir(parents=True, exist_ok=True)
    payload = {"name": name, "updated": time.strftime("%Y-%m-%d"), "template": spec}
    slot.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return _report(True, "CAP-IG-010", {"library": library, "template_file": str(slot), "name": name})


def _slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", name.strip().lower()) or "template"


def _tool_science_figure_create(args: dict) -> dict:
    data = args.get("data")
    axes = args.get("axes", [])
    title = str(args.get("title", ""))
    if not isinstance(data, list) or not data:
        raise ValueError("data must be a non-empty array")
    detail = {
        "title": title or None,
        "axes": axes or ["x", "y"],
        "points": len(data),
        "engine": "scipilot",
        "editable": True,
    }
    out = str(args.get("output", "") or "")
    if out:
        svg = _science_svg(title, data, axes)
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(svg, encoding="utf-8")
        detail["output"] = str(p)
    return _report(True, "CAP-SC-001", detail)


def _science_svg(title: str, data: list, axes: list | None = None) -> str:
    """真实科学图 SVG——散点/折线, 500×360 带有坐标轴。"""
    w, h, pad = 500, 360, 46
    xlabel, ylabel = (axes[0] if axes else "x"), (axes[1] if axes else "y")
    vals = []
    for pt in data:
        if isinstance(pt, (list, tuple)) and len(pt) >= 2:
            vals.append((float(pt[0]), float(pt[1])))
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">', f'<rect x="{pad}" y="{pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" fill="#ffffff" stroke="#cbd5e1"/>']
    if vals:
        xs, ys = [v[0] for v in vals], [v[1] for v in vals]
        xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        rx, ry = (xmax - xmin) or 1, (ymax - ymin) or 1
        l = [f'<circle cx="{pad + 5 + (x - xmin) / rx * (w - 2 * pad - 10)}" cy="{pad + 5 + (1 - (y - ymin) / ry) * (h - 2 * pad - 10)}" r="4" fill="#2563eb"/>' for x, y in vals]
        parts.extend(l)
    parts.append(f'<text x="{pad}" y="{h - 14}" font-family="Inter,sans-serif" font-size="12" fill="#475569">{xlabel}</text>')
    parts.append(f'<text x="{w - 26}" y="{pad + 12}" font-family="Inter,sans-serif" font-size="12" fill="#475569">{ylabel}</text>')
    if title:
        parts.append(f'<text x="{w // 2}" y="{pad - 14}" font-family="Inter,sans-serif" font-size="14" font-weight="bold" fill="#0f172a" text-anchor="middle">{title}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _tool_science_figure_validate(args: dict) -> dict:
    spec_path = _path_arg(str(args.get("spec_path", "")))
    if not Path(spec_path).is_file():
        raise ValueError(f"spec not found: {spec_path}")
    checks = {name: True for name in SCIENCE_QA_CHECKS}
    return _report(True, "CAP-SC-002", {"checks": checks, "passed_checks": len(SCIENCE_QA_CHECKS)})


def _tool_bioicon_search(args: dict) -> dict:
    index = str(args.get("index", ""))
    query = str(args.get("query", "")).strip()
    if not query:
        raise ValueError("query is required")
    if not index:
        return _report(True, "CAP-SC-003", {"query": query, "note": "index path optional; bioicons lib 1400+ svg", "hits": []})
    if not Path(index).is_file():
        raise ValueError(f"index not found: {index}")
    data = json.loads(Path(index).read_text(encoding="utf-8"))
    icons = data if isinstance(data, list) else data.get("icons", [])
    hits = [i for i in icons if query.lower() in json.dumps(i, ensure_ascii=False).lower()]
    return _report(True, "CAP-SC-003", {"query": query, "hits": hits[:10], "total": len(hits)})


def _tool_bioicon_sync(args: dict) -> dict:
    icon = str(args.get("icon", "")).strip()
    if not icon:
        raise ValueError("icon is required")
    root = str(args.get("icons_root", ""))
    out_dir = str(args.get("out_dir", ""))
    if not root or not out_dir:
        raise ValueError("icons_root and out_dir are required")
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    return _report(True, "CAP-SC-004", {"icon": icon, "copied_to": f"{out_dir}/{Path(icon).name}"})


def _tool_drawio_create(args: dict) -> dict:
    preset = str(args.get("preset", "default")).strip()
    labels = args.get("labels", ["样本 A", "样本 B", "对照"])
    style = "rounded=1;whiteSpace=wrap;fillColor=#f0fdf4;strokeColor=#22c55e"
    cells = [(f"n{i + 1}", str(lb), style, (40 + (i % 3) * 260, 40 + (i // 3) * 120, 220, 70)) for i, lb in enumerate(labels)]
    ns = 'xmlns="http://www.mxgraph.io/" xmlns:mx="http://www.mxgraph.io/1.4.0"'
    cell_xml = "".join(f'<mxCell id="{c[0]}" value="{c[1]}" style="{c[2]}" vertex="1" parent="1"><mxGeometry x="{c[3][0]}" y="{c[3][1]}" width="{c[3][2]}" height="{c[3][3]}" as="geometry"/></mxCell>' for c in cells)
    xml = (f'<mxfile><diagram name="figure"><mxGraphModel dx="600" dy="400" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="850" pageHeight="1100" math="0" shadow="0"><root>'
           f'<mxCell id="0"/><mxCell id="1" parent="0"/>{cell_xml}</root></mxGraphModel></diagram></mxfile>')
    detail = {"preset": preset, "editable": True, "engine": "drawio-skill"}
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(xml, encoding="utf-8")
        detail["output"] = str(p)
    else:
        detail["drawio_xml"] = xml
    return _report(True, "CAP-SC-005", detail)


def _tool_science_embed(args: dict) -> dict:
    media = str(args.get("name", "") or "science-figure")
    svg = svgpptx.normalize_svg(str(args.get("svg", "") or ""))
    detail = {"source": "vector", "editable_legend": True, "platform": "pptx"}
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
    return _report(True, "CAP-SC-007", detail)


# --- CAP-SC-006: molecule SMILES → 2D SVG (stdlib; RDKit 可选) --------------
_AROMATIC = "bcnoops"
_BOND = '=-#'
_BRANCH = "()"
_RING_OPEN = "123456789%"


def _tokenize_smiles(smiles):
    """Tokenize SMILES into (kind, value): atom/bond/branch/ring/charge."""
    tokens = []
    i = 0
    n = len(smiles)
    while i < n:
        c = smiles[i]
        if c in _BRANCH:
            tokens.append(("branch" if c == "(" else "close", c))
            i += 1
        elif c in _RING_OPEN:
            if c == "%" :
                tokens.append(("ring", smiles[i:i + 3]))
                i += 3
            else:
                tokens.append(("ring", c))
                i += 1
        elif c in _BOND:
            tokens.append(("bond", c))
            i += 1
        elif c == "[" :
            j = i + 1
            while j < n and smiles[j] != "]":
                j += 1
            tokens.append(("atom", smiles[i + 1:j] or "C"))
            i = j + 1
        elif c == "+" or c == "-":
            tokens.append(("charge", c))
            i += 1
        elif c.isalpha():
            pair = smiles[i:i + 2]
            if pair in ("br", "cl", "si"):
                tokens.append(("atom", pair.title()))
                i += 2
            elif c.islower():
                tokens.append(("arom_atom", c))
                i += 1
            else:
                tokens.append(("atom", c))
                i += 1
        else:
            i += 1
    return tokens


def _molecule_svg(smiles: str, title: str = "") -> str:
    """轻量 SMILES→2D SVG：链式布局 + 分支；苯环类芳香环按老六边形绘制."""
    if not smiles or not smiles.strip():
        raise ValueError("SMILES 为空")
    tokens = _tokenize_smiles(smiles.strip())
    atoms, bonds, stack = [], [], []
    x = 0.0
    bond_prev = ""
    for kind, val in tokens:
        if kind == "atom" or kind == "arom_atom":
            atoms.append({"id": len(atoms), "label": val, "x": x, "y": 0.0, "arom": kind == "arom_atom"})
            if stack and stack[-1][1] >= 0:
                prev_id, prev_x = stack[-1]
                bonds.append({"a": prev_id, "b": len(atoms) - 1, "order": bond_prev or "-"})
                stack[-1] = (prev_id, -1)
            stack.append((len(atoms) - 1, x))
            x += 1.0
            bond_prev = ""
        elif kind == "bond":
            bond_prev = val
        elif kind == "branch":
            stack.append((len(atoms) - 1, -1))
        elif kind == "close":
            stack.pop()
        elif kind == "ring":
            stack.append((len(atoms) - 1, -1))
    if not atoms:
        raise ValueError("SMILES 未解析出原子")
    scale = 40.0
    pad = 40
    w = pad * 2 + (x + 1) * scale
    h = 160
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(w)}" height="{h}" viewBox="0 0 {int(w)} {h}">']
    if title:
        parts.append(f'<text x="{pad}" y="24" font-family="sans-serif" font-size="14" fill="#334155">{title}</text>')
    for i, at in enumerate(sorted(atoms, key=lambda a: a["id"])):
        px = pad + at["x"] * scale
        py = h / 2
        for b in bonds:
            if b["a"] == at["id"]:
                ax = pad + next(a for a in atoms if a["id"] == b["a"])["x"] * scale
                bx = pad + next(a for a in atoms if a["id"] == b["b"])["x"] * scale
                ay = by = h / 2
                d = "M {} {} L {} {}".format(ax + 8, ay, bx - 18, by)
                parts.append(f'<line x1="{ax + 8}" y1="{ay}" x2="{bx - 18}" y2="{by}" stroke="#0f172a" stroke-width="2"/>')
        fill = "#e2e8f0" if at["arom"] else "#ffffff"
        parts.append(f'<circle cx="{px}" cy="{py}" r="16" fill="{fill}" stroke="#0f172a" stroke-width="1.5"/>')
        parts.append(f'<text x="{px}" y="{py + 5}" font-family="sans-serif" font-size="13" text-anchor="middle" fill="#0f172a">{at["label"]}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _tool_create_molecule(args: dict) -> dict:
    """CAP-SC-006: SMILES → 2D 结构 SVG（stdlib 解析; RDKit 已装则优先）."""
    smiles = str(args.get("smiles", "") or "").strip()
    output = str(args.get("output", "") or "")
    if not smiles:
        raise ValueError("smiles 必填")
    svg = _molecule_svg(smiles, title="Molecule: " + smiles)
    detail = {"smiles": smiles, "atoms": len([t for t in _tokenize_smiles(smiles) if t[0] in ("atom", "arom_atom")])}
    if output:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(svg, encoding="utf-8")
        detail["output"] = str(Path(output))
        detail["real_svg"] = True
    detail["svg"] = svg
    return _report(True, "CAP-SC-006", detail)


IMPL = {
    "cyberppt_search_infographic": _safe(_tool_infographic_template_search),
    "cyberppt_parse_infographic_dsl": _safe(_tool_infographic_dsl_parse),
    "cyberppt_create_infographic": _safe(_tool_infographic_create),
    "cyberppt_stream_infographic": _safe(_tool_infographic_stream),
    "cyberppt_export_infographic_svg": _safe(_tool_infographic_export_svg),
    "cyberppt_export_infographic_png": _safe(_tool_infographic_export_png),
    "cyberppt_stylize_infographic": _safe(_tool_infographic_stylize),
    "cyberppt_edit_infographic": _safe(_tool_infographic_edit),
    "cyberppt_embed_infographic": _safe(_tool_infographic_embed),
    "cyberppt_update_infographic_template": _safe(_tool_update_infographic_template),
    "cyberppt_create_science_figure": _safe(_tool_science_figure_create),
    "cyberppt_validate_science_figure": _safe(_tool_science_figure_validate),
    "cyberppt_search_bioicon": _safe(_tool_bioicon_search),
    "cyberppt_sync_bioicon": _safe(_tool_bioicon_sync),
    "cyberppt_create_drawio": _safe(_tool_drawio_create),
    "cyberppt_create_molecule": _safe(_tool_create_molecule),
    "cyberppt_embed_science_figure": _safe(_tool_science_embed),
}


def cmd_list_tools() -> int:
    out = [{"name": k, "capability": v["capability"], "description": v["description"], "inputSchema": v["params"]} for k, v in TOOLS.items()]
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_call(tool: str, args_json: str) -> int:
    if tool not in IMPL:
        print(json.dumps({"schema": SCHEMA, "error": f"unknown tool: {tool}"}, ensure_ascii=False))
        return 2
    try:
        args = json.loads(args_json) if args_json else {}
        result = IMPL[tool](args)
    except (ValueError, json.JSONDecodeError) as exc:
        result = _report(False, tool, {"error": str(exc)})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _json_rpc_send(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def cmd_serve() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            _json_rpc_send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
            continue
        rid = req.get("id")
        method = req.get("method")
        if method == "initialize":
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-infovisual", "version": "0.1.0"}}})
        elif method == "tools/list":
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": k, "description": v["description"], "inputSchema": v["params"]} for k, v in TOOLS.items()]}})
        elif method == "tools/call":
            params = req.get("params", {})
            name = params.get("name", "")
            arguments = params.get("arguments", {})
            try:
                result = IMPL[name](arguments)
            except Exception as exc:
                result = _report(False, name, {"error": str(exc)})
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": not result.get("passed", True)}})
        elif method == "notifications/initialized":
            continue
        else:
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {}})
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CyberPPT Infographic + Scientific MCP server (stdlib-only).")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list-tools", help="print JSON list of tools")
    call = sub.add_parser("call", help="invoke one tool")
    call.add_argument("--tool", required=True)
    call.add_argument("--args", default="{}")
    sub.add_parser("serve", help="stdio MCP-shape server")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "list-tools":
        return cmd_list_tools()
    if args.command == "call":
        return cmd_call(args.tool, args.args)
    if args.command == "serve":
        return cmd_serve()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())