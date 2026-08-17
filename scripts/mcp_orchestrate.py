#!/usr/bin/env python3
"""CyberPPT OR Module 0 — Orchestration / Decision MCP server (stdlib-only).

Answer the routing question: given a requirement, WHICH skill, engine, template,
and constraint set apply? Traceable, testable, data-sourced from 能力全集.md.

Capabilities (CAP-OR-001..007):
    CAP-OR-001  select_skill      requirement -> skill (+ conflict resolution)
    CAP-OR-002  select_engine     asset_type -> engine (skill-level)
    CAP-OR-003  select_template   content/audience/brand -> template + style
    CAP-OR-004  resolve_conflict  multi-candidate overlap -> primary + rationale
    CAP-OR-005  apply_constraints anti-pattern gate enforcement
    CAP-OR-006  orchestrate_flow  3-phase flow plan (analysis->blueprint->rebuild)
    CAP-OR-007  record_decision   append a decision to the decision log

Invocation:
    python3 mcp_orchestrate.py list-tools
    python3 mcp_orchestrate.py call --tool <name> --args '<json>'
    python3 mcp_orchestrate.py serve
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA = "cyberppt.orchestration.v1"

LEVELS = {"L1": "core", "L2": "specialist", "L3": "enhanced"}

# Data-sourced from docs/能力全集.md (v1.1). id -> (skill, mcp, source, status).
# status: imp=implemented, dev=to-develop, gap=gap.
CAP_REGISTRY = {
    "CAP-CG-001": ("cyber-ppt/svg-to-pptx", "cyberppt_compile_svg_to_pptx", "PPTM", "dev"),
    "CAP-CG-002": ("cyber-ppt/generate", "cyberppt_generate_pptx", "PPTM", "dev"),
    "CAP-CG-003": ("cyber-ppt/generate-page", "cyberppt_generate_page", "CyberPPT", "imp"),
    "CAP-CG-004": ("cyber-ppt/generate-native", "cyberppt_generate_native", "CyberPPT", "imp"),
    "CAP-CG-005": ("cyber-ppt/formula-compile", "cyberppt_compile_formula", "PPTM", "dev"),
    "CAP-CG-006": ("cyber-ppt/chart-create", "cyberppt_create_chart", "PPTM", "dev"),
    "CAP-CG-007": ("cyber-ppt/table-create", "cyberppt_create_table", "PPTM", "dev"),
    "CAP-CG-008": ("cyber-ppt/fill-native", "cyberppt_fill_native_pptx", "PPTM", "dev"),
    "CAP-CG-009": ("cyber-ppt/enhance-native", "cyberppt_enhance_native_pptx", "PPTM", "dev"),
    "CAP-CG-010": ("cyber-ppt/route", "cyberppt_route_request", "PPTM", "dev"),
    "CAP-CG-011": ("cyber-ppt/quick-generate", "cyberppt_quick_generate", "PPTM", "dev"),
    "CAP-CG-012": ("cyber-ppt/image-to-pptx", "cyberppt_image_to_pptx", "PPTM", "dev"),
    "CAP-QG-001": ("cyber-ppt/validate-dual-gate", "cyberppt_validate_dual_gate", "CyberPPT", "imp"),
    "CAP-QG-002": ("cyber-ppt/validate-strict", "cyberppt_validate_strict", "CyberPPT", "imp"),
    "CAP-QG-003": ("cyber-ppt/lock-content", "cyberppt_lock_content", "CyberPPT", "imp"),
    "CAP-QG-004": ("cyber-ppt/sign-component", "cyberppt_sign_component", "CyberPPT", "imp"),
    "CAP-QG-005": ("cyber-ppt/register-visual-element", "cyberppt_register_visual_element", "CyberPPT", "imp"),
    "CAP-QG-006": ("cyber-ppt/validate-curve-trace", "cyberppt_validate_curve_trace", "CyberPPT", "imp"),
    "CAP-QG-007": ("cyber-ppt/validate-typography", "cyberppt_validate_typography", "CyberPPT", "imp"),
    "CAP-QG-008": ("cyber-ppt/validate-visual-qa", "cyberppt_validate_visual_qa", "CyberPPT", "imp"),
    "CAP-QG-009": ("cyber-ppt/validate-anti-fabrication", "cyberppt_validate_anti_fabrication", "CyberPPT", "imp"),
    "CAP-QG-010": ("cyber-ppt/validate-page-approval", "cyberppt_validate_page_approval", "CyberPPT", "imp"),
    "CAP-QG-011": ("cyber-ppt/validate-spatial", "cyberppt_validate_spatial", "CyberPPT", "imp"),
    "CAP-QG-012": ("cyber-ppt/validate-container-overflow", "cyberppt_validate_container_overflow", "CyberPPT", "imp"),
    "CAP-QG-013": ("cyber-ppt/validate-table-typography", "cyberppt_validate_table_typography", "CyberPPT", "imp"),
    "CAP-QG-014": ("cyber-ppt/validate-label-collision", "cyberppt_validate_label_collision", "CyberPPT", "imp"),
    "CAP-QG-015": ("cyber-ppt/validate-report", "cyberppt_generate_validation_report", "CyberPPT", "imp"),
    "CAP-IG-001": ("cyber-ppt/infographic-search", "cyberppt_search_infographic", "AntV", "dev"),
    "CAP-IG-002": ("cyber-ppt/infographic-parse", "cyberppt_parse_infographic_dsl", "AntV", "dev"),
    "CAP-IG-003": ("cyber-ppt/infographic-create", "cyberppt_create_infographic", "AntV", "dev"),
    "CAP-IG-009": ("cyber-ppt/infographic-embed", "cyberppt_embed_infographic", "CyberPPT", "dev"),
    "CAP-SC-001": ("cyber-ppt/science-figure-create", "cyberppt_create_science_figure", "Scipilot", "dev"),
    "CAP-SC-002": ("cyber-ppt/science-figure-validate", "cyberppt_validate_science_figure", "Scipilot", "dev"),
    "CAP-SC-003": ("cyber-ppt/bioicon-search", "cyberppt_search_bioicon", "Bioicons", "dev"),
    "CAP-IL-001": ("cyber-ppt/illustration-create", "cyberppt_create_illustration", "Banana", "dev"),
    "CAP-IL-005": ("cyber-ppt/illustration-nl2svg", "cyberppt_nl2svg_illustration", "SVG.chat", "dev"),
    "CAP-PS-001": ("cyber-ppt/poster-create", "cyberppt_create_poster", "Posterskill", "dev"),
    "CAP-PS-004": ("cyber-ppt/poster-overflow-check", "cyberppt_check_poster_overflow", "S2P", "dev"),
    "CAP-DG-001": ("cyber-ppt/diagram-editorial", "cyberppt_create_editorial_diagram", "DD", "dev"),
    "CAP-DG-003": ("cyber-ppt/diagram-import-drawio", "cyberppt_import_drawio_diagram", "DD", "dev"),
    "CAP-DG-004": ("cyber-ppt/diagram-import-mermaid", "cyberppt_import_mermaid_diagram", "DD", "dev"),
    "CAP-DG-007": ("cyber-ppt/diagram-render", "cyberppt_render_diagram", "Kroki", "dev"),
    "CAP-DG-008": ("cyber-ppt/diagram-mermaid", "cyberppt_render_mermaid", "Kroki", "dev"),
    "CAP-DG-009": ("cyber-ppt/diagram-plantuml", "cyberppt_render_plantuml", "Kroki", "dev"),
    "CAP-DG-011": ("cyber-ppt/diagram-d2", "cyberppt_render_d2", "Kroki", "dev"),
    "CAP-DG-012": ("cyber-ppt/diagram-drawio", "cyberppt_create_drawio_diagram", "DrawIO", "dev"),
    "CAP-DG-013": ("cyber-ppt/diagram-cloud", "cyberppt_create_cloud_diagram", "diagrams", "dev"),
    "CAP-DG-014": ("cyber-ppt/diagram-embed", "cyberppt_embed_diagram", "CyberPPT", "dev"),
    "CAP-AN-001": ("cyber-ppt/animation-apply", "cyberppt_apply_animation", "PPTM", "dev"),
    "CAP-AN-007": ("cyber-ppt/animation-embed", "cyberppt_embed_animation", "CyberPPT", "dev"),
    "CAP-MM-001": ("cyber-ppt/mindmap-from-markdown", "cyberppt_create_mindmap", "Markmap", "dev"),
    "CAP-MM-004": ("cyber-ppt/mindmap-embed", "cyberppt_embed_mindmap", "CyberPPT", "dev"),
    "CAP-MP-001": ("cyber-ppt/map-choropleth", "cyberppt_create_choropleth", "Folium", "gap"),
    "CAP-MP-004": ("cyber-ppt/map-embed", "cyberppt_embed_map", "CyberPPT", "gap"),
    "CAP-TB-001": ("cyber-ppt/table-generate", "cyberppt_generate_table", "GT", "dev"),
    "CAP-TB-005": ("cyber-ppt/table-embed", "cyberppt_embed_table", "CyberPPT", "dev"),
    "CAP-IF-006": ("cyber-ppt/engine-route", "cyberppt_route_engine", "CyberPPT", "dev"),
    "CAP-IF-007": ("cyber-ppt/capability-query", "cyberppt_query_capability", "CyberPPT", "dev"),
    "CAP-TM-006": ("cyber-ppt/style-select", "cyberppt_select_style", "CyberPPT", "imp"),
    "CAP-TM-007": ("cyber-ppt/brand-validate", "cyberppt_validate_brand", "CyberPPT", "dev"),
    "CAP-IC-001": ("cyber-ppt/icon-search", "cyberppt_search_icon", "CyberPPT", "imp"),
    "CAP-IC-002": ("cyber-ppt/icon-sync", "cyberppt_sync_icon", "CyberPPT", "imp"),
}

# Intent keyword -> (cap-id, weight) rules. Sourced from domain semantics.
INTENT_RULES = [
    ("infographic", "CAP-IG-003", 20),
    ("information graphic", "CAP-IG-003", 20),
    ("信息图", "CAP-IG-003", 20),
    ("scientific", "CAP-SC-001", 18),
    ("science chart", "CAP-SC-001", 18),
    ("研究图表", "CAP-SC-001", 18),
    ("illustration", "CAP-IL-001", 16),
    ("插图", "CAP-IL-001", 16),
    ("poster", "CAP-PS-001", 14),
    ("海报", "CAP-PS-001", 14),
    ("flowchart", "CAP-DG-001", 18),
    ("flow chart", "CAP-DG-001", 18),
    ("architecture diagram", "CAP-DG-001", 18),
    ("流程图", "CAP-DG-001", 18),
    ("架构图", "CAP-DG-001", 18),
    ("mermaid", "CAP-DG-008", 16),
    ("plantuml", "CAP-DG-009", 16),
    ("d2 ", "CAP-DG-011", 14),
    ("graphviz", "CAP-DG-010", 14),
    ("mindmap", "CAP-MM-001", 14),
    ("mind map", "CAP-MM-001", 14),
    ("思维导图", "CAP-MM-001", 14),
    ("animation", "CAP-AN-001", 14),
    ("动画", "CAP-AN-001", 14),
    ("chart", "CAP-CG-006", 12),
    ("图表", "CAP-CG-006", 12),
    ("table", "CAP-TB-001", 12),
    ("表格", "CAP-TB-001", 12),
    ("icon", "CAP-IC-001", 12),
    ("图标", "CAP-IC-001", 12),
    ("map", "CAP-MP-001", 10),
    ("地图", "CAP-MP-001", 10),
    ("formula", "CAP-CG-005", 12),
    ("公式", "CAP-CG-005", 12),
    ("from scratch", "CAP-CG-002", 10),
    ("从零", "CAP-CG-002", 10),
    ("new deck", "CAP-CG-002", 10),
    ("fill template", "CAP-CG-008", 10),
    ("回填", "CAP-CG-008", 10),
    ("enhance", "CAP-CG-009", 10),
    ("增强", "CAP-CG-009", 10),
    ("quick", "CAP-CG-011", 8),
    ("快速", "CAP-CG-011", 8),
]

# Engine priority for content/visual generation (higher wins on overlap).
ENGINE_PRIORITY = {
    "CyberPPT": 80,
    "DD": 75,
    "AntV": 72,
    "Scipilot": 70,
    "GT": 68,
    "Markmap": 66,
    "Remotion": 62,
    "Manim": 60,
    "PPTM": 55,
    "Banana": 58,
    "Posterskill": 56,
    "Folium": 54,
}

DOMAIN_ENGINE = {
    ".pptx": "CyberPPT",
    "svg": "CyberPPT",
    "drawingml": "CyberPPT",
    "infographic": "AntV",
    "science": "Scipilot",
    "illustration": "Banana",
    "poster": "Posterskill",
    "diagram": "DD",
    "animation": "PPTM",
    "video": "Remotion",
    "mindmap": "Markmap",
    "map": "Folium",
    "chart": "PPTM",
    "table": "GT",
    "formula": "PPTM",
}

# 8 fixed consulting styles (sourced from references/visual-system.md).
CONSULTING_STYLES = {
    "KPMG-01": {"family": "kpmg", "accent": "#005EB8"},
    "McKinsey-02": {"family": "mckinsey", "accent": "#FF7832"},
    "BCG-03": {"family": "bcg", "accent": "#0067A0"},
    "Deloitte-04": {"family": "deloitte", "accent": "#86BC25"},
    "Accenture-05": {"family": "accenture", "accent": "#A100FF"},
    "EY-06": {"family": "ey", "accent": "#FFE600"},
    "PwC-07": {"family": "pwc", "accent": "#D48C00"},
    "Bain-08": {"family": "bain", "accent": "#00A0DF"},
}

# Anti-pattern constraints (from AGENTS.md / 能力全集 反模式 section).
CONSTRAINTS = {
    "python-pptx": {
        "rule": "forbid",
        "docs": "模块 B 重建必须经 PptxGenJS 或 SVG→DrawingML，禁用 python-pptx 生成 pptx",
        "embed": ["python-pptx", "from pptx", "import pptx"],
    },
    "batch-generate": {
        "rule": "forbid",
        "docs": "禁止批量化一次性生成最终成品，必须逐页生成并逐页审批",
        "embed": ["batch=True", "generate_all", "final_deck=True"],
    },
    "blueprint-as-bg": {
        "rule": "forbid",
        "docs": "禁止把蓝图截图作为 PPTX 背景，blueprint 仅是参考",
        "embed": ["blueprint_as_background", "bg_blueprint"],
    },
    "icon-lib-mix": {
        "rule": "forbid",
        "docs": "禁止混用多种图标风格库，一张 deck 只用一种",
        "embed": ["tabler+chunk", "chunk+phosphor"],
    },
    "imagegen-evidence": {
        "rule": "forbid",
        "docs": "禁止用 ImageGen 生成的文本/数字作为事实证据",
        "embed": ["imagegen_evidence", "source='imagegen'"],
    },
    "fabricate-data": {
        "rule": "forbid",
        "docs": "禁止编造市场规模/增长率/排名/调研结果",
        "embed": ["invented_market_size", "fake_stat"],
    },
}

ROUTES = ["generate-pptx", "create-template", "fill-native", "enhance-native"]

TOOLS = {
    "cyberppt_select_skill": {
        "capability": "CAP-OR-001",
        "description": "Map a requirement to the best skill with conflict resolution.",
        "params": {"type": "object", "properties": {
            "requirement": {"type": "string"},
            "asset_type": {"type": "string"},
        }, "required": ["requirement"]},
    },
    "cyberppt_select_engine": {
        "capability": "CAP-OR-002",
        "description": "Route an asset/domain to the best generation engine (skill-level).",
        "params": {"type": "object", "properties": {
            "asset_type": {"type": "string"},
        }, "required": ["asset_type"]},
    },
    "cyberppt_select_template": {
        "capability": "CAP-OR-003",
        "description": "Select a consulting visual style / template by content type and audience.",
        "params": {"type": "object", "properties": {
            "style": {"type": "string", "enum": list(CONSULTING_STYLES)},
            "content_type": {"type": "string"},
            "audience": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_resolve_conflict": {
        "capability": "CAP-OR-004",
        "description": "Resolve multi-candidate overlap to a primary choice with rationale.",
        "params": {"type": "object", "properties": {
            "candidates": {"type": "array", "items": {"type": "string"}},
            "asset_type": {"type": "string"},
        }, "required": ["candidates"]},
    },
    "cyberppt_apply_constraints": {
        "capability": "CAP-OR-005",
        "description": "Enforce project anti-pattern gates against a code/deck/plan.",
        "params": {"type": "object", "properties": {
            "plan": {"type": "array", "items": {"type": "string"}},
            "target": {"type": "string"},
        }, "required": []},
    },
    "cyberppt_orchestrate_flow": {
        "capability": "CAP-OR-006",
        "description": "Produce a 3-phase orchestration plan (analysis->blueprint->rebuild).",
        "params": {"type": "object", "properties": {
            "requirement": {"type": "string"},
            "route": {"type": "string", "enum": ROUTES},
        }, "required": ["requirement"]},
    },
    "cyberppt_record_decision": {
        "capability": "CAP-OR-007",
        "description": "Append a routing decision to a traceable decision log file.",
        "params": {"type": "object", "properties": {
            "log": {"type": "string"},
            "decision": {"type": "string"},
        }, "required": ["log", "decision"]},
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


def _sh(item: str, text: str) -> int:
    return text.lower().count(item.lower())


def _winner(caps: list[tuple[str, int]]) -> str | None:
    if not caps:
        return None
    return max(caps, key=lambda c: c[1])[0]


def _tool_select_skill(args: dict) -> dict:
    requirement = str(args.get("requirement", "")).strip()
    if not requirement:
        raise ValueError("requirement is required")
    asset_type = str(args.get("asset_type", ""))
    scored: list[tuple[str, int]] = []
    for kw, cap_id, w in INTENT_RULES:
        score = _sh(kw, requirement)
        if score:
            scored.append((cap_id, score * w))
    if not scored:
        return _report(False, "CAP-OR-001", {"matches": [], "note": "no intent matched; describe the deliverable type"})
    best = _winner(scored)
    entries = []
    seen = set()
    for cap_id, _ in scored:
        if cap_id in seen:
            continue
        seen.add(cap_id)
        skill, mcp, source, status = CAP_REGISTRY[cap_id]
        entries.append({"capability": cap_id, "skill": skill, "mcp": mcp, "source": source, "status": status})
    primary = entries[0] if entries else {}
    if asset_type:
        engine = _tool_select_engine({"asset_type": asset_type})
        primary["engine"] = engine["detail"]["engine"]
    return _report(True, "CAP-OR-001", {"best_capability": best, "primary": primary, "matches": entries})


def _tool_select_engine(args: dict) -> dict:
    asset_type = str(args.get("asset_type", "")).strip()
    if not asset_type:
        raise ValueError("asset_type is required")
    key = asset_type.lower()
    if key in DOMAIN_ENGINE:
        return _report(True, "CAP-OR-002", {"asset_type": asset_type, "engine": DOMAIN_ENGINE[key], "priority": ENGINE_PRIORITY[DOMAIN_ENGINE[key]]})
    if key.endswith(".pptx"):
        return _report(True, "CAP-OR-002", {"asset_type": asset_type, "engine": "CyberPPT", "priority": ENGINE_PRIORITY["CyberPPT"]})
    raise ValueError(f"unknown asset_type: {asset_type}")


def _tool_select_template(args: dict) -> dict:
    style = str(args.get("style", ""))
    content_type = str(args.get("content_type", ""))
    audience = str(args.get("audience", ""))
    if style:
        if style not in CONSULTING_STYLES:
            raise ValueError(f"unknown style: {style}")
        return _report(True, "CAP-OR-003", {"style": style, **CONSULTING_STYLES[style], "template_kind": "style"})
    if not content_type and not audience:
        raise ValueError("provide style, or content_type/audience for auto-selection")
    auto = "BCG-03"
    if "finance" in content_type.lower() or "bank" in audience.lower():
        auto = "KPMG-01"
    elif "strategy" in content_type.lower() or "consulting" in audience.lower():
        auto = "McKinsey-02"
    elif "tech" in content_type.lower():
        auto = "Accenture-05"
    return _report(True, "CAP-OR-003", {"style": auto, **CONSULTING_STYLES[auto], "template_kind": "auto"})


def _tool_resolve_conflict(args: dict) -> dict:
    candidates = args.get("candidates", [])
    asset_type = str(args.get("asset_type", ""))
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("candidates must be a non-empty array")
    known = [(c, CAP_REGISTRY[c][2]) for c in candidates if isinstance(c, str) and c in CAP_REGISTRY]
    resolved: list[dict] = []
    winners: list[tuple[str, int]] = []
    for cap_id, source in known:
        pri = ENGINE_PRIORITY.get(source, 0)
        winners.append((cap_id, pri))
        resolved.append({"capability": cap_id, "source": source, "priority": pri})
    resolved.sort(key=lambda r: r["priority"], reverse=True)
    primary = resolved[0]["capability"] if resolved else None
    return _report(bool(primary), "CAP-OR-004", {
        "primary": primary,
        "primary_source": CAP_REGISTRY[primary][2] if primary else None,
        "ranked": resolved,
        "asset_type": asset_type or None,
    })


def _tool_apply_constraints(args: dict) -> dict:
    plan = args.get("plan", [])
    target = str(args.get("target", ""))
    haystacks = list(plan) if isinstance(plan, list) else [str(plan)]
    if target:
        p = Path(target)
        if p.is_file():
            try:
                haystacks.append(p.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                pass
    violations = []
    union_text = " ".join(haystacks).lower()
    for name, meta in CONSTRAINTS.items():
        for needle in meta["embed"]:
            if needle.lower() in union_text:
                violations.append({"constraint": name, "rule": meta["rule"], "docs": meta["docs"], "match": needle})
                break
    return _report(len(violations) == 0, "CAP-OR-005", {"violations": violations, "checked": list(CONSTRAINTS)})


def _tool_orchestrate_flow(args: dict) -> dict:
    requirement = str(args.get("requirement", "")).strip()
    if not requirement:
        raise ValueError("requirement is required")
    route = str(args.get("route", "generate-pptx"))
    if route not in ROUTES:
        raise ValueError(f"route must be one of {ROUTES}")
    phase1 = ["source-analysis", "storyline", "fact_id_annotation", "content_lock", "gate-G01"]
    phase2 = ["blueprint-draft", "component-signature", "visual-registry", "style-select", "gate-G02"]
    phase3 = ["route:" + route, "select-skill", "page-generation", "dual-hard-gate", "page-approval"]
    return _report(True, "CAP-OR-006", {
        "route": route,
        "phases": [
            {"phase": "analysis", "steps": phase1},
            {"phase": "blueprint", "steps": phase2},
            {"phase": "rebuild", "steps": phase3},
        ],
    })


def _tool_record_decision(args: dict) -> dict:
    log_path = _path_arg(str(args.get("log", "")))
    decision = str(args.get("decision", "")).strip()
    if not decision:
        raise ValueError("decision is required")
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(f"{decision}|{log_path}".encode()).hexdigest()[:10]
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"decision": decision, "digest": digest}, ensure_ascii=False) + "\n")
    return _report(True, "CAP-OR-007", {"logged_to": log_path, "digest": digest, "decision": decision})


IMPL = {
    "cyberppt_select_skill": _safe(_tool_select_skill),
    "cyberppt_select_engine": _safe(_tool_select_engine),
    "cyberppt_select_template": _safe(_tool_select_template),
    "cyberppt_resolve_conflict": _safe(_tool_resolve_conflict),
    "cyberppt_apply_constraints": _safe(_tool_apply_constraints),
    "cyberppt_orchestrate_flow": _safe(_tool_orchestrate_flow),
    "cyberppt_record_decision": _safe(_tool_record_decision),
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
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-orchestrate", "version": "0.1.0"}}})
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
    p = argparse.ArgumentParser(description="CyberPPT Orchestration/Decision MCP server (stdlib-only).")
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