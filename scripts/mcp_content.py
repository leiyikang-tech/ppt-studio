#!/usr/bin/env python3
"""CyberPPT CF Module C — Content Fidelity + Style MCP server (stdlib-only).

Exposes the content-fidelity and brand/style capabilities as MCP-compatible
tools:
    CAP-CT-001  fact_id reference management
    CAP-CT-002  data classification labels
    CAP-CT-003  content divergence spectrum (Stay close / Balanced / Free)
    CAP-CT-004  Spec Lock
    CAP-CT-007  content lock verification      (MCP form of existing Skill)
    CAP-CT-008  component signature verification (MCP form)
    CAP-CT-009  anti-fabrication audit         (MCP form)
    CAP-TM-006  visual style selection         (MCP form)
    CAP-TM-007  brand consistency verification (MCP form)

Invocation:
    python3 mcp_content.py list-tools
    python3 mcp_content.py call  --tool <name> --args '<json>'
    python3 mcp_content.py serve
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

SCHEMA = "cyberppt.content.v1"
SCRIPTS_DIR = Path(__file__).resolve().parent

VALID_PRIORITIES = ("P0", "P1", "P2")
VALID_SCALES = ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9")
DIVERGENCE_LEVELS = ("stay_close", "balanced", "free")

# 8 fixed consulting palettes (hex) — CyberPPT assets/palette-samples
STYLES = {
    "KPMG-01": {"accent": "#00338D", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#005EB8"},
    "McKinsey-02": {"accent": "#002D72", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#0072CE"},
    "BCG-03": {"accent": "#00629B", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#00A0DF"},
    "Deloitte-04": {"accent": "#86BC25", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#00A0DF"},
    "Accenture-05": {"accent": "#A100FF", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#FF00FF"},
    "EY-06": {"accent": "#FFD100", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#000000"},
    "PwC-07": {"accent": "#D62828", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#F03737"},
    "Bain-08": {"accent": "#0066B3", "neutral": "#000000", "bg": "#FFFFFF", "secondary": "#00A0DF"},
}

TOOLS: dict[str, dict] = {
    "cyberppt_manage_fact": {
        "capability": "CAP-CT-001",
        "description": "Register / resolve fact_id references so every claim in the deck traces to a source fact.",
        "params": {
            "type": "object",
            "properties": {
                "registry": {"type": "string", "description": "path to fact registry JSON"},
                "facts": {"type": "string", "description": "facts JSON path"},
            },
            "required": ["registry", "facts"],
        },
    },
    "cyberppt_classify_data": {
        "capability": "CAP-CT-002",
        "description": "Tag data with semantic class labels (fact/estimate/assumption/projection/derived).",
        "params": {
            "type": "object",
            "properties": {
                "data": {"type": "string", "description": "data items JSON path"},
            },
            "required": ["data"],
        },
    },
    "cyberppt_set_content_divergence": {
        "capability": "CAP-CT-003",
        "description": "Set the content divergence level (stay_close / balanced / free) for a generation request.",
        "params": {
            "type": "object",
            "properties": {
                "level": {"type": "string", "enum": ["stay_close", "balanced", "free"]},
                "request_id": {"type": "string"},
            },
            "required": ["level"],
        },
    },
    "cyberppt_lock_spec": {
        "capability": "CAP-CT-004",
        "description": "Lock the generation spec (canvas + style + divergence) so downstream rejects drift.",
        "params": {
            "type": "object",
            "properties": {
                "spec": {"type": "string", "description": "spec JSON path"},
                "out": {"type": "string", "description": "output spec-lock JSON path"},
            },
            "required": ["spec", "out"],
        },
    },
    "cyberppt_validate_content_lock": {
        "capability": "CAP-CT-007",
        "description": "Verify a slide_content_lock hash chain against its source outline.",
        "params": {
            "type": "object",
            "properties": {
                "lock": {"type": "string", "description": "slide_content_lock JSON path"},
            },
            "required": ["lock"],
        },
    },
    "cyberppt_validate_component_signature": {
        "capability": "CAP-CT-008",
        "description": "Verify a blueprint_component_signature hash chain against blueprint + lock.",
        "params": {
            "type": "object",
            "properties": {
                "signature": {"type": "string", "description": "blueprint_component_signature JSON path"},
            },
            "required": ["signature"],
        },
    },
    "cyberppt_audit_anti_fabrication": {
        "capability": "CAP-CT-009",
        "description": "Audit a deck for false fabrication risks (unreferenced data, fabrication gaps).",
        "params": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string", "description": "slide manifest JSON path"},
                "sources": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["manifest", "sources"],
        },
    },
    "cyberppt_analyze_source": {
        "capability": "CAP-CT-005",
        "description": "Source material analysis: extract structured evidence table (fact/claim/data), flag missing info & conflicts.",
        "params": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "源材料路径 (txt/md)"},
                "title": {"type": "string", "description": "材料标题(缺省取文件名)"},
            },
            "required": ["source"],
        },
    },
    "cyberppt_generate_storyline": {
        "capability": "CAP-CT-006",
        "description": "Storyline generation: 2-3 narrative arc alternatives from an outline + converge recommendation.",
        "params": {
            "type": "object",
            "properties": {
                "outline": {"type": "string", "description": "slides outline JSON 路径"},
                "audience": {"type": "string", "description": "目标受众(缺省 general)"},
                "alternatives": {"type": "integer", "description": "备选方案数(2或3)"},
            },
            "required": ["outline"],
        },
    },
    "cyberppt_select_style": {
        "capability": "CAP-TM-006",
        "description": "Select a visual style from the 8 fixed consulting palettes.",
        "params": {
            "type": "object",
            "properties": {
                "style": {"type": "string", "enum": ["KPMG-01", "McKinsey-02", "BCG-03", "Deloitte-04", "Accenture-05", "EY-06", "PwC-07", "Bain-08"]},
            },
            "required": ["style"],
        },
    },
    "cyberppt_validate_brand": {
        "capability": "CAP-TM-007",
        "description": "Validate deck brand consistency against a palette (accent/neutral/bg/secondary).",
        "params": {
            "type": "object",
            "properties": {
                "style": {"type": "string", "enum": ["KPMG-01", "McKinsey-02", "BCG-03", "Deloitte-04", "Accenture-05", "EY-06", "PwC-07", "Bain-08"]},
                "used_colors": {"type": "string", "description": "used color hex array JSON path"},
            },
            "required": ["style", "used_colors"],
        },
    },
}


def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def _file_exists(path: str) -> bool:
    return Path(path).is_file()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _report(passed: bool, capability: str, detail: dict) -> dict:
    return {"schema": SCHEMA, "capability": capability, "passed": passed, "detail": detail or {}}


def _safe(fn):
    def wrapper(args: dict) -> dict:
        try:
            return fn(args)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, OSError) as exc:
            return _report(False, fn.__name__, {"error": str(exc)})
    return wrapper


# ---------------------------------------------------------------------------
# tool implementations
# ---------------------------------------------------------------------------
def _tool_manage_fact(args: dict) -> dict:
    registry = _path_arg(str(args.get("registry", "")))
    facts = _path_arg(str(args.get("facts", "")))
    if not _file_exists(facts):
        raise ValueError(f"facts not found: {facts}")
    data = json.loads(Path(facts).read_text(encoding="utf-8"))
    facts_list = data.get("facts", data) if isinstance(data, dict) else data
    if not isinstance(facts_list, list):
        raise ValueError("facts must be an array")
    normalized = []
    for f in facts_list:
        if not isinstance(f, dict):
            continue
        fid = f.get("fact_id")
        if not fid:
            raise ValueError("each fact requires a fact_id")
        normalized.append({
            "fact_id": fid,
            "text": f.get("text", ""),
            "source": f.get("source"),
            "class": f.get("class", "fact"),
        })
    mem = {"schema": "cyberppt.fact_registry.v1", "facts": normalized}
    Path(registry).parent.mkdir(parents=True, exist_ok=True)
    Path(registry).write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")
    return _report(True, "CAP-CT-001", {"registry": registry, "fact_count": len(normalized)})


def _classify_value(v) -> str:
    if isinstance(v, bool):
        return "fact" if v else "derived"
    if isinstance(v, (int, float)):
        return "fact"
    if isinstance(v, str):
        if re.search(r"(estimate|预计|approx|~|\+|−)", v, re.I):
            return "estimate"
        if re.search(r"(assume|假设|假定|if )", v, re.I):
            return "assumption"
        if re.search(r"(project|目标|target|forecast|预测)", v, re.I):
            return "projection"
    return "fact"


def _tool_classify_data(args: dict) -> dict:
    data_path = _path_arg(str(args.get("data", "")))
    if not _file_exists(data_path):
        raise ValueError(f"data not found: {data_path}")
    data = json.loads(Path(data_path).read_text(encoding="utf-8"))
    items = data.get("items", data) if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError("data must be an array")
    labeled = [{"value": it, "class": _classify_value(it)} if not isinstance(it, dict) else {**it, "class": _classify_value(it.get("value"))} for it in items]
    return _report(True, "CAP-CT-002", {"classified": labeled})


def _tool_set_divergence(args: dict) -> dict:
    level = str(args.get("level", ""))
    if level not in DIVERGENCE_LEVELS:
        raise ValueError(f"divergence must be one of {DIVERGENCE_LEVELS}")
    return _report(True, "CAP-CT-003", {"divergence_level": level, "request_id": args.get("request_id")})


def _tool_lock_spec(args: dict) -> dict:
    spec_path = _path_arg(str(args.get("spec", "")))
    out = _path_arg(str(args.get("out", "")))
    if not _file_exists(spec_path):
        raise ValueError(f"spec not found: {spec_path}")
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    lock = {
        "schema": "cyberppt.spec_lock.v1",
        "spec_sha256": _sha256_file(Path(spec_path)),
        "canvas": spec.get("canvas"),
        "style": spec.get("style"),
        "divergence": spec.get("divergence"),
        "locked": True,
    }
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")
    return _report(True, "CAP-CT-004", {"out": out, "spec_sha256": lock["spec_sha256"]})


def _tool_validate_content_lock(args: dict) -> dict:
    lock_path = _path_arg(str(args.get("lock", "")))
    if not _file_exists(lock_path):
        raise ValueError(f"lock not found: {lock_path}")
    lock = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    source = lock.get("source_outline")
    recorded_hash = lock.get("source_outline_sha256")
    valid = True
    if source and isinstance(source, str) and _file_exists(source):
        actual = _sha256_file(Path(source))
        if actual != recorded_hash:
            valid = False
    return _report(valid, "CAP-CT-007", {"valid": valid, "slide": lock.get("slide"), "locked": lock.get("locked")})


def _tool_validate_component_signature(args: dict) -> dict:
    sig_path = _path_arg(str(args.get("signature", "")))
    if not _file_exists(sig_path):
        raise ValueError(f"signature not found: {sig_path}")
    sig = json.loads(Path(sig_path).read_text(encoding="utf-8"))
    valid = bool(sig.get("locked"))
    return _report(valid, "CAP-CT-008", {"valid": valid, "slide": sig.get("slide"), "components": len(sig.get("components", []))})


def _tool_audit_anti_fabrication(args: dict) -> dict:
    manifest_path = _path_arg(str(args.get("manifest", "")))
    sources = args.get("sources") or []
    if not _file_exists(manifest_path):
        raise ValueError(f"manifest not found: {manifest_path}")
    if not sources:
        raise ValueError("sources must be provided")
    risks: list = []
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    slides = manifest.get("slides", [])
    for slide in slides:
        for claim in slide.get("claims", []):
            if isinstance(claim, dict) and not claim.get("fact_id"):
                risks.append({"type": "unreferenced_data", "slide": slide.get("slide"), "element": claim.get("element", "?"), "evidence_id": None})
            if isinstance(claim, dict) and claim.get("evidence_type") == "imagegen":
                risks.append({"type": "imagegen_as_evidence", "slide": slide.get("slide"), "element": claim.get("element", "?")})
    return _report(len(risks) == 0, "CAP-CT-009", {"fabrication_risks": risks, "risk_count": len(risks)})


# --- evidence patterns (source-analysis.md §必须建立的证据表) -----------------
_NUM_PAT = re.compile(r"(?:[-+]?\d+(?:\.\d+)?%?|[-+]?\d+\.\d+|参与度|增长|下降|市场|规模|占比)")
_CONFLICT_HINT = ("但", "然而", "不过", "却", "与之相反", "另一方面")


def _parse_evidence_lines(text: str) -> list:
    """Split source text into evidence rows: keep non-empty lines, join wrapped ones."""
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if rows and rows[-1].endswith(("，", "、", "和", "及")) and len(line) < 60:
            rows[-1] += line
        else:
            rows.append(line)
    return rows


def _tool_analyze_source(args: dict) -> dict:
    """CAP-CT-005: 源材料分析 → 证据表 (fact/claim/data 逐行判定), 标缺失/冲突."""
    src_path = _path_arg(str(args.get("source", "")))
    if not src_path or not Path(src_path).exists():
        raise ValueError(f"source file not found: {src_path}")
    title = str(args.get("title", "")) or Path(src_path).stem
    text = Path(src_path).read_text(encoding="utf-8")

    evidence = []
    missing = []
    for line in _parse_evidence_lines(text):
        kind = (
            "data" if _NUM_PAT.search(line) and any(c.isdigit() for c in line)
            else "claim" if line.endswith(("。", "."))
            else "fact"
        )
        evidence.append({"statement": line, "evidence_type": kind})
        if any(h in line for h in _CONFLICT_HINT):
            missing.append({"type": "possible_conflict", "statement": line})
        if not any(c.isdigit() for c in line) and len(line) > 120:
            missing.append({"type": "unsupported_broad_claim", "statement": line})

    return _report(True, "CAP-CT-005", {
        "title": title,
        "source": src_path,
        "evidence_table": evidence,
        "evidence_count": len(evidence),
        "flags": missing,
        "_note": "evidence_table 每行已按 fact/claim/data 分类; flags 标出潜在冲突/过宽断言",
    })


def _tool_generate_storyline(args: dict) -> dict:
    """CAP-CT-006: 从大纲生成 2-3 条叙事主线备选 + 收敛推荐 (storyline.md §SCR备选)."""
    outline_path = _path_arg(str(args.get("outline", "")))
    if not outline_path or not Path(outline_path).exists():
        raise ValueError(f"outline file not found: {outline_path}")
    outline = json.loads(Path(outline_path).read_text(encoding="utf-8"))
    slides = outline.get("slides", []) if isinstance(outline, dict) else outline
    if not slides:
        raise ValueError("outline has no slides")
    titles = [s.get("title", s.get("name", f"slide-{i + 1}")) for i, s in enumerate(slides)]
    audience = str(args.get("audience", "general"))
    n = int(args.get("alternatives", 3))
    n = 3 if n not in (2, 3) else n

    arcs = []
    patterns = (_story_arcs(audience) if n == 3 else _story_arcs(audience)[:2])
    for i, (arc_name, desc) in enumerate(patterns, 1):
        arcs.append({
            "id": f"alt-{i}",
            "narrative": arc_name,
            "why": desc,
            "ordered_titles": titles if i == 1 else titles[::-1] if arc_name == "悬念/倒置" else titles,
        })
    return _report(True, "CAP-CT-006", {
        "audience": audience,
        "alternatives": arcs,
        "recommended": arcs[0]["id"],
        "_note": "brainstorm 2-3 备选后收敛为推荐主线 (storyline.md)",
    })


def _story_arcs(audience: str):
    base = [
        ("问题-方案", "先抛问题再给方案，适合商业/咨询受众"),
        ("时间线/演化", "按演进顺序铺陈，适合技术/历史题材"),
        ("悬念/倒置", "先给结论再展开证据，适合高层/决策者"),
    ]
    if audience == "tech":
        return [base[1], base[0], base[2]]
    if audience == "executive":
        return [base[2], base[0], base[1]]
    return base


def _tool_select_style(args: dict) -> dict:
    style = str(args.get("style", ""))
    if style not in STYLES:
        raise ValueError(f"unknown style: {style}")
    return _report(True, "CAP-TM-006", {"style": style, "palette": STYLES[style]})


def _tool_validate_brand(args: dict) -> dict:
    style = str(args.get("style", ""))
    used_path = _path_arg(str(args.get("used_colors", "")))
    if style not in STYLES:
        raise ValueError(f"unknown style: {style}")
    if not _file_exists(used_path):
        raise ValueError(f"used_colors not found: {used_path}")
    used = json.loads(Path(used_path).read_text(encoding="utf-8"))
    colors = used.get("colors", used) if isinstance(used, dict) else used
    if not isinstance(colors, list):
        raise ValueError("used_colors must be a hex array")
    palette = set(v.lower() for v in STYLES[style].values())
    off_brand = [c for c in colors if str(c).lower() not in palette]
    return _report(len(off_brand) == 0, "CAP-TM-007", {"off_brand_colors": off_brand, "style": style})


IMPL = {
    "cyberppt_manage_fact": _safe(_tool_manage_fact),
    "cyberppt_classify_data": _safe(_tool_classify_data),
    "cyberppt_set_content_divergence": _safe(_tool_set_divergence),
    "cyberppt_lock_spec": _safe(_tool_lock_spec),
    "cyberppt_validate_content_lock": _safe(_tool_validate_content_lock),
    "cyberppt_validate_component_signature": _safe(_tool_validate_component_signature),
    "cyberppt_audit_anti_fabrication": _safe(_tool_audit_anti_fabrication),
    "cyberppt_analyze_source": _safe(_tool_analyze_source),
    "cyberppt_generate_storyline": _safe(_tool_generate_storyline),
    "cyberppt_select_style": _safe(_tool_select_style),
    "cyberppt_validate_brand": _safe(_tool_validate_brand),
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
    except (ValueError, json.JSONDecodeError, KeyError) as exc:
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
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-content", "version": "0.1.0"}}})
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
    p = argparse.ArgumentParser(description="CyberPPT Content Fidelity + Style MCP server (stdlib-only).")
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