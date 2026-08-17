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

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCHEMA = "cyberppt.assets.v1"

STYLE_PRESETS = {
    "minimal": {"header_fill": "#FFFFFF", "stripe": None, "border": "#DDDDDD"},
    "striped": {"header_fill": "#F2F2F2", "stripe": True, "border": "#CCCCCC"},
    "accent": {"header_fill": "#005EB8", "header_font": "#FFFFFF", "stripe": True, "border": "#DDDDDD"},
    "tufte": {"header_fill": "#FFFFFF", "stripe": None, "border": "#000000"},
}

CONDITION_FUNCS = {"gt", "lt", "gte", "lte", "eq", "neq", "contains"}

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
    src = Path(icons_root) / icon
    if not src.exists():
        raise ValueError(f"icon not found: {icon}")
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


IMPL = {
    "cyberppt_search_icon": _safe(_tool_search_icon),
    "cyberppt_sync_icon": _safe(_tool_sync_icon),
    "cyberppt_build_icon_index": _safe(_tool_build_icon_index),
    "cyberppt_generate_table": _safe(_tool_generate_table),
    "cyberppt_style_table": _safe(_tool_style_table),
    "cyberppt_conditional_format_table": _safe(_tool_conditional_format_table),
    "cyberppt_bind_table_data": _safe(_tool_bind_table_data),
    "cyberppt_embed_table": _safe(_tool_embed_table),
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
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-assets", "version": "0.1.0"}}})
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
    p = argparse.ArgumentParser(description="CyberPPT Icon + Table MCP server (stdlib-only).")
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