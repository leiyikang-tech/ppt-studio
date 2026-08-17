#!/usr/bin/env python3
"""Shared MCP server infrastructure (stdlib-only).

Every mcp_*.py imports this module to avoid the ~270 lines of duplicated
CLI/JSON-RPC boilerplate and ~150 lines of duplicated _report/_safe/_path_arg
helpers that were copy-pasted across 11 servers with subtle signature drift.

Provides:
    make_report(schema)        → _report(passed, capability, detail) -> dict
    make_safe(schema, types)   → _safe(fn) decorator
    path_arg(value)            → str (validated)
    file_exists(path)          → bool
    cmd_list_tools(TOOLS)      → int
    cmd_call(IMPL, TOOLS, SCHEMA, tool, args_json) → int
    cmd_serve(IMPL, TOOLS, SCHEMA, server_name) → int
    build_parser(description, prog) → argparse.ArgumentParser
    main(IMPL, TOOLS, args, prog)   → int
    json_rpc_send(obj)         → None
    write_line(obj)            → None
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Exception types caught by _safe — expanded to include runtime errors
# that were previously escaping (TimeoutExpired, RuntimeError, IndexError, etc.)
# ---------------------------------------------------------------------------
DEFAULT_SAFE_CATCH = (
    ValueError,
    KeyError,
    TypeError,
    json.JSONDecodeError,
    OSError,
    subprocess.TimeoutExpired,
    RuntimeError,
    IndexError,
    AttributeError,
)


# ---------------------------------------------------------------------------
# Factory functions (each server binds its own SCHEMA)
# ---------------------------------------------------------------------------
def make_report(schema: str):
    """Return a _report function that stamps every result with the server schema."""

    def _report(passed: bool, capability: str, detail: dict) -> dict:
        return {
            "schema": schema,
            "capability": capability,
            "passed": passed,
            "detail": detail or {},
        }

    return _report


def make_safe(
    schema: str,
    catch_types: tuple[type[Exception], ...] | None = None,
):
    """Return a _safe decorator that catches exception types and reports failure.

    Default catch_types covers all expected runtime errors.  Narrower
    tuples can be passed for servers that need stricter boundary control,
    but the default is broad enough that no tool crash escapes the MCP
    dispatch layer.
    """
    if catch_types is None:
        catch_types = DEFAULT_SAFE_CATCH
    _report = make_report(schema)

    def _safe(fn):
        def wrapper(args: dict) -> dict:
            try:
                return fn(args)
            except catch_types as exc:
                return _report(False, fn.__name__, {"error": str(exc)})

        return wrapper

    return _safe


# ---------------------------------------------------------------------------
# Shared argument helpers
# ---------------------------------------------------------------------------
def path_arg(value: str) -> str:
    """Normalise and validate a path argument."""
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def file_exists(path: str) -> bool:
    """Check whether a path points to an existing file."""
    return Path(path).is_file()


def is_safe_path(base: str, target: str) -> bool:
    """Check that target resolves inside base (no ../ escape)."""
    try:
        base_r = Path(base).resolve()
        target_r = Path(target).resolve()
        return target_r.is_relative_to(base_r)
    except (OSError, ValueError):
        return False


# ---------------------------------------------------------------------------
# JSON-RPC helpers
# ---------------------------------------------------------------------------
def json_rpc_send(obj: dict) -> None:
    """Write a JSON-RPC message to stdout."""
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def write_line(obj: dict) -> None:
    """Write a JSON line to stdout (used by mapping/motion style servers)."""
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Standard MCP server commands (shared across all servers)
# ---------------------------------------------------------------------------
def cmd_list_tools(
    tools: dict,
    *,
    public: list[str] | None = None,
) -> int:
    """Print the tool list as JSON.

    If `public` is provided, only those tools are listed (for servers
    that have private/internal tools).  Otherwise all tools are listed.
    """
    if public is not None:
        names = public
    else:
        names = list(tools.keys())

    out = []
    for name in names:
        meta = tools[name]
        out.append(
            {
                "name": name,
                "capability": meta.get("capability", ""),
                "description": meta.get("description", ""),
                "inputSchema": meta.get("params", meta.get("inputSchema", {})),
            }
        )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_call(
    impl: dict,
    tools: dict,
    schema: str,
    tool: str,
    args_json: str,
    *,
    broad_catch: bool = True,
) -> int:
    """Invoke a tool by name with JSON args.

    If broad_catch=True any Exception is caught and converted to a
    _report(False, ...) — this is the safety net for the CLI path that
    previously only caught (ValueError, json.JSONDecodeError).
    """
    _report = make_report(schema)

    if tool not in impl:
        print(json.dumps({"schema": schema, "error": f"unknown tool: {tool}"}, ensure_ascii=False))
        return 2

    try:
        args = json.loads(args_json) if args_json else {}
        result = impl[tool](args)
    except Exception as exc:
        if broad_catch:
            result = _report(False, tool, {"error": str(exc)})
        else:
            raise
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_serve(
    impl: dict,
    tools: dict,
    schema: str,
    server_name: str,
    *,
    protocol_version: str = "2024-11-05",
    public: list[str] | None = None,
) -> int:
    """Run the JSON-RPC stdio serve loop.

    Public tools: if `public` is given, /tools/list returns only those;
    otherwise all TOOLS keys are public.
    """
    _report = make_report(schema)

    if public is not None:
        tool_names = public
    else:
        tool_names = list(tools.keys())

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            json_rpc_send(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "parse error"},
                }
            )
            continue

        rid = req.get("id")
        method = req.get("method", "")

        if method == "initialize":
            json_rpc_send(
                {
                    "jsonrpc": "2.0",
                    "id": rid,
                    "result": {
                        "protocolVersion": protocol_version,
                        "capabilities": {"tools": {}},
                        "serverInfo": {
                            "name": server_name,
                            "version": "0.1.0",
                        },
                    },
                }
            )
        elif method == "tools/list":
            listed = []
            for name in tool_names:
                meta = tools[name]
                listed.append(
                    {
                        "name": name,
                        "description": meta.get("description", ""),
                        "inputSchema": meta.get("params", meta.get("inputSchema", {})),
                    }
                )
            json_rpc_send(
                {
                    "jsonrpc": "2.0",
                    "id": rid,
                    "result": {"tools": listed},
                }
            )
        elif method == "tools/call":
            params = req.get("params", {})
            name = params.get("name", "")
            arguments = params.get("arguments", {})
            try:
                result = impl[name](arguments)
            except Exception as exc:
                result = _report(False, name, {"error": str(exc)})
            json_rpc_send(
                {
                    "jsonrpc": "2.0",
                    "id": rid,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, ensure_ascii=False),
                            }
                        ],
                        "isError": not result.get("passed", True),
                    },
                }
            )
        elif method == "notifications/initialized":
            continue
        else:
            json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {}})

    return 0


def build_parser(description: str, *, prog: str | None = None) -> argparse.ArgumentParser:
    """Build a standard MCP server CLI parser."""
    p = argparse.ArgumentParser(description=description, prog=prog)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list-tools", help="print JSON list of tools")
    call = sub.add_parser("call", help="invoke one tool")
    call.add_argument("--tool", required=True)
    call.add_argument("--args", default="{}")
    sub.add_parser("serve", help="stdio MCP-shape server")
    return p


def main(
    impl: dict,
    tools: dict,
    schema: str,
    server_name: str,
    argv: list[str] | None = None,
    *,
    prog: str | None = None,
    description: str = "MCP server",
    public: list[str] | None = None,
) -> int:
    """Standard CLI entry point dispatching to list-tools / call / serve."""
    args = build_parser(description, prog=prog).parse_args(argv)

    if args.command == "list-tools":
        return cmd_list_tools(tools, public=public)
    if args.command == "call":
        return cmd_call(impl, tools, schema, args.tool, args.args)
    if args.command == "serve":
        return cmd_serve(impl, tools, schema, server_name, public=public)
    return 2