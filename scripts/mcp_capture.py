#!/usr/bin/env python3
"""CyberPPT CAP-VC — Web capture MCP server (stdlib-only).

Exposes iris (a Rust CLI/MCP "camera for coding agents" that drives a real
installed Chrome over CDP) as an MCP tool so the generation/QA pipeline can
capture a **live web page or element** to a trustworthy PNG/JPEG/WebP.

Placement in the pipeline (see AGENTS.md):

  * iris is NOT a slide emitter — it produces raster pixels. The project's
    hard contract is "0 raw raster pictures, editable native shapes only".
    So iris output feeds the existing consumers that are already
    format-agnostic:
      - image_decompose.decompose(png_path)   -> CAP-CG-012 editable deck
      - render_geometry_gate pixel assertions -> real-Chrome fidelity (replaces
        the LibreOffice-soffice +pdftoppm stage or runs beside it)
      - visual_qa preview for HTML-rendered slides (html_ppt_engine)

This is the ONLY currently-empty browser-capture slot in the repo: the closest
incumbent (third_party/html-ppt/scripts/render.sh) uses fragile Chrome CLI
--screenshot and lives outside the Python generation path.

Invocation modes (identical to every sibling mcp_*.py):
    python3 mcp_capture.py list-tools
    python3 mcp_capture.py call  --tool cyberppt_capture_page --args '<json>'
    python3 mcp_capture.py serve        # stdio JSON-RPC (MCP shaped)

Stdlib-only at module top level. Downloads none, imports Pillow none.
"""

from __future__ import annotations

import argparse
import json
import mcp_common as common
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCHEMA = "cyberppt.capture.v1"

# Capability gap iris fills. CAP-VC = visual capture.
CAP_CAPTURE_PAGE = "CAP-VC-001"

# ---------------------------------------------------------------------------
# iris binary resolution
# ---------------------------------------------------------------------------
def _iris_bin() -> str | None:
    """Resolve the iris binary.

    Priority:
      1. IRIS_BIN env override (parallel to GATE_RENDER_PYTHON /
         IMAGE_DECOMPOSE_PYTHON — lets the caller pin a specific install or a
         different interpreter/venv that owns chrome).
      2. `iris` on $PATH (via shutil.which).

    Returns the resolved path, or None if iris is not installed. This keeps
    `list-tools` working on machines without iris while `call` degrades with a
    needs_engine hint (mirrors render_geometry_gate's `needs_engine` protocol).
    """
    env_bin = os.environ.get("IRIS_BIN", "").strip()
    if env_bin:
        return env_bin
    found = shutil.which("iris")
    return found


def _needs_iris_report(cap: str, detail: dict) -> dict:
    """Anti-pattern guard: never fake engine success — return passed=false +
    needs_engine + install hint (scripts/AGENTS.md #3)."""
    return {
        "schema": SCHEMA,
        "capability": cap,
        "passed": False,
        "detail": {
            **detail,
            "needs_engine": True,
            "install": "iris: a real Chrome-family browser on PATH plus the "
                        "`iris` binary (cargo install iris-screenshot or the "
                        "prebuilt tarball). Override path via IRIS_BIN env.",
        },
    }


# ---------------------------------------------------------------------------
# registry: tool_name -> (capability, description, spec)
# ---------------------------------------------------------------------------
TOOLS: dict[str, dict] = {
    "cyberppt_capture_page": {
        "capability": CAP_CAPTURE_PAGE,
        "description": (
            "Capture a live web page or element to a trustworthy PNG/JPEG/WebP "
            "using a real installed Chrome (via iris). Serves as the web-visual "
            "input for image_decompose (CAP-CG-012), real-Chrome render-geometry "
            "QA, and visual previews."
        ),
        "params": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Page URL or local file:// path to capture.",
                },
                "output": {
                    "type": "string",
                    "description": "Destination image path. Extension picks the "
                                    "format (png/jpg/jpeg/webp). Required.",
                },
                "chrome": {
                    "type": "string",
                    "description": "(optional) Chrome/Chromium binary or wrapper "
                                    "to launch, forwarded as iris --chrome. "
                                    "Defaults to IRIS_CHROME env, else iris "
                                    "auto-detects. Set to a --no-sandbox wrapper "
                                    "when running as root.",
                },
                "selector": {
                    "type": "string",
                    "description": "(optional) CSS selector — capture only the "
                                    "first matching element with optional padding. "
                                    "Conflicts with full page capture.",
                },
                "padding": {
                    "type": "integer",
                    "description": "(optional, requires selector) inset px around "
                                    "the captured element. Default 0.",
                },
                "full": {
                    "type": "boolean",
                    "description": "(optional) capture the full scrollable page "
                                    "height instead of the viewport.",
                },
                "size": {
                    "type": "string",
                    "description": "(optional) viewport WxH or a preset: "
                                    "desktop (1440x900@2x), iphone (390x844@3x), "
                                    "ipad (1024x1366@2x). Default desktop.",
                },
                "scale": {
                    "type": "number",
                    "description": "(optional) device-pixel-ratio scale, "
                                    "overrides the preset's. Default the preset's.",
                },
                "dark": {
                    "type": "boolean",
                    "description": "(optional) force prefers-color-scheme dark.",
                },
                "wait_for": {
                    "type": "string",
                    "description": "(optional) CSS selector to wait for before "
                                    "capturing (in addition to iris's built-in "
                                    "settle waits for fonts/images/animations).",
                },
                "wait_ms": {
                    "type": "integer",
                    "description": "(optional) extra static settle time ms after "
                                    "the automatic waits.",
                },
                "timeout": {
                    "type": "integer",
                    "description": "(optional) iris per-page timeout, in "
                                    "SECONDS (mirrors iris --timeout SECS). "
                                    "Default derived from iris itself (30s).",
                },
                "json_report": {
                    "type": "boolean",
                    "description": "(optional) also emit iris's machine-readable "
                                    "JSON report (geometry/size/scale) to <output>-report.json",
                },
            },
            "required": ["url", "output"],
        },
    },
}


def _tool_capture_page(args: dict) -> dict:
    url = str(args.get("url", "")).strip()
    output = str(args.get("output", "")).strip()
    if not url:
        raise ValueError("url is required")
    if not output:
        raise ValueError("output is required")

    iris = _iris_bin()
    if not iris:
        return _needs_iris_report(
            CAP_CAPTURE_PAGE,
            {"error": "iris binary not found on PATH (set IRIS_BIN to pin it)"},
        )

    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [iris, url, "--out", output]

    chrome = str(args.get("chrome", "") or "") or os.environ.get("IRIS_CHROME", "").strip()
    if chrome:
        cmd += ["--chrome", chrome]

    # Destructive/conflicting flag validation is deferred to iris itself, but we
    # forward the well-known flags through verbatim so the tool surface matches
    # the CLI exactly (project convention: CLI and MCP stay feature-identical).
    selector = str(args.get("selector", "") or "")
    full = bool(args.get("full", False))
    if selector:
        cmd += ["--selector", selector]
        pad = args.get("padding")
        if pad is not None:
            cmd += ["--padding", str(int(pad))]
    elif full:
        cmd += ["--full"]

    scale = args.get("scale")
    if scale is not None:
        cmd += ["--scale", str(scale)]
    size = str(args.get("size", "") or "")
    if size:
        cmd += ["--size", size]

    if args.get("dark"):
        cmd += ["--dark"]
    wait_for = str(args.get("wait_for", "") or "")
    if wait_for:
        cmd += ["--wait-for", wait_for]
    wait_ms = args.get("wait_ms")
    if wait_ms is not None:
        cmd += ["--wait", str(int(wait_ms))]

    # iris --timeout is in SECONDS (Duration::from_secs); reuse it as the
    # subprocess runaway guard too so both walls track the same budget.
    timeout_secs = int(args.get("timeout") or 30)
    timeout_secs = max(1, timeout_secs)
    cmd += ["--timeout", str(timeout_secs)]

    json_report = bool(args.get("json_report", False))
    if json_report:
        cmd += ["--json"]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_secs + 30)
    except subprocess.TimeoutExpired:
        return {
            "schema": SCHEMA,
            "capability": CAP_CAPTURE_PAGE,
            "passed": False,
            "detail": {"error": "iris capture timed out", "url": url},
        }

    if proc.returncode != 0:
        return {
            "schema": SCHEMA,
            "capability": CAP_CAPTURE_PAGE,
            "passed": False,
            "detail": {
                "error": (proc.stderr or proc.stdout)[-800:] or "iris capture failed",
                "url": url,
                "output": str(out),
            },
        }

    detail = {
        "url": url,
        "output": str(out),
        "format": out.suffix.lstrip(".").lower() or "png",
        "bytes": out.stat().st_size if out.exists() else None,
    }
    # iris --json emits one JSON report object per capture on stdout.
    if json_report and proc.stdout.strip():
        try:
            detail["report"] = json.loads(proc.stdout.splitlines()[0])
        except (json.JSONDecodeError, IndexError):
            pass

    return {"schema": SCHEMA, "capability": CAP_CAPTURE_PAGE, "passed": True, "detail": detail}


# ---------------------------------------------------------------------------
# IMPL (in-process handlers wrapped by make_safe)
# ---------------------------------------------------------------------------
_safe = common.make_safe(SCHEMA)

IMPL: dict[str, object] = {
    "cyberppt_capture_page": _safe(_tool_capture_page),
}


# ---------------------------------------------------------------------------
# CLI — identical skeleton to every sibling mcp_*.py
# ---------------------------------------------------------------------------
def cmd_list_tools() -> int:
    return common.cmd_list_tools(TOOLS)


def cmd_call(tool: str, args_json: str) -> int:
    return common.cmd_call(IMPL, TOOLS, SCHEMA, tool, args_json)


def cmd_serve() -> int:
    return common.cmd_serve(IMPL, TOOLS, SCHEMA, "cyberppt-capture")


def build_parser() -> argparse.ArgumentParser:
    return common.build_parser("CyberPPT Web Capture MCP server (stdlib-only; shells to iris).")


def main(argv: list[str] | None = None) -> int:
    return common.main(
        IMPL,
        TOOLS,
        SCHEMA,
        "cyberppt-capture",
        argv=argv,
        description="CyberPPT Web Capture MCP server (stdlib-only; shells to iris).",
    )


if __name__ == "__main__":
    raise SystemExit(main())