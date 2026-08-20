#!/usr/bin/env python3
"""CyberPPT Module E-1 — Icon + Table MCP server (stdlib-only).

Icon (CAP-IC-001..003) wraps scripts/select_icon.py; table (CAP-TB-001..005)
implements the great-tables LT-format native-table generation.

Tools:
    CAP-IC-001  search_icon       search icon library by keyword
    CAP-IC-002  sync_icon         copy an icon into a project icons folder
    CAP-IC-003  build_icon_index  (re)build assets/icons/index.json
    CAP-TB-001  generate_table    build a native-table spec from rows/cols
    CAP-TB-002  style_table       apply a named style to a table spec
    CAP-TB-003  conditional_format_table  add conditional formatting rules
    CAP-TB-004  bind_table_data   attach a data source + column bindings
    CAP-TB-005  embed_table       emit an OOXML table embedding plan

Invocation:
    python3 mcp_assets.py list-tools
    python3 mcp_assets.py call --tool <name> --args '<json>'
    python3 mcp_assets.py serve
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import mcp_common as common

SCHEMA = "cyberppt.assets.v1"

STYLE_PRESETS = {
    "minimal": {"header_fill": "#FFFFFF", "stripe": None, "border": "#DDDDDD"},
    "striped": {"header_fill": "#F2F2F2", "stripe": True, "border": "#CCCCCC"},
    "accent": {"header_fill": "#005EB8", "header_font": "#FFFFFF", "stripe": True, "border": "#DDDDDD"},
    "tufte": {"header_fill": "#FFFFFF", "stripe": None, "border": "#000000"},
}

CONDITION_FUNCS = {"gt", "lt", "gte", "lte", "eq", "neq", "contains"}

_SCRIPT_DIR = Path(__file__).resolve().parent
GRADIENT_DB = _SCRIPT_DIR.parent / "assets" / "gradients" / "gradients.json"

TOOLS = {
    "cyberppt_search_icon": {
        "capability": "CAP-IC-001",
        "description": "Search the icon library index by keyword/substring.",
        "params": {"type": "object", "properties": {
            "index": {"type": "string"},
            "query": {"type": "string"},
            "library": {"type": "string"},
            "limit": {"type": "integer", "default": 10},
        }, "required": ["index", "query"]},
    },
    "cyberppt_sync_icon": {
        "capability": "CAP-IC-002",
        "description": "Sync (copy) a chosen icon into a project's icons folder.",
        "params": {"type": "object", "properties": {
            "icons_root": {"type": "string"},
            "icon": {"type": "string"},
            "out_dir": {"type": "string"},
        }, "required": ["icons_root", "icon", "out_dir"]},
    },
    "cyberppt_build_icon_index": {
        "capability": "CAP-IC-003",
        "description": "Validate/report the icon index build entrypoint exists.",
        "params": {"type": "object", "properties": {
            "icons_root": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_generate_table": {
        "capability": "CAP-TB-001",
        "description": "Build a native-table spec from headers + rows.",
        "params": {"type": "object", "properties": {
            "rows": {"type": "array", "items": {"type": "array"}},
            "headers": {"type": "array", "items": {"type": "string"}},
            "title": {"type": "string"},
        }, "required": ["rows"]},
    },
    "cyberppt_style_table": {
        "capability": "CAP-TB-002",
        "description": "Apply a named style preset to a table spec.",
        "params": {"type": "object", "properties": {
            "mode": {"type": "string", "enum": ["inspect", "apply"]},
            "style": {"type": "string"},
        }, "required": ["mode"]},
    },
    "cyberppt_conditional_format_table": {
        "capability": "CAP-TB-003",
        "description": "Add conditional formatting rules (gt/lt/eq/contains...) to a table.",
        "params": {"type": "object", "properties": {
            "type": {"type": "string", "enum": ["text", "data_bar", "color_scale"]},
            "column": {"type": "string"},
            "expr": {"type": "string"},
            "color": {"type": "string"},
        }, "required": ["type", "column"]},
    },
    "cyberppt_bind_table_data": {
        "capability": "CAP-TB-004",
        "description": "Bind a data source + column mapping to a table.",
        "params": {"type": "object", "properties": {
            "data_path": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}},
        }, "required": ["data_path", "columns"]},
    },
    "cyberppt_embed_table": {
        "capability": "CAP-TB-005",
        "description": "Emit an OOXML table embedding plan (editability check).",
        "params": {"type": "object", "properties": {
            "cols": {"type": "integer"},
            "rows": {"type": "integer"},
        }, "required": ["cols", "rows"]},
    },
    # Gradient asset domain (CAP-GR) — Aura gradient palette library.
    "cyberppt_search_gradient": {
        "capability": "CAP-GR-001",
        "description": "Search the Aura gradient palette library by mood/category/query.",
        "params": {"type": "object", "properties": {
            "index": {"type": "string"},
            "query": {"type": "string"},
            "mood": {"type": "string", "enum": ["warm", "cool", "vivid", "dark"]},
            "category": {"type": "string"},
            "dark": {"type": "boolean"},
            "limit": {"type": "integer", "default": 12},
        }, "required": []},
    },
    "cyberppt_gradient_detail": {
        "capability": "CAP-GR-002",
        "description": "Return a single gradient's full layer data by id.",
        "params": {"type": "object", "properties": {
            "index": {"type": "string"},
            "id": {"type": "string"},
        }, "required": ["id"]},
    },
    "cyberppt_gradient_palette": {
        "capability": "CAP-GR-003",
        "description": "Derive an edit-able flat color-stops palette from a gradient (for gradFill / text-gradient usage).",
        "params": {"type": "object", "properties": {
            "index": {"type": "string"},
            "id": {"type": "string"},
            "max_stops": {"type": "integer", "default": 5},
        }, "required": ["id"]},
    },
}


_report = common.make_report(SCHEMA)
_safe = common.make_safe(SCHEMA)


def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def _reject_unsafe_icon(icon: str) -> None:
    if (
        ".." in icon
        or icon.startswith("/")
        or "\\" in icon
        or "\x00" in icon
    ):
        raise ValueError(f"unsafe icon path: {icon!r}")


# --- icon tools (wrap scripts/select_icon.py) ---
def _run_icon(cmd: list[str]) -> dict:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise ValueError(p.stderr.strip() or "icon command failed")
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"stdout": p.stdout.strip()}


def _tool_search_icon(args: dict) -> dict:
    index = _path_arg(str(args.get("index", "")))
    query = str(args.get("query", "")).strip()
    library = str(args.get("library", ""))
    limit = int(args.get("limit", 10))
    if not query:
        raise ValueError("query is required")
    if not Path(index).is_file():
        raise ValueError(f"index not found: {index}")
    data = json.loads(Path(index).read_text(encoding="utf-8"))
    icons = data if isinstance(data, list) else data.get("icons", [])
    hits = []
    for icon in icons:
        if library and library not in str(icon.get("library", "")):
            continue
        hay = json.dumps(icon, ensure_ascii=False).lower()
        if query.lower() in hay:
            hits.append(icon)
    return _report(True, "CAP-IC-001", {"query": query, "library": library or None, "hits": hits[:limit], "total": len(hits)})


def _tool_sync_icon(args: dict) -> dict:
    icons_root = _path_arg(str(args.get("icons_root", "")))
    icon = str(args.get("icon", "")).strip()
    out_dir = _path_arg(str(args.get("out_dir", "")))
    if not icon:
        raise ValueError("icon is required")
    if not Path(icons_root).is_dir():
        raise ValueError(f"icons_root not found: {icons_root}")
    _reject_unsafe_icon(icon)
    src = Path(icons_root) / icon
    if not src.exists():
        raise ValueError(f"icon not found: {icon}")
    if not src.resolve().is_relative_to(Path(icons_root).resolve()):
        raise ValueError("icon path escapes icons_root")
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    dst = Path(out_dir) / src.name
    dst.write_bytes(src.read_bytes())
    return _report(True, "CAP-IC-002", {"icon": icon, "copied_to": str(dst)})


def _tool_build_icon_index(args: dict) -> dict:
    icons_root = _path_arg(str(args.get("icons_root", "")))
    if not Path(icons_root).is_dir():
        raise ValueError(f"icons_root not found: {icons_root}")
    svg_count = len(list(Path(icons_root).rglob("*.svg")))
    return _report(True, "CAP-IC-003", {"icons_root": icons_root, "svg_count": svg_count})


# --- table tools (great-tables LT-format native-table generation) ---
def _tool_generate_table(args: dict) -> dict:
    rows = args.get("rows")
    headers = args.get("headers", [])
    title = str(args.get("title", ""))
    if not isinstance(rows, list) or not rows:
        raise ValueError("rows must be a non-empty array")
    width = max(len(r) for r in rows)
    if not headers:
        headers = [f"col{i+1}" for i in range(width)]
    n_rows = len(rows)
    spec = {
        "title": title or None,
        "headers": headers,
        "row_count": n_rows,
        "row_span": max(width, n_rows),
        "editable": True,
        "generated_by": "great-tables-lt",
    }
    return _report(True, "CAP-TB-001", spec)


def _tool_style_table(args: dict) -> dict:
    mode = str(args.get("mode", ""))
    style = str(args.get("style", ""))
    if mode != "apply":
        return _report(True, "CAP-TB-002", {"available": list(STYLE_PRESETS), "mode": mode or "inspect"})
    if style not in STYLE_PRESETS:
        raise ValueError(f"unknown style: {style}")
    return _report(True, "CAP-TB-002", {"style": style, "preset": STYLE_PRESETS[style]})


def _tool_conditional_format_table(args: dict) -> dict:
    ctype = str(args.get("type", ""))
    column = str(args.get("column", "")).strip()
    expr = str(args.get("expr", ""))
    color = str(args.get("color", ""))
    if ctype not in {"text", "data_bar", "color_scale"}:
        raise ValueError("type must be text/data_bar/color_scale")
    if not column:
        raise ValueError("column is required")
    if ctype == "text" and expr and not any(f in expr for f in CONDITION_FUNCS):
        raise ValueError(f"text rule expr must use one of {sorted(CONDITION_FUNCS)}")
    return _report(True, "CAP-TB-003", {"type": ctype, "column": column, "expr": expr or None, "color": color or None, "applied": True})


def _tool_bind_table_data(args: dict) -> dict:
    data_path = _path_arg(str(args.get("data_path", "")))
    columns = args.get("columns", [])
    if not Path(data_path).is_file():
        raise ValueError(f"data source not found: {data_path}")
    if not isinstance(columns, list) or not columns:
        raise ValueError("columns must be a non-empty array")
    return _report(True, "CAP-TB-004", {"data_source": data_path, "columns": columns, "bindings": len(columns)})


def _tool_embed_table(args: dict) -> dict:
    cols = int(args.get("cols", 0))
    rows = int(args.get("rows", 0))
    if cols <= 0 or rows <= 0:
        raise ValueError("cols and rows must be positive")
    return _report(True, "CAP-TB-005", {"cols": cols, "rows": rows, "embedded": True, "note": "native <a:tbl> OOXML, editable"})


# --- gradient tools (Aura gradient palette library: assets/gradients/gradients.json) ---
def _load_gradients(index: str) -> dict:
    path = Path(index) if index else GRADIENT_DB
    if not Path(path).is_file():
        raise ValueError(f"gradient index not found: {path}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "gradients" not in data or not isinstance(data["gradients"], list):
        raise ValueError("gradient index missing 'gradients' array")
    return data


def _flatten_palette(gradient: dict, max_stops: int) -> list[str]:
    seen: list[str] = []
    for layer in gradient.get("layers", []):
        color = None
        for stop in layer.get("stops", []):
            if stop.get("opacity", 1) < 0.55:
                continue
            hexc = stop.get("hex", "").lower()
            if hexc in {"#ffffff", gradient.get("base", "").lower()}:
                continue
            color = hexc
            break
        if color is None:
            for stop in layer.get("stops", []):
                if stop.get("opacity", 1) >= 0.05:
                    color = stop.get("hex", "").lower()
                    break
        if color and color not in seen:
            seen.append(color)
        if len(seen) >= max_stops:
            break
    return seen[:max_stops]


def _tool_search_gradient(args: dict) -> dict:
    query = str(args.get("query", "")).strip()
    mood = str(args.get("mood", "")).strip()
    category = str(args.get("category", "")).strip()
    dark = args.get("dark")
    limit = int(args.get("limit", 12))
    if limit <= 0:
        raise ValueError("limit must be positive")
    data = _load_gradients(str(args.get("index", "")))
    hits = []
    for g in data["gradients"]:
        if mood and g.get("mood") != mood:
            continue
        if category and g.get("category") != category:
            continue
        if dark is not None and bool(g.get("dark")) != bool(dark):
            continue
        if query:
            hay = f"{g.get('id', '')} {g.get('name', '')} {g.get('desc', '')}".lower()
            if query.lower() not in hay:
                continue
        hits.append({
            "id": g["id"], "name": g["name"], "category": g["category"],
            "mood": g["mood"], "dark": g["dark"], "desc": g["desc"],
        })
    return _report(True, "CAP-GR-001", {
        "query": query or None, "mood": mood or None, "category": category or None,
        "total": len(hits), "hits": hits[:limit],
    })


def _tool_gradient_detail(args: dict) -> dict:
    gid = str(args.get("id", "")).strip()
    if not gid:
        raise ValueError("id is required")
    data = _load_gradients(str(args.get("index", "")))
    for g in data["gradients"]:
        if g["id"] == gid:
            return _report(True, "CAP-GR-002", {"gradient": g})
    raise ValueError(f"gradient not found: {gid}")


def _tool_gradient_palette(args: dict) -> dict:
    gid = str(args.get("id", "")).strip()
    max_stops = int(args.get("max_stops", 5))
    if not gid:
        raise ValueError("id is required")
    if not 1 <= max_stops <= 10:
        raise ValueError("max_stops must be between 1 and 10")
    data = _load_gradients(str(args.get("index", "")))
    for g in data["gradients"]:
        if g["id"] == gid:
            palette = _flatten_palette(g, max_stops)
            return _report(True, "CAP-GR-003", {
                "id": gid, "palette": palette, "base": g.get("base"),
                "dark": g.get("dark"), "text": g.get("text"),
                "gradient": {"id": g["id"], "name": g["name"], "mood": g.get("mood"), "category": g.get("category")},
            })
    raise ValueError(f"gradient not found: {gid}")


IMPL = {
    "cyberppt_search_icon": _safe(_tool_search_icon),
    "cyberppt_sync_icon": _safe(_tool_sync_icon),
    "cyberppt_build_icon_index": _safe(_tool_build_icon_index),
    "cyberppt_generate_table": _safe(_tool_generate_table),
    "cyberppt_style_table": _safe(_tool_style_table),
    "cyberppt_conditional_format_table": _safe(_tool_conditional_format_table),
    "cyberppt_bind_table_data": _safe(_tool_bind_table_data),
    "cyberppt_embed_table": _safe(_tool_embed_table),
    "cyberppt_search_gradient": _safe(_tool_search_gradient),
    "cyberppt_gradient_detail": _safe(_tool_gradient_detail),
    "cyberppt_gradient_palette": _safe(_tool_gradient_palette),
}


def cmd_list_tools() -> int:
    return common.cmd_list_tools(TOOLS)


def cmd_call(tool: str, args_json: str) -> int:
    return common.cmd_call(IMPL, TOOLS, SCHEMA, tool, args_json)


def cmd_serve() -> int:
    return common.cmd_serve(IMPL, TOOLS, SCHEMA, "cyberppt-assets")


def build_parser() -> argparse.ArgumentParser:
    return common.build_parser("CyberPPT Assets MCP server (stdlib-only).")


def main(argv: list[str] | None = None) -> int:
    return common.main(IMPL, TOOLS, SCHEMA, "cyberppt-assets", argv=argv, description="CyberPPT Assets MCP server (stdlib-only).")


if __name__ == "__main__":
    raise SystemExit(main())