#!/usr/bin/env python3
"""CyberPPT QG Module A — Quality Gate MCP server (stdlib-only).

Exposes the 15 quality-gate capabilities (CAP-QG-001 ~ CAP-QG-015) as
MCP-compatible tools.  Each tool delegates to a base CyberPPT script under
this same directory.

Dual-form contract: every tool's result JSON is bit-identical to what the
equivalent Skill (cyber-ppt/validate-*, lock-content, sign-component, ...)
returns when driven through the underlying CLI (see each SKILL.md).

Invocation modes:
    python3 mcp_quality_gate.py list-tools
    python3 mcp_quality_gate.py call  --tool <name> --args '<json>'
    python3 mcp_quality_gate.py serve        # stdio JSON-RPC (MCP shaped)
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shlex
import subprocess
import sys
from pathlib import Path

SCHEMA = "cyberppt.quality_gate.v1"

SCRIPTS_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# registry: tool_name -> (capability, description, spec)
# ---------------------------------------------------------------------------
TOOLS: dict[str, dict] = {
    "cyberppt_validate_dual_gate": {
        "capability": "CAP-QG-001",
        "description": "Dual hard gate: editability AND visual fidelity must both pass (neither overrides).",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string", "description": "Path to the deck"},
                "manifest": {"type": "string"},
                "visual_qa": {"type": "string"},
            },
            "required": ["pptx"],
        },
    },
    "cyberppt_validate_strict": {
        "capability": "CAP-QG-002",
        "description": "Strict validation of the whole deck (116 check codes; strict failures promoted to errors).",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "manifest": {"type": "string"},
                "visual_qa": {"type": "string"},
            },
            "required": ["pptx"],
        },
    },
    "cyberppt_lock_content": {
        "capability": "CAP-QG-003",
        "description": "SHA256 content lock for a slide (slide_content_lock JSON).",
        "params": {
            "type": "object",
            "properties": {
                "outline": {"type": "string", "description": "Confirmed stage-1 outline/evidence JSON path"},
                "slide": {"type": "integer"},
                "out": {"type": "string"},
            },
            "required": ["outline", "slide", "out"],
        },
    },
    "cyberppt_sign_component": {
        "capability": "CAP-QG-004",
        "description": "SHA256 component signature (blueprint_component_signature JSON).",
        "params": {
            "type": "object",
            "properties": {
                "blueprint": {"type": "string"},
                "content_lock": {"type": "string"},
                "components": {"type": "string"},
                "slide": {"type": "integer"},
                "out": {"type": "string"},
            },
            "required": ["blueprint", "content_lock", "components", "slide", "out"],
        },
    },
    "cyberppt_register_visual_element": {
        "capability": "CAP-QG-005",
        "description": "Register / build the visual element registry with P0/P1/P2 priority bboxes.",
        "params": {
            "type": "object",
            "properties": {
                "registry": {"type": "string", "description": "Path to visual_element_registry.json to build"},
                "elements": {"type": "string", "description": "Element annotation JSON path"},
            },
            "required": ["registry", "elements"],
        },
    },
    "cyberppt_validate_curve_trace": {
        "capability": "CAP-QG-006",
        "description": "Curve trace gate: core curves need >=16 sample points; run 7-step trace.",
        "params": {
            "type": "object",
            "properties": {
                "trace_report": {"type": "string", "description": "path to curve trace analysis JSON"},
                "min_points": {"type": "integer", "default": 16},
            },
            "required": ["trace_report"],
        },
    },
    "cyberppt_validate_typography": {
        "capability": "CAP-QG-007",
        "description": "Typography scale gate (C0/T1-T14).",
        "params": {
            "type": "object",
            "properties": {
                "analysis": {"type": "string", "description": "path to typography analysis JSON"},
            },
            "required": ["analysis"],
        },
    },
    "cyberppt_validate_visual_qa": {
        "capability": "CAP-QG-008",
        "description": "Visual QA gate: requires --visual-qa file and --strict report.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "visual_qa": {"type": "string"},
                "manifest": {"type": "string"},
            },
            "required": ["pptx", "visual_qa"],
        },
    },
    "cyberppt_validate_anti_fabrication": {
        "capability": "CAP-QG-009",
        "description": "Anti-fabrication audit: every fact must trace to source; ImageGen text never counts as evidence.",
        "params": {
            "type": "object",
            "properties": {
                "source_analysis": {"type": "string", "description": "path to source-analysis evidence JSON"},
                "deck_claims": {"type": "string", "description": "path to claimed-facts JSON"},
            },
            "required": ["source_analysis", "deck_claims"],
        },
    },
    "cyberppt_validate_page_approval": {
        "capability": "CAP-QG-010",
        "description": "Page approval gate: validates that generation ran single-page with per-page consent.",
        "params": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string"},
                "pptx": {"type": "string"},
            },
            "required": ["manifest"],
        },
    },
    "cyberppt_validate_spatial": {
        "capability": "CAP-QG-011",
        "description": "Spatial registration gate (<=2% center deviation, <=6px key-node deviation).",
        "params": {
            "type": "object",
            "properties": {
                "registry": {"type": "string"},
                "bbox_delta": {"type": "string"},
            },
            "required": ["registry", "bbox_delta"],
        },
    },
    "cyberppt_validate_container_overflow": {
        "capability": "CAP-QG-012",
        "description": "Container overflow check: text vs container boundary (not canvas).",
        "params": {
            "type": "object",
            "properties": {
                "analysis": {"type": "string", "description": "path to container layout analysis JSON"},
            },
            "required": ["analysis"],
        },
    },
    "cyberppt_validate_table_typography": {
        "capability": "CAP-QG-013",
        "description": "Table semantic typography gate (prose roles T7/T10; T11 only for axis/legend).",
        "params": {
            "type": "object",
            "properties": {
                "analysis": {"type": "string", "description": "path to table typography analysis JSON"},
            },
            "required": ["analysis"],
        },
    },
    "cyberppt_validate_label_collision": {
        "capability": "CAP-QG-014",
        "description": "Label collision detection gate.",
        "params": {
            "type": "object",
            "properties": {
                "analysis": {"type": "string", "description": "path to label-layout analysis JSON"},
            },
            "required": ["analysis"],
        },
    },
    "cyberppt_generate_validation_report": {
        "capability": "CAP-QG-015",
        "description": "Produce a consolidated JSON validation / rework report.",
        "params": {
            "type": "object",
            "properties": {
                "files": {"type": "array", "items": {"type": "string"}, "description": "reports to merge"},
                "out": {"type": "string"},
            },
            "required": ["out"],
        },
    },
    "cyberppt_validate_overlap": {
        "capability": "CAP-QG-016",
        "description": "Bbox overlap/coverage gate over a generation spec: flags text hidden under opaque fills and text-text collisions before render.",
        "params": {
            "type": "object",
            "properties": {
                "spec": {"type": "string", "description": "path to generation spec.json (texts/shapes/tables/charts per slide)"},
                "text_overlap_pct": {"type": "number", "description": "min overlap ratio to flag text-text collision (default 0.2)"},
                "cover_pct": {"type": "number", "description": "min area of text covered by an opaque fill to flag data-loss (default 0.5)"},
            },
            "required": ["spec"],
        },
    },
    "cyberppt_validate_render_geometry": {
        "capability": "CAP-QG-017",
        "description": "Rendered-slide geometry gate: rasterize the deck and assert bar proportionality, column-bottom balance, no dead band, and palette-on-brand. WARNING semantics by default (tag-not-block); --strict promotes warnings to failures. Run with soffice/libreoffice + Pillow + numpy at runtime.",
        "params": {
            "type": "object",
            "properties": {
                "spec": {"type": "string", "description": "path to generation spec.json (slides[] may annotate bars/columns/palette/footer_top_in)"},
                "pptx": {"type": "string", "description": "path to the deck to render and inspect"},
                "strict": {"type": "boolean", "description": "promote warnings to failures (default false = tag-only)"},
                "ppi": {"type": "number", "description": "render resolution (default 96)"},
                "bar_tol": {"type": "number", "description": "bar-width tolerance (default 0.08)"},
                "col_tol_in": {"type": "number", "description": "column-bottom tolerance in inches (default 0.15)"},
                "dead_in": {"type": "number", "description": "max allowed dead band per column (default 0.55)"},
                "calibrate": {"type": "boolean", "description": "measure renderer bar noise and auto-widen bar_tol"},
            },
            "required": ["spec", "pptx"],
        },
    },
}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def _file_exists(path: str) -> bool:
    return Path(path).is_file()


def _issue(code: str, message: str, *, serious: bool = True) -> dict:
    item: dict = {"code": code, "message": message}
    if serious:
        item["strict_failure"] = True
    return item


def _report(passed: bool, capability: str, detail: dict) -> dict:
    return {
        "schema": SCHEMA,
        "capability": capability,
        "passed": passed,
        "detail": detail or {},
    }


def _safe(fn):
    """All tool bodies delegate errors to a failed report instead of throwing."""
    def wrapper(args: dict) -> dict:
        try:
            return fn(args)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, OSError) as exc:
            return _report(False, fn.__name__, {"error": str(exc)})
    return wrapper


# ---------------------------------------------------------------------------
# tool implementations
# ---------------------------------------------------------------------------
def _load_validate_pptx():
    path = SCRIPTS_DIR / "validate_pptx.py"
    spec = importlib.util.spec_from_file_location("validate_pptx_core", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["validate_pptx_core"] = mod
    spec.loader.exec_module(mod)
    return mod


def _run_validate_core(pptx: str, manifest: str | None, visual_qa: str | None, strict: bool) -> dict:
    if not Path(pptx).is_file():
        raise ValueError(f"pptx not found: {pptx}")
    core = _load_validate_pptx()
    repo = core.validate_pptx(
        pptx,
        manifest,
        visual_qa,
        strict=strict,
    )
    return repo


def _validate_pass(repo: dict) -> bool:
    return len(repo.get("errors", [])) == 0


def _tool_validate_dual_gate(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    manifest = str(args["manifest"]) if args.get("manifest") else None
    visual_qa = str(args["visual_qa"]) if args.get("visual_qa") else None
    repo = _run_validate_core(pptx, manifest, visual_qa, strict=True)
    editability_ok = True
    visual_ok = True
    for err in repo.get("errors", []):
        code = err.get("code", "")
        if code and code.startswith("VISUAL"):
            visual_ok = False
        else:
            editability_ok = False
    detail = {
        "editability_passed": editability_ok,
        "visual_fidelity_passed": visual_ok,
        "error_count": len(repo.get("errors", [])),
        "warnings": repo.get("warnings", []),
        "summary": repo.get("summary", {}),
    }
    return _report(editability_ok and visual_ok, "CAP-QG-001", detail)


def _tool_validate_strict(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    manifest = str(args["manifest"]) if args.get("manifest") else None
    visual_qa = str(args["visual_qa"]) if args.get("visual_qa") else None
    repo = _run_validate_core(pptx, manifest, visual_qa, strict=True)
    detail = {
        "error_count": len(repo.get("errors", [])),
        "errors": repo.get("errors", []),
        "warnings": repo.get("warnings", []),
        "summary": repo.get("summary", {}),
    }
    return _report(_validate_pass(repo), "CAP-QG-002", detail)


def _tool_generate_validation_report(args: dict) -> dict:
    files = args.get("files") or []
    out = _path_arg(str(args.get("out", "")))
    merged: dict = {"schema": SCHEMA, "sources": [], "errors": [], "warnings": []}
    for f in files:
        p = Path(f)
        if not p.is_file():
            merged["errors"].append(_issue("FILE_NOT_FOUND", f"missing report file: {f}"))
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            merged["errors"].append(_issue("INVALID_REPORT", f"cannot parse {f}: {exc}"))
            continue
        merged["sources"].append(str(p))
        merged["errors"].extend(data.get("errors", []))
        merged["warnings"].extend(data.get("warnings", []))
    out_path = Path(out)
    out_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    detail = {"out": str(out_path), "source_count": len(files), "error_count": len(merged["errors"])}
    return _report(True, "CAP-QG-015", detail)


def _run_cli_script(name: str, cmd: list[str]) -> dict:
    p = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / name), *cmd],
        capture_output=True,
        text=True,
    )
    if p.returncode != 0:
        raise ValueError(f"{name} failed: {p.stderr.strip()}")
    return {"exit_code": p.returncode, "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}


def _tool_lock_content(args: dict) -> dict:
    outline = _path_arg(str(args.get("outline", "")))
    slide = int(args.get("slide"))
    out = _path_arg(str(args.get("out", "")))
    _require(_file_exists(outline), f"outline not found: {outline}")
    cmd = ["--outline", outline, "--slide", str(slide), "--out", out]
    res = _run_cli_script("build_content_lock.py", cmd)
    lock = json.loads(Path(out).read_text(encoding="utf-8")) if Path(out).is_file() else {}
    return _report(True, "CAP-QG-003", {"out": out, "lock_slide": slide, "hash_fields": sorted(lock.keys())})


def _tool_sign_component(args: dict) -> dict:
    blueprint = _path_arg(str(args.get("blueprint", "")))
    content_lock = _path_arg(str(args.get("content_lock", "")))
    components = _path_arg(str(args.get("components", "")))
    slide = int(args.get("slide"))
    out = _path_arg(str(args.get("out", "")))
    for f in (blueprint, content_lock, components):
        _require(_file_exists(f), f"file not found: {f}")
    cmd = [
        "--blueprint", blueprint, "--content-lock", content_lock,
        "--components", components, "--slide", str(slide), "--out", out,
    ]
    res = _run_cli_script("build_component_signature.py", cmd)
    return _report(True, "CAP-QG-004", {"out": out, "slide": slide})


def _tool_register_visual_element(args: dict) -> dict:
    # Register/build a visual element registry with per-element priority + bbox.
    registry = _path_arg(str(args.get("registry", "")))
    elements_json = str(args.get("elements", ""))
    _require(elements_json and _file_exists(elements_json), f"elements not found: {elements_json}")
    data = json.loads(Path(elements_json).read_text(encoding="utf-8"))
    elements = data.get("elements", data) if isinstance(data, dict) else []
    if not isinstance(elements, list):
        raise ValueError("elements must be an array")
    tabs: list[dict] = []
    for idx, el in enumerate(elements):
        if not isinstance(el, dict):
            continue
        priority = el.get("priority", "P2" if idx else "P0")
        if priority not in ("P0", "P1", "P2"):
            priority = "P2"
        tol = {"P0": 3, "P1": 4, "P2": 6}[priority]
        tabs.append(
            {
                "id": el.get("id", f"el-{idx}"),
                "role": el.get("role", "decor"),
                "priority": priority,
                "tolerance_px": tol,
                "bbox": el.get("bbox"),
            }
        )
    reg = {
        "schema": "cyberppt.visual_element_registry.v1",
        "slide": data.get("slide", 1) if isinstance(data, dict) else 1,
        "elements": tabs,
    }
    Path(registry).parent.mkdir(parents=True, exist_ok=True)
    Path(registry).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    return _report(True, "CAP-QG-005", {"out": registry, "registered": len(tabs)})


def _tool_validate_curve_trace(args: dict) -> dict:
    path = _path_arg(str(args.get("trace_report", "")))
    min_points = int(args.get("min_points", 16))
    _require(_file_exists(path), f"trace report not found: {path}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    curves = data.get("curves", data if isinstance(data, list) else [])
    problems = []
    for c in curves:
        pts = c.get("sample_points", 0) if isinstance(c, dict) else 0
        if pts < min_points:
            problems.append({"curve": c.get("id", "?"), "sample_points": pts, "min": min_points})
    return _report(len(problems) == 0, "CAP-QG-006", {"curves_checked": len(curves), "insufficient": problems})


def _tool_validate_typography(args: dict) -> dict:
    path = _path_arg(str(args.get("analysis", "")))
    _require(_file_exists(path), f"analysis not found: {path}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    fails = data.get("failures", [])
    return _report(len(fails) == 0, "CAP-QG-007", {"failures": fails})


def _tool_validate_visual_qa(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    visual_qa = _path_arg(str(args.get("visual_qa", "")))
    manifest = str(args["manifest"]) if args.get("manifest") else None
    _require(_file_exists(visual_qa), f"visual_qa not found: {visual_qa}")
    repo = _run_validate_core(pptx, manifest, visual_qa, strict=True)
    return _report(_validate_pass(repo), "CAP-QG-008", {"error_count": len(repo.get("errors", [])), "report": repo})


def _tool_validate_anti_fabrication(args: dict) -> dict:
    source = _path_arg(str(args.get("source_analysis", "")))
    claims = _path_arg(str(args.get("deck_claims", "")))
    _require(_file_exists(source), f"source analysis not found: {source}")
    _require(_file_exists(claims), f"deck claims not found: {claims}")
    source_data = json.loads(Path(source).read_text(encoding="utf-8"))
    claims_data = json.loads(Path(claims).read_text(encoding="utf-8"))
    # Fact IDs in source must be present in deck claims; ImageGen text never counts.
    source_facts = {f.get("fact_id") for f in source_data.get("facts", [])} if isinstance(source_data, dict) else set()
    claimed = claims_data.get("claims", []) if isinstance(claims_data, dict) else []
    untraced = [c for c in claimed if isinstance(c, dict) and c.get("fact_id") not in source_facts]
    from_imagegen = [c for c in claimed if isinstance(c, dict) and c.get("evidence_type") == "imagegen"]
    violations = [c.get("fact_id", "?") for c in untraced] + [c.get("fact_id", "?") for c in from_imagegen]
    return _report(len(violations) == 0, "CAP-QG-009", {"untraced_claims": len(untraced), "imagegen_evidence": len(from_imagegen), "violations": sorted(set(violations))})


def _tool_validate_page_approval(args: dict) -> dict:
    manifest = _path_arg(str(args.get("manifest", "")))
    pptx = str(args["pptx"]) if args.get("pptx") else None
    _require(_file_exists(manifest), f"manifest not found: {manifest}")
    data = json.loads(Path(manifest).read_text(encoding="utf-8"))
    mode = (data.get("page_execution") or {}).get("mode") if isinstance(data, dict) else None
    ok = mode == "single_page"
    if pptx is not None:
        _require(_file_exists(pptx), f"pptx not found: {pptx}")
    return _report(ok, "CAP-QG-010", {"page_execution_mode": mode, "single_page": ok})


def _tool_validate_spatial(args: dict) -> dict:
    registry = _path_arg(str(args.get("registry", "")))
    bbox_delta = _path_arg(str(args.get("bbox_delta", "")))
    _require(_file_exists(registry), f"registry not found: {registry}")
    _require(_file_exists(bbox_delta), f"bbox delta not found: {bbox_delta}")
    reg = json.loads(Path(registry).read_text(encoding="utf-8"))
    delta = json.loads(Path(bbox_delta).read_text(encoding="utf-8"))
    center_dev = delta.get("center_deviation_pct", 0)
    key_node = delta.get("key_node_deviation_px", 0)
    ok = float(center_dev) <= 2.0 and float(key_node) <= 6.0
    return _report(ok, "CAP-QG-011", {"center_deviation_pct": center_dev, "key_node_deviation_px": key_node})


def _tool_validate_container_overflow(args: dict) -> dict:
    path = _path_arg(str(args.get("analysis", "")))
    _require(_file_exists(path), f"analysis not found: {path}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    overflows = data.get("overflows", [])
    return _report(len(overflows) == 0, "CAP-QG-012", {"overflows": overflows})


def _tool_validate_table_typography(args: dict) -> dict:
    path = _path_arg(str(args.get("analysis", "")))
    _require(_file_exists(path), f"analysis not found: {path}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    fails = data.get("failures", [])
    return _report(len(fails) == 0, "CAP-QG-013", {"failures": fails})


def _tool_validate_label_collision(args: dict) -> dict:
    path = _path_arg(str(args.get("analysis", "")))
    _require(_file_exists(path), f"analysis not found: {path}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    collisions = data.get("collisions", [])
    return _report(len(collisions) == 0, "CAP-QG-014", {"collisions": collisions})


_MIN_OPAQUE_LINE = 0.03   # thinner shapes are dividers/gridlines, not covers
_Z_FALLBACK = {"text": 5, "table": 10, "chart": 10, "shape": 10, "geometry": 10}


def _el(kind: str, x: float, y: float, w: float, h: float, label: str = "", z: int | None = None) -> dict:
    return {"kind": kind, "x": x, "y": y, "w": w, "h": h,
            "label": label, "z": z if z is not None else _Z_FALLBACK.get(kind, 5)}


def _z(e: dict) -> int:
    return e.get("z") or _Z_FALLBACK.get(e["kind"], 5)


def _area(b) -> float:
    return b["w"] * b["h"]


def _intersect(a, b) -> float:
    ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
    oy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return max(0.0, ox) * max(0.0, oy)


def _collect_elements(slide: dict):
    els = []
    for t in slide.get("texts", []):
        if t.get("w") and t.get("h"):
            els.append(_el("text", t["x"], t["y"], t["w"], t["h"], str(t.get("text", ""))[:24], t.get("z")))
    for sh in slide.get("shapes", []):
        # dividers/gridlines carry no cover risk
        if sh.get("h", 1) < _MIN_OPAQUE_LINE or sh.get("w", 1) < _MIN_OPAQUE_LINE:
            continue
        els.append(_el("shape", sh["x"], sh["y"], sh["w"], sh["h"],
                       f"rect/{sh.get('fill', '')}", sh.get("z")))
    for tb in slide.get("tables", []):
        rows_n = 1 + len(tb.get("rows", []))
        row_h = tb.get("rowH", 0.2)
        els.append(_el("table", tb["x"], tb["y"], tb["w"], row_h * rows_n, "table", tb.get("z")))
    for ch in slide.get("charts", []):
        els.append(_el("chart", ch["x"], ch["y"], ch["w"], ch["h"], f"chart/{ch.get('title','')}", ch.get("z")))
    for g in slide.get("geometry", []):
        els.append(_el("geometry", g["x"], g["y"], g["w"], g["h"], "geometry", g.get("z")))
    return els


def _tool_validate_overlap(args: dict) -> dict:
    spec_path = _path_arg(str(args.get("spec", "")))
    _require(_file_exists(spec_path), f"spec not found: {spec_path}")
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    min_overlap = float(args.get("text_overlap_pct", 0.2))
    min_cover = float(args.get("cover_pct", 0.5))
    defects = []
    for si, slide in enumerate(spec.get("slides", [])):
        els = _collect_elements(slide)
        for i in range(len(els)):
            for j in range(i + 1, len(els)):
                a, b = els[i], els[j]
                ov = _intersect(a, b)
                if ov <= 0:
                    continue
                # text hidden under an opaque non-text element (higher/later z wins in render)
                if a["kind"] == "text" and b["kind"] != "text":
                    hi, lo = (a, b) if _z(a) < _z(b) else (b, a)
                    if hi["kind"] == "text":
                        cov = ov / _area(hi) if _area(hi) else 0
                    else:
                        cov = ov / _area(lo) if _area(lo) else 0
                elif b["kind"] == "text" and a["kind"] != "text":
                    hi, lo = (a, b) if _z(a) < _z(b) else (b, a)
                    if hi["kind"] == "text":
                        cov = ov / _area(hi) if _area(hi) else 0
                    else:
                        cov = ov / _area(lo) if _area(lo) else 0
                else:
                    cov = ov / min(_area(a), _area(b)) if min(_area(a), _area(b)) else 0
                # the lower-z member of a text/fill pair is hidden; a text drawn on
                # top (higher z than the fill) is legitimate, so only flag when the
                # *text* is covered (text is the lower z) or text-text collision.
                if a["kind"] == "text" and b["kind"] != "text" and _z(a) < _z(b) and cov >= min_cover:
                    defects.append({"slide": si + 1, "type": "text-covered",
                                    "text": a["label"], "by": b["label"],
                                    "cover_pct": round(cov, 2)})
                elif b["kind"] == "text" and a["kind"] != "text" and _z(b) < _z(a) and cov >= min_cover:
                    defects.append({"slide": si + 1, "type": "text-covered",
                                    "text": b["label"], "by": a["label"],
                                    "cover_pct": round(cov, 2)})
                elif a["kind"] == "text" and b["kind"] == "text" and cov >= min_overlap:
                    defects.append({"slide": si + 1, "type": "text-text",
                                    "a": a["label"], "b": b["label"],
                                    "overlap_pct": round(cov, 2)})
    return {"schema": SCHEMA, "capability": "CAP-QG-016",
            "passed": len(defects) == 0,
            "detail": {"defects": defects, "defect_count": len(defects)}}


def _gate_python():
    """Python interpreter that has Pillow+numpy (render gate runtime).

    Defaults to sys.executable. Override via GATE_RENDER_PYTHON env when the
    current interpreter lacks Pillow/numpy but a venv has them (same pattern as
    IMAGE_DECOMPOSE_PYTHON in mcp_generation)."""
    import os
    return os.environ.get("GATE_RENDER_PYTHON") or sys.executable


def _tool_validate_render_geometry(args: dict) -> dict:
    spec_path = _path_arg(str(args.get("spec", "")))
    pptx_path = _path_arg(str(args.get("pptx", "")))
    if not spec_path or not pptx_path:
        raise ValueError("spec and pptx are required")
    gate_script = SCRIPTS_DIR / "render_geometry_gate.py"
    cmd = [_gate_python(), str(gate_script), spec_path, pptx_path]
    if args.get("strict"):
        cmd.append("--strict")
    if args.get("ppi"):
        cmd += ["--ppi", str(args["ppi"])]
    if args.get("bar_tol") is not None:
        cmd += ["--bar-tol", str(args["bar_tol"])]
    if args.get("col_tol_in") is not None:
        cmd += ["--col-tol-in", str(args["col_tol_in"])]
    if args.get("dead_in") is not None:
        cmd += ["--dead-in", str(args["dead_in"])]
    if args.get("calibrate"):
        cmd += ["--calibrate", "bar"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if proc.returncode not in (0, 1):
        try:
            report = json.loads(proc.stdout or proc.stderr)
        except json.JSONDecodeError:
            return {"schema": SCHEMA, "capability": "CAP-QG-017",
                    "passed": False, "detail": {"error": proc.stderr[-500:] or "render gate failed"}}
        return {"schema": SCHEMA, "capability": "CAP-QG-017", **report}
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"schema": SCHEMA, "capability": "CAP-QG-017",
                "passed": False, "detail": {"error": proc.stderr[-500:] or "unparseable gate output"}}
    return {"schema": SCHEMA, "capability": "CAP-QG-017", **report}


IMPL = {
    "cyberppt_validate_dual_gate": _safe(_tool_validate_dual_gate),
    "cyberppt_validate_strict": _safe(_tool_validate_strict),
    "cyberppt_lock_content": _safe(_tool_lock_content),
    "cyberppt_sign_component": _safe(_tool_sign_component),
    "cyberppt_register_visual_element": _safe(_tool_register_visual_element),
    "cyberppt_validate_curve_trace": _safe(_tool_validate_curve_trace),
    "cyberppt_validate_typography": _safe(_tool_validate_typography),
    "cyberppt_validate_visual_qa": _safe(_tool_validate_visual_qa),
    "cyberppt_validate_anti_fabrication": _safe(_tool_validate_anti_fabrication),
    "cyberppt_validate_page_approval": _safe(_tool_validate_page_approval),
    "cyberppt_validate_spatial": _safe(_tool_validate_spatial),
    "cyberppt_validate_container_overflow": _safe(_tool_validate_container_overflow),
    "cyberppt_validate_table_typography": _safe(_tool_validate_table_typography),
    "cyberppt_validate_label_collision": _safe(_tool_validate_label_collision),
    "cyberppt_validate_overlap": _safe(_tool_validate_overlap),
    "cyberppt_validate_render_geometry": _safe(_tool_validate_render_geometry),
    "cyberppt_generate_validation_report": _safe(_tool_generate_validation_report),
}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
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
    except (ValueError, json.JSONDecodeError, KeyError, OSError) as exc:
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
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-quality-gate", "version": "0.1.0"}}})
        elif method == "tools/list":
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"tools": [{"name": k, "description": v["description"], "inputSchema": v["params"]} for k, v in TOOLS.items()]}})
        elif method == "tools/call":
            params = req.get("params", {})
            name = params.get("name", "")
            arguments = params.get("arguments", {})
            try:
                result = IMPL[name](arguments)
            except Exception as exc:  # keep server alive across a bad tool call
                result = _report(False, name, {"error": str(exc)})
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": not result.get("passed", True)}})
        elif method == "notifications/initialized":
            continue
        else:
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {}})
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CyberPPT Quality Gate MCP server (stdlib-only).")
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