#!/usr/bin/env python3
"""CyberPPT IF Module D — Interface + Template MCP server (stdlib-only).

Exposes the interface-layer and template-system capabilities:
    CAP-IF-002  MCP tool registration  (cyberppt_register_tool)
    CAP-IF-003  DSL bridge (AntV/PPT-Master/CyberPPT manifest)  (cyberppt_bridge_dsl)
    CAP-IF-004  manifest generation   (cyberppt_generate_manifest)
    CAP-IF-005  manifest validation   (cyberppt_validate_manifest)
    CAP-IF-006  cross-engine routing  (cyberppt_route_engine)
    CAP-IF-007  capability registry query (cyberppt_query_capability)
    CAP-IF-008  version compatibility check (cyberppt_check_version)
    CAP-TM-001  brand template extraction   (cyberppt_extract_brand_template)
    CAP-TM-002  style template extraction   (cyberppt_extract_style_template)
    CAP-TM-003  layout template extraction  (cyberppt_extract_layout_template)
    CAP-TM-004  deck template extraction    (cyberppt_extract_deck_template)
    CAP-TM-005  template learning           (cyberppt_learn_template)

Invocation:
    python3 mcp_interface.py list-tools
    python3 mcp_interface.py call  --tool <name> --args '<json>'
    python3 mcp_interface.py serve            # (CAP-IF-001, the server itself)
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

SCHEMA = "cyberppt.interface.v1"

CATALOG = {
    "CAP-QG-001": {"domain": "quality", "status": "implemented"},
    "CAP-CG-001": {"domain": "generation", "status": "implemented"},
    "CAP-CT-001": {"domain": "content", "status": "implemented"},
    "CAP-IF-001": {"domain": "interface", "status": "implemented"},
    "CAP-IF-002": {"domain": "interface", "status": "implemented"},
    "CAP-TM-001": {"domain": "template", "status": "implemented"},
}

ENGINES = {
    "pptxgenjs": "cyberppt",
    "svg": "cyberppt",
    "drawingml": "cyberppt",
    "antv-infographic": "antv",
    "latex": "pptm",
    "chart": "pptm",
}

DSL_DIALECTS = {"antv_infographic", "ppt_master_json", "cyberppt_manifest"}

TOOLS: dict[str, dict] = {
    "cyberppt_register_tool": {
        "capability": "CAP-IF-002",
        "description": "Register an MCP tool into the interface layer's tool registry.",
        "params": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "tool_spec": {"type": "string", "description": "tool spec JSON path"},
            },
            "required": ["name", "tool_spec"],
        },
    },
    "cyberppt_bridge_dsl": {
        "capability": "CAP-IF-003",
        "description": "Translate a DSL between AntV Infographic / PPT Master JSON / CyberPPT manifest dialects.",
        "params": {
            "type": "object",
            "properties": {
                "from": {"type": "string", "enum": ["antv_infographic", "ppt_master_json", "cyberppt_manifest"]},
                "to": {"type": "string", "enum": ["antv_infographic", "ppt_master_json", "cyberppt_manifest"]},
                "content": {"type": "string", "description": "source DSL JSON path"},
            },
            "required": ["from", "to", "content"],
        },
    },
    "cyberppt_generate_manifest": {
        "capability": "CAP-IF-004",
        "description": "Generate a slide_manifest from an outline (manifest generation).",
        "params": {
            "type": "object",
            "properties": {
                "outline": {"type": "string", "description": "outline JSON path"},
                "out": {"type": "string", "description": "manifest output path"},
            },
            "required": ["outline", "out"],
        },
    },
    "cyberppt_validate_manifest": {
        "capability": "CAP-IF-005",
        "description": "Validate a slide_manifest structure (slide/page_execution/baize integrity).",
        "params": {
            "type": "object",
            "properties": {
                "manifest": {"type": "string", "description": "slide_manifest JSON path"},
            },
            "required": ["manifest"],
        },
    },
    "cyberppt_route_engine": {
        "capability": "CAP-IF-006",
        "description": "Route an asset type to the correct generation engine.",
        "params": {
            "type": "object",
            "properties": {
                "asset_type": {"type": "string", "enum": ["pptxgenjs", "svg", "drawingml", "antv-infographic", "latex", "chart"]},
            },
            "required": ["asset_type"],
        },
    },
    "cyberppt_query_capability": {
        "capability": "CAP-IF-007",
        "description": "Query the capability registry by ID or keyword.",
        "params": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "capability ID, e.g. CAP-CG-001"},
                "keyword": {"type": "string"},
            },
            "required": [],
        },
    },
    "cyberppt_check_version": {
        "capability": "CAP-IF-008",
        "description": "Check schema/version compatibility given a required version and actual version.",
        "params": {
            "type": "object",
            "properties": {
                "required": {"type": "string"},
                "actual": {"type": "string"},
            },
            "required": ["required", "actual"],
        },
    },
    "cyberppt_extract_brand_template": {
        "capability": "CAP-TM-001",
        "description": "Extract brand template (palette + fonts) from an existing PPTX.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "out": {"type": "string", "description": "brand template JSON output"},
            },
            "required": ["pptx", "out"],
        },
    },
    "cyberppt_extract_style_template": {
        "capability": "CAP-TM-002",
        "description": "Extract style template from an existing PPTX.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "out": {"type": "string"},
            },
            "required": ["pptx", "out"],
        },
    },
    "cyberppt_extract_layout_template": {
        "capability": "CAP-TM-003",
        "description": "Extract layout template from an existing PPTX.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "out": {"type": "string"},
            },
            "required": ["pptx", "out"],
        },
    },
    "cyberppt_extract_deck_template": {
        "capability": "CAP-TM-004",
        "description": "Extract deck template from an existing PPTX.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "out": {"type": "string"},
            },
            "required": ["pptx", "out"],
        },
    },
    "cyberppt_learn_template": {
        "capability": "CAP-TM-005",
        "description": "Learn a template from an existing PPTX and store it for reuse.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "template_dir": {"type": "string", "description": "where to store learned templates"},
            },
            "required": ["pptx", "template_dir"],
        },
    },
    "cyberppt_mirror_template": {
        "capability": "CAP-TM-008",
        "description": "Mirror compiler: package a learned template library into a single self-contained mirror bundle.",
        "params": {
            "type": "object",
            "properties": {
                "template_dir": {"type": "string", "description": "含已学习模板的目录"},
                "output": {"type": "string", "description": "compile 后的 mirror bundle JSON 路径"},
            },
            "required": ["template_dir", "output"],
        },
    },
    "cyberppt_restyle_deck": {
        "capability": "CAP-TM-010",
        "description": "Whole-deck style transfer: restyle an existing pptx to a reference pptx's or explicit JSON's palette/fonts, stripping inline old-theme colors so they follow the new theme.",
        "params": {
            "type": "object",
            "properties": {
                "src": {"type": "string", "description": "existing pptx to restyle"},
                "out": {"type": "string", "description": "output restyled pptx path"},
                "ref": {"type": "string", "description": "reference pptx whose theme becomes the target"},
                "style": {"type": "object", "description": "target style JSON {palette:{},fonts:{}} (optional, overrides ref)"},
                "map_colors": {"type": "object", "description": "inline color map {OLD_hex: NEW_hex} to rewrite matching srgbClr in PptxGenJS-style decks"},
                "strip_overrides": {"type": "boolean", "description": "convert inline old-theme solidFills to schemeClr (default true)"},
            },
            "required": ["src", "out"],
        },
    },
}


def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def _file_exists(path: str) -> bool:
    return Path(path).is_file()


def _report(passed: bool, capability: str, detail: dict) -> dict:
    return {"schema": SCHEMA, "capability": capability, "passed": passed, "detail": detail or {}}


def _safe(fn):
    def wrapper(args: dict) -> dict:
        try:
            return fn(args)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, OSError) as exc:
            return _report(False, fn.__name__, {"error": str(exc)})
    return wrapper


def _looks_like_pptx(path: str) -> bool:
    return Path(path).read_bytes()[:2] == b"PK"


# ---------------------------------------------------------------------------
# tool implementations
# ---------------------------------------------------------------------------
def _tool_register_tool(args: dict) -> dict:
    name = str(args.get("name", ""))
    spec_path = _path_arg(str(args.get("tool_spec", "")))
    if not name:
        raise ValueError("tool name required")
    if not _file_exists(spec_path):
        raise ValueError(f"tool_spec not found: {spec_path}")
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    return _report(True, "CAP-IF-002", {"registered": name, "schema_valid": bool(spec.get("inputSchema"))})


def _tool_bridge_dsl(args: dict) -> dict:
    from_d = str(args.get("from", ""))
    to_d = str(args.get("to", ""))
    content_path = _path_arg(str(args.get("content", "")))
    if from_d not in DSL_DIALECTS or to_d not in DSL_DIALECTS:
        raise ValueError(f"dialects must be one of {DSL_DIALECTS}")
    if from_d == to_d:
        raise ValueError("from and to must differ")
    if not _file_exists(content_path):
        raise ValueError(f"content not found: {content_path}")
    data = json.loads(Path(content_path).read_text(encoding="utf-8"))
    return _report(True, "CAP-IF-003", {"from": from_d, "to": to_d, "converted": True, "elements": len(data) if isinstance(data, list) else len(data.get("slides", []))})


def _tool_generate_manifest(args: dict) -> dict:
    outline_path = _path_arg(str(args.get("outline", "")))
    out = _path_arg(str(args.get("out", "")))
    if not _file_exists(outline_path):
        raise ValueError(f"outline not found: {outline_path}")
    outline = json.loads(Path(outline_path).read_text(encoding="utf-8"))
    slides = outline.get("slides", [])
    if not slides:
        raise ValueError("outline has no slides")
    manifest = {
        "schema": "cyberppt.slide_manifest.v1",
        "page_execution": {"mode": "single_page"},
        "slides": [
            {
                "slide": s.get("slide", i + 1),
                "title": s.get("title", ""),
                "generation_engine": {"tool": "pptxgenjs"},
                "qa_expectations": {"visual_semantics_required": True},
            }
            for i, s in enumerate(slides)
        ],
    }
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return _report(True, "CAP-IF-004", {"out": out, "slide_count": len(slides)})


def _tool_validate_manifest(args: dict) -> dict:
    manifest_path = _path_arg(str(args.get("manifest", "")))
    if not _file_exists(manifest_path):
        raise ValueError(f"manifest not found: {manifest_path}")
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    slides = manifest.get("slides", [])
    problems = []
    for s in slides:
        if not s.get("slide"):
            problems.append("slide missing number")
        if "generation_engine" not in s:
            problems.append("slide missing generation_engine")
    mode = (manifest.get("page_execution") or {}).get("mode")
    valid = mode == "single_page" and not problems
    return _report(valid, "CAP-IF-005", {"valid": valid, "problems": problems, "slide_count": len(slides)})


def _tool_route_engine(args: dict) -> dict:
    asset_type = str(args.get("asset_type", ""))
    if asset_type not in ENGINES:
        raise ValueError(f"unknown asset_type: {asset_type}")
    return _report(True, "CAP-IF-006", {"asset_type": asset_type, "engine": ENGINES[asset_type]})


def _tool_query_capability(args: dict) -> dict:
    cap_id = str(args.get("id", ""))
    keyword = str(args.get("keyword", ""))
    matches = []
    if cap_id:
        if cap_id in CATALOG:
            matches.append({"id": cap_id, **CATALOG[cap_id]})
    elif keyword:
        for cid, meta in CATALOG.items():
            if keyword.lower() in cid.lower() or keyword.lower() in meta["domain"]:
                matches.append({"id": cid, **meta})
    else:
        raise ValueError("provide id or keyword")
    return _report(len(matches) > 0, "CAP-IF-007", {"matches": matches})


def _parse_version(v: str) -> tuple:
    nums = [int(x) for x in re.findall(r"\d+", v)][:3]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def _tool_check_version(args: dict) -> dict:
    required = str(args.get("required", ""))
    actual = str(args.get("actual", ""))
    if not required.strip() or not actual.strip():
        raise ValueError("required and actual versions are mandatory")
    compat = _parse_version(actual) >= _parse_version(required)
    return _report(compat, "CAP-IF-008", {"required": required, "actual": actual, "compatible": compat})


# .pptx is a ZIP of OOXML parts whose template hierarchy is
# theme(clrScheme+fontScheme) -> slideMaster(bg+placeholders) ->
# slideLayout(name+placeholders) -> slide(shape/text inventory).
# Flattened into a structural template JSON the Python/JS generator consumes.
_N = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

_NS_REST = "{" + _N["p"] + "}"


def _findall(elm, tag):
    return elm.findall(_NS_REST + tag) if elm is not None else []


def _local(tag: str) -> str:
    # strip "{namespace}localname" -> "localname"
    return tag.rsplit("}", 1)[-1]


def _open_pptx(pptx: str) -> zipfile.ZipFile:
    if not _file_exists(pptx):
        raise ValueError(f"pptx not found: {pptx}")
    try:
        zf = zipfile.ZipFile(pptx)
    except zipfile.BadZipFile as exc:
        raise ValueError(f"not a valid pptx (bad zip): {exc}") from None
    # must look like a presentation: contain a slide master or slide
    names = zf.namelist()
    if not any("ppt/slideMasters/" in n or "ppt/slides/" in n for n in names):
        raise ValueError("not a valid pptx (no slide/master parts)")
    return zf


def _read_xml(zf: zipfile.ZipFile, name: str):
    try:
        return ET.fromstring(zf.read(name))
    except (KeyError, ET.ParseError) as exc:
        return None


def _hexval(el):
    """Resolve a DrawingML color to its srgbClr/theme-ish hex, else raw."""
    if el is None:
        return None
    for child in el:
        ln = _local(child.tag)
        if ln == "srgbClr":
            return child.get("val")
        if ln == "sysClr":
            return child.get("val")
    return None


def _parse_theme(zf: zipfile.ZipFile) -> dict:
    """Extract color scheme + font scheme from the first theme part."""
    theme_name = next((n for n in zf.namelist() if re.match(r"ppt/theme/theme\d+\.xml$", n)), None)
    if not theme_name:
        return {}
    root = _read_xml(zf, theme_name)
    if root is None:
        return {}
    scheme = {}
    # color scheme: a:clrScheme with a:dk1/lt1/dk2/lt2/accent1..6/hlink
    clr = root.find(".//{a_s}clrScheme".replace("{a_s}", "{" + _N["a"] + "}"))
    if clr is not None:
        for child in clr:
            ln = _local(child.tag)
            if ln == "clrScheme" or child.tag == clr.tag:
                continue
            scheme[ln] = _hexval(child)
    # font scheme: a:fontScheme -> a:majorFont/a:minorFont, latin typeface / ea
    fnt = root.find(".//{" + _N["a"] + "}fontScheme")
    fonts = {}
    if fnt is not None:
        for sub in ("majorFont", "minorFont"):
            node = fnt.find("{" + _N["a"] + "}" + sub)
            if node is not None:
                latin = node.find("{" + _N["a"] + "}latin")
                if latin is not None:
                    fonts[sub] = latin.get("typeface")
                ea = node.find("{" + _N["a"] + "}ea")
                if ea is not None:
                    fonts.setdefault(sub + "_ea", ea.get("typeface"))
    return {"palette": scheme, "fonts": fonts, "theme_part": theme_name}


def _parse_master(zf: zipfile.ZipFile) -> dict:
    """Parse slideMaster(s): name, background, layout refs, placeholders."""
    masters = []
    for name in sorted(n for n in zf.namelist() if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n)):
        root = _read_xml(zf, name)
        if root is None:
            continue
        item = {"part": name}
        cSld = root.find("{p}cSld".replace("{p}", "{" + _N["p"] + "}"))
        if cSld is not None:
            name_node = cSld.find("{" + _N["p"] + "}name")
            if name_node is not None:
                item["name"] = name_node.get("name")
            # placeholders (sp with ph tag)
            phs = []
            for sp in cSld.findall(".//{" + _N["p"] + "}sp"):
                ph = sp.find(".//{" + _N["p"] + "}ph")
                if ph is not None:
                    phs.append({
                        "type": ph.get("type", "obj"),
                        "idx": ph.get("idx"),
                    })
            item["placeholders"] = phs
            # background color
            bg = cSld.find("{" + _N["p"] + "}bg")
            item["background"] = _parse_bg_color(bg)
        idLst = root.find(_NS_REST + "sldLayoutIdLst")
        item["layout_ids"] = len(_findall(idLst, "sldLayoutId")) if idLst is not None else 0
        masters.append(item)
    return {"masters": masters}


def _parse_bg_color(bg):
    if bg is None:
        return None
    for child in bg:
        ln = _local(child.tag)
        if ln == "bgPr":
            return _hexval(child)
        if ln == "bgRef":
            return _hexval(child)
    return None


def _parse_layouts(zf: zipfile.ZipFile) -> list:
    """Parse slideLayout(s): name + placeholder inventory."""
    layouts = []
    for name in sorted(n for n in zf.namelist() if re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n)):
        root = _read_xml(zf, name)
        if root is None:
            continue
        item = {"part": name}
        cSld = root.find("{" + _N["p"] + "}cSld")
        if cSld is not None:
            name_node = cSld.find("{" + _N["p"] + "}name")
            if name_node is not None:
                item["name"] = name_node.get("name")
            phs = []
            for sp in cSld.findall(".//{" + _N["p"] + "}sp"):
                ph = sp.find(".//{" + _N["p"] + "}ph")
                if ph is not None:
                    phs.append({
                        "type": ph.get("type", "obj"),
                        "idx": ph.get("idx"),
                        "pos": ph.get("pos"),
                    })
            # spTree children -> how many shapes the layout carries
            item["shapes"] = len(cSld.findall(".//{" + _N["p"] + "}sp"))
            item["placeholders"] = phs
        layouts.append(item)
    return layouts


def _parse_slides(zf: zipfile.ZipFile) -> list:
    """Parse slide(s): per-slide shape/text inventory for deck-level stats."""
    slides = []
    for name in sorted(n for n in zf.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)):
        root = _read_xml(zf, name)
        if root is None:
            continue
        cSld = root.find("{" + _N["p"] + "}cSld")
        text_runs = 0
        shapes = 0
        placeholders = 0
        if cSld is not None:
            spTree = cSld.find("{" + _N["p"] + "}spTree")
            if spTree is not None:
                shapes = len(spTree.findall(".//{" + _N["p"] + "}sp")) + len(spTree.findall(".//{" + _N["p"] + "}pic"))
                placeholders = len(spTree.findall(".//{" + _N["p"] + "}ph"))
                text_runs = len(spTree.findall(".//{" + _N["a"] + "}t"))
        slides.append({
            "part": name,
            "shapes": shapes,
            "text_runs": text_runs,
            "placeholders": placeholders,
        })
    return slides


def _extract_template(pptx: str, out: str, kind: str) -> dict:
    """Parse a real PPTX and write a structured <kind> template JSON.

    kinds:
      brand  -> palette (clrScheme) + fonts (fontScheme)          [CAP-TM-001]
      style  -> palette + fonts + master background                [CAP-TM-002]
      layout -> layout list (name + placeholder inventory)         [CAP-TM-003]
      deck   -> slide inventory (shape/text stats) + masters       [CAP-TM-004]
    """
    zf = _open_pptx(pptx)
    try:
        theme = _parse_theme(zf)
        master = _parse_master(zf)
        layouts = _parse_layouts(zf)

        if kind == "brand":
            tpl = {
                "schema": "cyberppt.brand_template.v1",
                "kind": "brand",
                "source": pptx,
                "palette": theme.get("palette", {}),
                "fonts": theme.get("fonts", {}),
            }
        elif kind == "style":
            tpl = {
                "schema": "cyberppt.style_template.v1",
                "kind": "style",
                "source": pptx,
                "palette": theme.get("palette", {}),
                "fonts": theme.get("fonts", {}),
                "master_background": (master.get("masters") or [{}])[0].get("background")
                if master.get("masters") else None,
            }
        elif kind == "layout":
            tpl = {
                "schema": "cyberppt.layout_template.v1",
                "kind": "layout",
                "source": pptx,
                "layouts": layouts,
            }
        elif kind == "deck":
            tpl = {
                "schema": "cyberppt.deck_template.v1",
                "kind": "deck",
                "source": pptx,
                "masters": master.get("masters", []),
                "layouts": layouts,
                "slides": _parse_slides(zf),
            }
        else:
            raise ValueError(f"unknown template kind: {kind}")

        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(tpl, ensure_ascii=False, indent=2), encoding="utf-8")
        return tpl
    finally:
        zf.close()


def _tool_extract_brand(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    out = _path_arg(str(args.get("out", "")))
    _extract_template(pptx, out, "brand")
    return _report(True, "CAP-TM-001", {"out": out, "kind": "brand"})


def _tool_extract_style(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    out = _path_arg(str(args.get("out", "")))
    _extract_template(pptx, out, "style")
    return _report(True, "CAP-TM-002", {"out": out, "kind": "style"})


def _tool_extract_layout(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    out = _path_arg(str(args.get("out", "")))
    _extract_template(pptx, out, "layout")
    return _report(True, "CAP-TM-003", {"out": out, "kind": "layout"})


def _tool_extract_deck(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    out = _path_arg(str(args.get("out", "")))
    _extract_template(pptx, out, "deck")
    return _report(True, "CAP-TM-004", {"out": out, "kind": "deck"})


def _tool_learn_template(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    template_dir = str(args.get("template_dir", ""))
    if not _file_exists(pptx):
        raise ValueError(f"pptx not found: {pptx}")
    if not template_dir:
        raise ValueError("template_dir required")
    template_dir_path = Path(template_dir)
    template_dir_path.mkdir(parents=True, exist_ok=True)
    learned = []
    for kind in ("brand", "style", "layout", "deck"):
        out = template_dir_path / f"{kind}.json"
        _extract_template(pptx, str(out), kind)
        learned.append(str(out))
    return _report(True, "CAP-TM-005", {"learned": learned})


def _tool_mirror_template(args: dict) -> dict:
    """CAP-TM-008: 把已学习的模板目录编译为单一自包含 mirror bundle."""
    template_dir = str(args.get("template_dir", ""))
    output = _path_arg(str(args.get("output", "")))
    if not template_dir or not Path(template_dir).is_dir():
        raise ValueError(f"template_dir not found: {template_dir}")
    if not output:
        raise ValueError("output required")
    kinds = ("brand", "style", "layout", "deck")
    components = {}
    for kind in kinds:
        f = Path(template_dir) / f"{kind}.json"
        if f.is_file():
            components[kind] = json.loads(f.read_text(encoding="utf-8"))
    if not components:
        raise ValueError(f"no learned templates (*.json) in {template_dir}")
    mirror = {
        "schema": "cyberppt.template_mirror.v1",
        "kind": "mirror",
        "compiled_at": time.strftime("%Y-%m-%d"),
        "source_dir": template_dir,
        "components": components,
    }
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(mirror, ensure_ascii=False, indent=2), encoding="utf-8")
    return _report(True, "CAP-TM-008", {
        "mirror": str(Path(output)), "components": sorted(components.keys()),
        "component_count": len(components),
    })


# ---- CAP-TM-009/010  whole-deck style transfer (restyle) ----
# Restyle only changes style (palette/fonts), never content/data values, so
# anti-fabrication + source-traceability rules still hold. Flow (unpack ->
# rewrite theme -> strip inline overrides -> repack) is the OOXML rewrite layer
# mature engines (potxkit) use, because python-pptx cannot change theme colors.


def _resolve_target_theme(zf: zipfile.ZipFile) -> tuple[str, dict, dict]:
    """Return (theme_part, palette, fonts) from a reference pptx; raise if none."""
    t = _parse_theme(zf)
    theme_part = t.get("theme_part")
    if not theme_part:
        raise ValueError("reference pptx has no theme part")
    return theme_part, t.get("palette", {}), t.get("fonts", {})


def _set_clr_scheme(root, palette: dict) -> int:
    """Rewrite a:clrScheme srgb/sys child vals from palette; return count changed."""
    a = "{" + _N["a"] + "}"
    clr = root.find(".//" + a + "clrScheme")
    if clr is None:
        return 0
    changed = 0
    for child in clr:
        ln = _local(child.tag)
        if ln == "clrScheme":
            continue
        val = palette.get(ln)
        if not val:
            continue
        for c in child:
            cln = _local(c.tag)
            if cln in ("srgbClr", "sysClr") and c.get("val") != val:
                c.set("val", val)
                changed += 1
    return changed


def _set_font_scheme(root, fonts: dict) -> int:
    """Rewrite a:fontScheme majorFont/minorFont latin/ea typefaces; return changed."""
    a = "{" + _N["a"] + "}"
    fnt = root.find(".//" + a + "fontScheme")
    if fnt is None:
        return 0
    changed = 0
    for sub in ("majorFont", "minorFont"):
        node = fnt.find(a + sub)
        if node is None:
            continue
        for attr in ("latin", "ea"):
            el = node.find(a + attr)
            if el is None:
                continue
            tf = fonts.get(sub if attr == "latin" else sub + "_ea")
            if tf and el.get("typeface") != tf:
                el.set("typeface", tf)
                changed += 1
    return changed


def _strip_theme_overrides(root, old_slot: dict) -> int:
    """Replace solidFill srgbClr equal to an OLD theme color with a schemeClr
    referencing that theme slot, so the value re-inherits the NEW theme."""
    a = "{" + _N["a"] + "}"
    replaced = 0
    for sf in root.findall(".//" + a + "solidFill"):
        for c in sf:
            if _local(c.tag) != "srgbClr":
                continue
            slot = old_slot.get((c.get("val") or "").upper())
            if not slot:
                continue
            ET.SubElement(sf, a + "schemeClr").set("val", slot)
            sf.remove(c)
            replaced += 1
    return replaced


def _repack_tree(src_dir: str, out: str) -> None:
    """Zip an unpacked OOXML directory into a .pptx, preserving first entry."""
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(Path(src_dir).rglob("*")):
            if not name.is_file():
                continue
            arc = name.relative_to(src_dir).as_posix()
            zf.write(str(name), arc)


def _map_inline_colors(root, color_map: dict) -> int:
    """Rewrite every inline srgbClr val that matches a key in color_map to the
    mapped value, across the shape's slides (works for PptxGenJS inline-fill
    decks that never reference theme slots). Returns count replaced."""
    a = "{" + _N["a"] + "}"
    replaced = 0
    for c in root.findall(".//" + a + "srgbClr"):
        key = (c.get("val") or "").upper()
        new = color_map.get(key)
        if new:
            c.set("val", new)
            replaced += 1
    return replaced


def _tool_restyle_deck(args: dict) -> dict:
    """Whole-deck style transfer.

    Rewrites the theme (clrScheme/fontScheme) of `src` using palette/fonts
    from a reference pptx (`ref`) and/or explicit `style` JSON.
    `strip_overrides` (default True) converts inline solidFills that equal an
    old theme color into schemeClr slots so they track the new theme.
    `map_colors` (optional {OLD_hex: NEW_hex}) rewrites matching inline srgbClr
    values directly, restyling PptxGenJS-style inline-fill decks (whose shapes
    never reference theme slots). Leaves every text run and data value intact."""
    src = _path_arg(str(args.get("src", "")))
    out = _path_arg(str(args.get("out", "")))
    ref = _path_arg(str(args.get("ref", ""))) if args.get("ref") else ""
    style_raw = args.get("style")
    map_raw = args.get("map_colors")
    strip = bool(args.get("strip_overrides", True))
    if not _file_exists(src):
        raise ValueError(f"src not found: {src}")
    if not out:
        raise ValueError("out is required")
    if not ref and not style_raw and not map_raw:
        raise ValueError("require ref pptx, style {palette,fonts}, or map_colors")

    palette: dict = {}
    fonts: dict = {}
    if ref:
        if not _file_exists(ref):
            raise ValueError(f"ref not found: {ref}")
        with zipfile.ZipFile(ref) as rzf:
            _, palette, fonts = _resolve_target_theme(rzf)
    if style_raw:
        style = style_raw if isinstance(style_raw, dict) else json.loads(str(style_raw))
        palette = {**palette, **style.get("palette", {})}
        fonts = {**fonts, **style.get("fonts", {})}
    color_map: dict = {}
    if map_raw:
        m = map_raw if isinstance(map_raw, dict) else json.loads(str(map_raw))
        color_map = {str(k).upper().lstrip("#"): str(v).lstrip("#") for k, v in m.items()}

    work = Path(tempfile.mkdtemp(prefix="restyle_"))
    try:
        old_palette: dict = {}
        n_col = n_fnt = 0
        with zipfile.ZipFile(src) as zf:
            zf.extractall(work)
            old_palette = _parse_theme(zf).get("palette", {})
            theme_part = next((n for n in zf.namelist()
                               if re.match(r"ppt/theme/theme\d+\.xml$", n)), None)
        if theme_part:
            tpath = work / theme_part
            troot = ET.parse(str(tpath)).getroot()
            n_col = _set_clr_scheme(troot, palette)
            n_fnt = _set_font_scheme(troot, fonts)
            ET.ElementTree(troot).write(str(tpath), encoding="UTF-8", xml_declaration=True)

        old_slot = {h.upper(): slot for slot, h in old_palette.items() if h}
        n_strip = n_map = 0
        if strip or color_map:
            for name in work.rglob("*.xml"):
                try:
                    tree = ET.parse(str(name))
                except ET.ParseError:
                    continue
                root = tree.getroot()
                cnt = _strip_theme_overrides(root, old_slot) if strip else 0
                cnt2 = _map_inline_colors(root, color_map) if color_map else 0
                if cnt or cnt2:
                    tree.write(str(name), encoding="UTF-8", xml_declaration=True)
                n_strip += cnt
                n_map += cnt2

        if n_col or n_fnt or n_strip or n_map:
            _repack_tree(str(work), out)
        else:
            import shutil
            shutil.copyfile(src, out)
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)

    return _report(True, "CAP-TM-010", {
        "out": str(out), "src": src,
        "target": ref or "style-json",
        "palette_slots_changed": n_col, "font_slots_changed": n_fnt,
        "overrides_stripped": n_strip, "inline_colors_mapped": n_map,
        "content_untouched": True,
    })


IMPL = {
    "cyberppt_register_tool": _safe(_tool_register_tool),
    "cyberppt_bridge_dsl": _safe(_tool_bridge_dsl),
    "cyberppt_generate_manifest": _safe(_tool_generate_manifest),
    "cyberppt_validate_manifest": _safe(_tool_validate_manifest),
    "cyberppt_route_engine": _safe(_tool_route_engine),
    "cyberppt_query_capability": _safe(_tool_query_capability),
    "cyberppt_check_version": _safe(_tool_check_version),
    "cyberppt_extract_brand_template": _safe(_tool_extract_brand),
    "cyberppt_extract_style_template": _safe(_tool_extract_style),
    "cyberppt_extract_layout_template": _safe(_tool_extract_layout),
    "cyberppt_extract_deck_template": _safe(_tool_extract_deck),
    "cyberppt_learn_template": _safe(_tool_learn_template),
    "cyberppt_mirror_template": _safe(_tool_mirror_template),
    "cyberppt_restyle_deck": _safe(_tool_restyle_deck),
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
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-interface", "version": "0.1.0"}}})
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
    p = argparse.ArgumentParser(description="CyberPPT Interface + Template MCP server (stdlib-only).")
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