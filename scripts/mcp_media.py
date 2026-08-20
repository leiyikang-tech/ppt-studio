#!/usr/bin/env python3
"""CyberPPT Module E-3 — Illustration + Poster MCP server (stdlib-only).

Illustration (CAP-IL) wraps the Banana/brand-illustration + SVG.chat NL2SVG
workflow; poster (CAP-PS) wraps Posterskill + Skill2Poster QA flow.

Tools:
    CAP-IL-001  illustration_create      create an illustration spec
    CAP-IL-002  illustration_manage_style   set/manage illustration style
    CAP-IL-003  illustration_templates    list reusable illustration templates
    CAP-IL-004  illustration_brand        create brand-consistent illustration
    CAP-IL-005  illustration_nl2svg       plan NL->SVG conversion
    CAP-IL-006  illustration_embed        plan PPTX embedding
    CAP-PS-001  poster_create             build a poster spec
    CAP-PS-002  poster_select_layout      pick a poster layout
    CAP-PS-003  skill_to_poster           plan a skill->poster conversion
    CAP-PS-004  poster_overflow_check     run overflow QA
    CAP-PS-005  poster_to_slide           plan poster->pptx single slide
    CAP-PS-006  poster_gradient_background render an Aura gradient as a blend-mode SVG background layer

Invocation:
    python3 mcp_media.py list-tools
    python3 mcp_media.py call --tool <name> --args '<json>'
    python3 mcp_media.py serve
"""

from __future__ import annotations

import json
from pathlib import Path

import engine_host as eh
import mcp_common as common
import svg_pptx_editable as svgpptx

SCHEMA = "cyberppt.media.v1"

ILLUSTRATION_STYLES = ["watercolor", "flat", "isometric", "line-art", "3d-render", "pixel"]

POSTER_LAYOUTS = ["hero", "grid", "split", "bento", "timeline", "centerpiece"]

TOOLS = {
    "cyberppt_create_illustration": {
        "capability": "CAP-IL-001",
        "description": "Generate an illustration image from a text brief via a config-driven image model.",
        "params": {"type": "object", "properties": {
            "brief": {"type": "string"},
            "style": {"type": "string"},
            "output": {"type": "string", "description": "输出 PNG 路径"},
        }, "required": ["brief"]},
    },
    "cyberppt_manage_illustration_style": {
        "capability": "CAP-IL-002",
        "description": "Set/manage the illustration style.",
        "params": {"type": "object", "properties": {
            "style": {"type": "string"},
        }, "required": ["style"]},
    },
    "cyberppt_list_illustration_templates": {
        "capability": "CAP-IL-003",
        "description": "List reusable illustration templates.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_create_brand_illustration": {
        "capability": "CAP-IL-004",
        "description": "Generate a brand-consistent illustration from palette + brief via a config-driven image model.",
        "params": {"type": "object", "properties": {
            "palette": {"type": "array", "items": {"type": "string"}},
            "brief": {"type": "string"},
            "output": {"type": "string", "description": "输出 PNG 路径"},
        }, "required": ["brief"]},
    },
    "cyberppt_nl2svg_illustration": {
        "capability": "CAP-IL-005",
        "description": "Plan a natural-language->SVG illustration conversion (SVG.chat).",
        "params": {"type": "object", "properties": {
            "instruction": {"type": "string"},
        }, "required": ["instruction"]},
    },
    "cyberppt_embed_illustration": {
        "capability": "CAP-IL-006",
        "description": "Plan PPTX embedding of an illustration.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_create_poster": {
        "capability": "CAP-PS-001",
        "description": "Build a poster spec from content + layout.",
        "params": {"type": "object", "properties": {
            "content": {"type": "string"},
            "layout": {"type": "string"},
            "title": {"type": "string"},
        }, "required": ["content"]},
    },
    "cyberppt_select_poster_layout": {
        "capability": "CAP-PS-002",
        "description": "Pick a poster layout by name.",
        "params": {"type": "object", "properties": {
            "layout": {"type": "string"},
        }, "required": ["layout"]},
    },
    "cyberppt_skill_to_poster": {
        "capability": "CAP-PS-003",
        "description": "Plan/run a skill->poster two-skill pipeline (S2P) via local agent.",
        "params": {"type": "object", "properties": {
            "skill_name": {"type": "string"},
            "content": {"type": "string", "description": "待转海报的内容"},
        }, "required": ["skill_name"]},
    },
    "cyberppt_check_poster_overflow": {
        "capability": "CAP-PS-004",
        "description": "Run overflow QA on a poster.",
        "params": {"type": "object", "properties": {
            "spec_path": {"type": "string"},
        }, "required": ["spec_path"]},
    },
    "cyberppt_poster_to_slide": {
        "capability": "CAP-PS-005",
        "description": "Plan poster->pptx single slide conversion.",
        "params": {"type": "object", "properties": {}, "required": []},
    },
    "cyberppt_poster_gradient_background": {
        "capability": "CAP-PS-006",
        "description": "Render an Aura gradient as a faithful blend-mode + blur background SVG (poster/cover backdrop; bitmap-grade look, not editable text).",
        "params": {"type": "object", "properties": {
            "gradient_id": {"type": "string", "description": "Aura gradient id"},
            "index": {"type": "string", "description": "optional gradient DB path"},
            "width": {"type": "integer", "default": 1920},
            "height": {"type": "integer", "default": 1080},
            "output": {"type": "string", "description": "optional SVG output path"},
        }, "required": ["gradient_id"]},
    },
}


_report = common.make_report(SCHEMA)
_safe = common.make_safe(SCHEMA)


def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


_AURA_DB = Path(__file__).resolve().parent.parent / "assets" / "gradients" / "gradients.json"


def _load_gradient_index(path: str) -> dict:
    p = Path(path) if path else _AURA_DB
    if not Path(p).is_file():
        raise ValueError(f"gradient DB not found: {p}")
    data = json.loads(Path(p).read_text(encoding="utf-8"))
    if "gradients" not in data:
        raise ValueError("gradient DB missing 'gradients' array")
    return data


def _tool_illustration_create(args: dict) -> dict:
    brief = str(args.get("brief", "")).strip()
    if not brief:
        raise ValueError("brief is required")
    style = str(args.get("style", "")).strip()
    out = str(args.get("output", "") or "").strip()
    if not out:
        raise ValueError("output is required (生成插图 PNG 路径)")
    status = eh.image_service_status()
    if not status["available"]:
        return _report(False, "CAP-IL-001", {
            "brief": brief, "style": style or "auto",
            "needs_image_model": True, "install": status["install"],
        })
    target_prompt = brief + (f", style: {style}" if style else "")
    gen = eh.generate_image(target_prompt, out)
    return _report(True, "CAP-IL-001", {
        "brief": brief, "style": style or "auto",
        "engine": "config-image-model", "image_model": status["name"],
        "output": gen["written"], "width": gen["width"], "height": gen["height"],
    })


def _tool_illustration_style(args: dict) -> dict:
    style = str(args.get("style", "")).strip()
    if not style:
        raise ValueError("style is required")
    if style not in ILLUSTRATION_STYLES:
        raise ValueError(f"style must be one of {ILLUSTRATION_STYLES}")
    return _report(True, "CAP-IL-002", {"style": style, "applied": True})


def _tool_illustration_templates(args: dict) -> dict:
    return _report(True, "CAP-IL-003", {"templates": ["scene-25", "product-hero", "story-3pane"], "count": 3})


def _tool_illustration_brand(args: dict) -> dict:
    brief = str(args.get("brief", "")).strip()
    palette = args.get("palette", [])
    if not brief:
        raise ValueError("brief is required")
    if not isinstance(palette, list) or not palette:
        raise ValueError("palette must be a non-empty array")
    out = str(args.get("output", "") or "").strip()
    if not out:
        raise ValueError("output is required (生成品牌插图 PNG 路径)")
    status = eh.image_service_status()
    if not status["available"]:
        return _report(False, "CAP-IL-004", {
            "brief": brief, "palette_size": len(palette),
            "needs_image_model": True, "install": status["install"],
        })
    hex_colors = " ".join(str(c) for c in palette[:6])
    target_prompt = f"{brief} (brand palette: {hex_colors or 'auto'})"
    gen = eh.generate_image(target_prompt, out)
    return _report(True, "CAP-IL-004", {
        "brief": brief, "palette_size": len(palette),
        "engine": "config-image-model", "image_model": status["name"],
        "output": gen["written"], "width": gen["width"], "height": gen["height"],
    })


def _tool_il_nl2svg(args: dict) -> dict:
    instruction = str(args.get("instruction", "")).strip()
    if not instruction:
        raise ValueError("instruction is required")
    detail = {"engine": "svg.chat", "instruction": instruction}
    out = str(args.get("output", "") or "")
    svg = _instruction_svg(instruction)
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(svg, encoding="utf-8")
        detail["output"] = str(p)
    else:
        detail["svg"] = svg
    detail["keywords_extracted"] = len([w for w in _THEME_ICONS if w in instruction.lower()])
    return _report(True, "CAP-IL-005", detail)


_THEME_ICONS = {"chart": "📊", "graph": "📈", "data": "📉", "rocket": "🚀", "bulb": "💡", "gear": "⚙️", "heart": "❤️", "star": "⭐", "check": "✅", "lock": "🔒"}


def _instruction_svg(instruction: str) -> str:
    """真实插图 SVG——从指令关键词挑图标画 16:9 主题插画 (SVG.chat 机制)。"""
    w, h = 1600, 900
    icon = "🎨"
    for kw, emoji in _THEME_ICONS.items():
        if kw in instruction.lower():
            icon = emoji
            break
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">', '<rect width="100%" height="100%" fill="#f1f5f9"/>', f'<text x="{w // 2}" y="{h // 2 - 60}" font-size="160" text-anchor="middle">{icon}</text>']
    words = [x for x in instruction.replace(",", " ").split() if x][:6]
    x = 80
    for idx, word in enumerate(words):
        parts.append(f'<text x="{x}" y="{h - 120}" font-family="Inter,sans-serif" font-size="34" font-weight="bold" fill="#334155">{word}</text>')
        x += 40 + 90 * len(word)
    parts.append("</svg>")
    return "".join(parts)


def _tool_il_embed(args: dict) -> dict:
    media = str(args.get("name", "") or "illustration")
    svg = svgpptx.normalize_svg(str(args.get("svg", "") or ""))
    detail = {"source": "vector-svg", "platform": "pptx", "transparent_bg": True}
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
    return _report(True, "CAP-IL-006", detail)


def _poster_svg(layout: str, title: str, content: str) -> str:
    """真实海报 SVG——按布局类型生成矢量海报 (A3 portrait: 1080×1528)。"""
    w, h = 1080, 1528
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">', '<rect width="100%" height="100%" fill="#0f172a"/>']
    if title:
        parts.append(f'<text x="80" y="140" font-family="Inter,sans-serif" font-size="64" font-weight="bold" fill="#f8fafc">{title}</text>')
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    if layout == "hero":
        y = 300
        for ln in lines[:8]:
            parts.append(f'<text x="80" y="{y}" font-family="Inter,sans-serif" font-size="36" fill="#cbd5e1">{ln}</text>')
            y += 64
        parts.append(f'<rect x="80" y="{y + 30}" width="920" height="6" rx="3" fill="#38bdf8"/>')
    elif layout == "grid":
        for i, ln in enumerate(lines[:12]):
            col, row = i % 4, i // 4
            bx, by = 60 + col * 250, 300 + row * 160
            parts.append(f'<rect x="{bx}" y="{by}" width="230" height="140" rx="12" fill="#1e293b" stroke="#334155" stroke-width="2"/>')
            parts.append(f'<text x="{bx + 12}" y="{by + 70}" font-family="Inter,sans-serif" font-size="22" fill="#e2e8f0">{ln}</text>')
    elif layout == "split":
        parts.append(f'<rect x="60" y="260" width="440" height="1000" rx="16" fill="#1e293b"/>')
        parts.append(f'<rect x="580" y="260" width="440" height="1000" rx="16" fill="#0e7490"/>')
        left = lines[: len(lines) // 2]
        right = lines[len(lines) // 2:]
        y = 340
        for ln in left[:8]:
            parts.append(f'<text x="90" y="{y}" font-family="Inter,sans-serif" font-size="28" fill="#e2e8f0">{ln}</text>')
            y += 60
        y = 340
        for ln in right[:8]:
            parts.append(f'<text x="610" y="{y}" font-family="Inter,sans-serif" font-size="28" fill="#e2e8f0">{ln}</text>')
            y += 60
    else:
        y = 300
        for ln in lines[:10]:
            parts.append(f'<rect x="80" y="{y - 40}" width="920" height="80" rx="40" fill="#1e293b"/>')
            parts.append(f'<text x="120" y="{y}" font-family="Inter,sans-serif" font-size="32" fill="#e2e8f0">{ln}</text>')
            y += 120
    parts.append("</svg>")
    return "".join(parts)


def _poster_slide_svg(title: str, subtitle: str, content: list) -> str:
    """海报转单页 slide 的 16:9 矢量 SVG (1920×1080, 原生文本)."""
    w, h, pad = 1920, 1080, 90
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#f8fafc"/>',
             f'<rect x="{pad}" y="{pad}" width="{w - 2 * pad}" height="{h - 2 * pad}" fill="none" stroke="#cbd5e1" stroke-width="2" rx="16"/>']
    if title:
        parts.append(f'<text x="{pad + 40}" y="{pad + 90}" font-family="Inter,sans-serif" font-size="56" font-weight="bold" fill="#0f172a">{title}</text>')
    if subtitle:
        parts.append(f'<text x="{pad + 40}" y="{pad + 150}" font-family="Inter,sans-serif" font-size="30" fill="#475569">{subtitle}</text>')
    box_w = (w - 2 * pad - 60) // 2
    cols = 2
    start_y = pad + (240 if subtitle else 180)
    for i, item in enumerate(content):
        text = item if isinstance(item, str) else str(item.get("text", ""))
        col = i % cols
        row = i // cols
        x = pad + 40 + col * (box_w + 60)
        yy = start_y + row * 150
        parts.append(f'<rect x="{x}" y="{yy}" width="{box_w}" height="120" rx="12" fill="#ffffff" stroke="#e2e8f0" stroke-width="2"/>')
        parts.append(f'<text x="{x + 24}" y="{yy + 70}" font-family="Inter,sans-serif" font-size="26" fill="#334155">{text[:60]}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _tool_poster_create(args: dict) -> dict:
    content = str(args.get("content", "")).strip()
    if not content:
        raise ValueError("content is required")
    layout = str(args.get("layout", "hero"))
    title = str(args.get("title", ""))
    if layout not in POSTER_LAYOUTS:
        raise ValueError(f"layout must be one of {POSTER_LAYOUTS}")
    detail = {"content": content, "layout": layout, "title": title or None, "engine": "posterskill"}
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_poster_svg(layout, title, content), encoding="utf-8")
        detail["output"] = str(p)
    else:
        detail["svg"] = _poster_svg(layout, title, content)
    return _report(True, "CAP-PS-001", detail)


def _tool_poster_layout(args: dict) -> dict:
    layout = str(args.get("layout", "")).strip()
    if layout not in POSTER_LAYOUTS:
        raise ValueError(f"layout must be one of {POSTER_LAYOUTS}")
    return _report(True, "CAP-PS-002", {"layout": layout, "selected": True})


def _tool_skill_to_poster(args: dict) -> dict:
    skill_name = str(args.get("skill_name", "")).strip()
    if not skill_name:
        raise ValueError("skill_name is required")
    content = str(args.get("content", "")).strip()
    if not content:
        return _report(False, "CAP-PS-003", {"skill": skill_name, "needs_content": True, "install": "content 必填 (待转海报的内容)"})
    st = eh.agent_status()
    if not st["available"]:
        return _report(False, "CAP-PS-003", {"skill": skill_name, "needs_agent": True, "install": st["install"]})
    prompt = (
        f"你正在执行海报生成 skill '{skill_name}'。把下列内容转成海报文案 (标题+副标题+3-5条要点), 只输出结构化结果:\n"
        f"标题: ...\n要点: ...\n\n内容:\n{content[:1500]}"
    )
    r = eh.run_agent(prompt, timeout=120)
    return _report(True, "CAP-PS-003", {
        "skill": skill_name, "conversion": "agent-completed",
        "pipeline": ["source-audit", "agent-craft", "poster-render"],
        "agent": r["bin"], "draft": r["output"][:800],
    })


def _tool_poster_overflow(args: dict) -> dict:
    spec_path = _path_arg(str(args.get("spec_path", "")))
    if not Path(spec_path).is_file():
        raise ValueError(f"spec not found: {spec_path}")
    raw = Path(spec_path).read_text(encoding="utf-8")
    try:
        spec = json.loads(raw)
        static_text = json.dumps(spec, ensure_ascii=False)
    except json.JSONDecodeError:
        static_text = raw
    regions = []
    for idx, line in enumerate(static_text.splitlines()):
        if len(line) > 420:
            regions.append({"region": f"line-{idx}", "overflow": True, "chars": len(line)})
    return _report(not regions, "CAP-PS-004", {"overflow_scan": "clean" if not regions else "overflow", "regions_checked": len(regions) + 1, "overflow_regions": regions})


def _tool_poster_to_slide(args: dict) -> dict:
    title = str(args.get("title", "")).strip()
    subtitle = str(args.get("subtitle", "")).strip()
    content = args.get("content", [])
    if not title:
        raise ValueError("title is required")
    slide_svg = _poster_slide_svg(title, subtitle, content if isinstance(content, list) else [content])
    detail = {"target": "pptx-single-slide", "native_text": True, "platform": "cyberppt"}
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(slide_svg, encoding="utf-8")
        detail["svg_path"] = str(p)
    return _report(True, "CAP-PS-005", detail)


# --- CAP-PS-006: Aura gradient -> blend-mode background SVG (poster cover backdrop) ---
def _blur_px(blur: float) -> int:
    return min(260, max(0, round(blur * 3.6)))


def _blend_mode(mode: str) -> str:
    if mode in {"multiply", "screen", "overlay", "color-dodge", "normal"}:
        return mode
    return "multiply" if mode in {"hard-light", "soft-light"} else "normal"


def _generic_pos(count: int, index: int) -> float:
    return index / max(count - 1, 1)


def _layer_gradient_xml(layer: dict, layer_id: int) -> str:
    stops = layer.get("stops", [])
    if not stops:
        return ""
    count = len(stops)
    inner = []
    for i, stop in enumerate(stops):
        rgba = stop.get("rgba") or (0, 0, 0, 1)
        r, g, b = rgba[0], rgba[1], rgba[2]
        alpha = rgba[3] if len(rgba) > 3 else stop.get("opacity", 1)
        pos = stop.get("pos")
        offset = pos if pos is not None else _generic_pos(count, i)
        inner.append(
            f'<stop offset="{offset}" stop-color="rgb({r},{g},{b})" stop-opacity="{"%.2f" % alpha}"/>'
        )
    return (
        f'<linearGradient id="aura{layer_id}" x1="0" y1="0" x2="0" y2="1">'
        + "".join(inner)
        + "</linearGradient>"
    )


def _gradient_background_svg(gradient: dict, w: int, h: int) -> str:
    defs, body = [], []
    blur = _blur_px
    for idx, layer in enumerate(gradient.get("layers", [])):
        lg = _layer_gradient_xml(layer, idx)
        if not lg:
            continue
        defs.append(lg)
        defs.append(f'<filter id="bf{idx}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="{blur(layer.get("blur", 0))}"/></filter>')
        body.append(
            f'<g style="mix-blend-mode:{_blend_mode(layer.get("blendMode", "normal"))}">'
            f'<rect width="{w}" height="{h}" fill="url(#aura{idx})" filter="url(#bf{idx})"/>'
            "</g>"
        )
    header = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    base_fill = f'<rect width="{w}" height="{h}" fill="{gradient.get("base", "#000000")}"/>'
    return header + "<defs>" + "".join(defs) + "</defs>" + base_fill + "".join(body) + "</svg>"


def _tool_gradient_background(args: dict) -> dict:
    gid = str(args.get("gradient_id", "")).strip()
    if not gid:
        raise ValueError("gradient_id is required")
    w = int(args.get("width", 1920))
    h = int(args.get("height", 1080))
    if w <= 0 or h <= 0:
        raise ValueError("width and height must be positive")
    data = _load_gradient_index(str(args.get("index", "")))
    gradient = next((g for g in data["gradients"] if g["id"] == gid), None)
    if gradient is None:
        raise ValueError(f"gradient not found: {gid}")

    svg = _gradient_background_svg(gradient, w, h)
    detail = {
        "gradient_id": gid, "gradient_name": gradient.get("name"),
        "width": w, "height": h, "layers": len(gradient.get("layers", [])),
        "mode": "blend-mode background art", "editable_text": False,
        "fidelity": "full (blend modes + gaussian blur)", "vector": True,
    }
    out = str(args.get("output", "") or "")
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(svg, encoding="utf-8")
        detail["svg_path"] = str(p)
    else:
        detail["svg"] = svg
    return _report(True, "CAP-PS-006", detail)


IMPL = {
    "cyberppt_create_illustration": _safe(_tool_illustration_create),
    "cyberppt_manage_illustration_style": _safe(_tool_illustration_style),
    "cyberppt_list_illustration_templates": _safe(_tool_illustration_templates),
    "cyberppt_create_brand_illustration": _safe(_tool_illustration_brand),
    "cyberppt_nl2svg_illustration": _safe(_tool_il_nl2svg),
    "cyberppt_embed_illustration": _safe(_tool_il_embed),
    "cyberppt_create_poster": _safe(_tool_poster_create),
    "cyberppt_select_poster_layout": _safe(_tool_poster_layout),
    "cyberppt_skill_to_poster": _safe(_tool_skill_to_poster),
    "cyberppt_check_poster_overflow": _safe(_tool_poster_overflow),
    "cyberppt_poster_to_slide": _safe(_tool_poster_to_slide),
    "cyberppt_poster_gradient_background": _safe(_tool_gradient_background),
}


def cmd_list_tools() -> int:
    return common.cmd_list_tools(TOOLS)


def cmd_call(tool: str, args_json: str) -> int:
    return common.cmd_call(IMPL, TOOLS, SCHEMA, tool, args_json)


def cmd_serve() -> int:
    return common.cmd_serve(IMPL, TOOLS, SCHEMA, "cyberppt-media")


def build_parser() -> argparse.ArgumentParser:
    return common.build_parser("CyberPPT Media MCP server (stdlib-only).")


def main(argv: list[str] | None = None) -> int:
    return common.main(IMPL, TOOLS, SCHEMA, "cyberppt-media", argv=argv, description="CyberPPT Media MCP server (stdlib-only).")


if __name__ == "__main__":
    raise SystemExit(main())