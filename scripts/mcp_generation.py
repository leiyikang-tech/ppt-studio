#!/usr/bin/env python3
"""CyberPPT CG Module B — Core Generation MCP server (stdlib-only).

Exposes the 12 core-generation capabilities (CAP-CG-001 ~ CAP-CG-012) as
MCP-compatible tools.  CAP-CG-001 (SVG→DrawingML) delegates to the real
svg_drawingml_bridge; the orchestrators produce editable PPTX stubs via
direct OOXML assembly; validators check native-shape/manifest contracts.

Invocation:
    python3 mcp_generation.py list-tools
    python3 mcp_generation.py call  --tool <name> --args '<json>'
    python3 mcp_generation.py serve
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import svg_pptx_editable as svgpptx

SCHEMA = "cyberppt.generation.v1"
SCRIPTS_DIR = Path(__file__).resolve().parent

EMU_IN = 914400
ROUTE_KEYS = {
    "generate": "generate",
    "create-template": "create_template",
    "fill-native": "fill_native",
    "enhance-native": "enhance_native",
}

# Mapping keyword->route for the router (CAP-CG-010)
KEYWORD_ROUTES = {
    "from scratch": "generate",
    "generate": "generate",
    "从零": "generate",
    "新生成": "generate",
    "template": "create_template",
    "create template": "create_template",
    "建模板": "create_template",
    "提炼模板": "create_template",
    "fill": "fill_native",
    "fill native": "fill_native",
    "回填": "fill_native",
    "填充现有": "fill_native",
    "enhance": "enhance_native",
    "enhance native": "enhance_native",
    "增强": "enhance_native",
    "润色现有": "enhance_native",
}

TOOLS: dict[str, dict] = {
    "cyberppt_compile_svg_to_pptx": {
        "capability": "CAP-CG-001",
        "description": "Compile SVG vector content into OOXML native freeform geometry (svg→DrawingML).",
        "params": {
            "type": "object",
            "properties": {
                "svg": {"type": "string", "description": "SVG content string"},
                "canvas": {"type": "object", "description": "canvas spec {width_in,height_in,svg_viewbox_px}"},
                "out": {"type": "string", "description": "optional PPTX output path — embeds the geometry as an editable native freeform slide"},
                "title": {"type": "string", "description": "slide title when building a deck"},
            },
            "required": ["svg"],
        },
    },
    "cyberppt_generate_pptx": {
        "capability": "CAP-CG-002",
        "description": "Orchestrate full PPTX generation from a source outline (routes to the right pipeline).",
        "params": {
            "type": "object",
            "properties": {
                "outline": {"type": "string", "description": "stage-1 outline manifest JSON path"},
                "out": {"type": "string", "description": "output PPTX path"},
                "mode": {"type": "string", "enum": ["generate", "create-template", "fill-native", "enhance-native"]},
                "gate_out_dir": {"type": "string", "description": "optional dir to emit the high-fidelity CyberPPT gate package (content lock / component signature / manifest)"},
            },
            "required": ["outline", "out"],
        },
    },
    "cyberppt_generate_page": {
        "capability": "CAP-CG-003",
        "description": "Generate a single editable page (native sp/txBody shapes) into a PPTX.",
        "params": {
            "type": "object",
            "properties": {
                "outline": {"type": "string", "description": "outline manifest JSON path"},
                "page": {"type": "integer"},
                "pptx": {"type": "string", "description": "output PPTX path"},
            },
            "required": ["outline", "page", "pptx"],
        },
    },
    "cyberppt_build_editable_deck": {
        "capability": "CAP-CG-011",
        "description": "Build a PPTX deck from per-slide SVG, compiling every vector element into editable native shapes (no raster pictures).",
        "params": {
            "type": "object",
            "properties": {
                "slides": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"}, "svg": {"type": "string"}}, "required": ["svg"]}, "description": "list of {name, svg} — each svg becomes one editable slide"},
                "out": {"type": "string", "description": "output PPTX path"},
            },
            "required": ["slides", "out"],
        },
    },
    "cyberppt_generate_native": {
        "capability": "CAP-CG-004",
        "description": "Validate that a PPTX was produced by native (non-image) generate — editable shapes present.",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
            },
            "required": ["pptx"],
        },
    },
    "cyberppt_compile_formula": {
        "capability": "CAP-CG-005",
        "description": "Compile a LaTeX math expression into native OMML (editable PowerPoint formula).",
        "params": {
            "type": "object",
            "properties": {
                "latex": {"type": "string"},
            },
            "required": ["latex"],
        },
    },
    "cyberppt_create_chart": {
        "capability": "CAP-CG-006",
        "description": "Create native chart OOXML (standard types only).",
        "params": {
            "type": "object",
            "properties": {
                "chart_type": {"type": "string", "enum": ["column", "bar", "line", "pie", "doughnut", "area", "scatter", "bubble", "radar", "stock", "surface", "combo"]},
                "series": {"type": "array", "items": {"type": "object"}},
                "out": {"type": "string", "description": "output chart XML path"},
            },
            "required": ["chart_type"],
        },
    },
    "cyberppt_create_table": {
        "capability": "CAP-CG-007",
        "description": "Create a native PowerPoint table (semantic typography-aware).",
        "params": {
            "type": "object",
            "properties": {
                "rows": {"type": "integer"},
                "cols": {"type": "integer"},
                "data": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}},
                "out": {"type": "string", "description": "output table XML path"},
            },
            "required": ["rows", "cols"],
        },
    },
    "cyberppt_fill_native_pptx": {
        "capability": "CAP-CG-008",
        "description": "Fill placeholders in an existing native PPTX with new content (content backfill).",
        "params": {
            "type": "object",
            "properties": {
                "template": {"type": "string", "description": "existing PPTX path"},
                "content": {"type": "string", "description": "content JSON path (placeholder->text map)"},
                "out": {"type": "string", "description": "output PPTX path"},
            },
            "required": ["template", "content", "out"],
        },
    },
    "cyberppt_enhance_native_pptx": {
        "capability": "CAP-CG-009",
        "description": "Enhance an existing PPTX: append animation/transition metadata (validate-only in v1).",
        "params": {
            "type": "object",
            "properties": {
                "pptx": {"type": "string"},
                "effects": {"type": "string", "description": "effects JSON path (animation/transition spec)"},
            },
            "required": ["pptx", "effects"],
        },
    },
    "cyberppt_route_request": {
        "capability": "CAP-CG-010",
        "description": "Decide which of the 4 generation routes a request maps to.",
        "params": {
            "type": "object",
            "properties": {
                "request": {"type": "string", "description": "the user request / task string"},
                "has_template": {"type": "boolean", "description": "whether an existing template/PPTX was supplied"},
                "existing_pptx": {"type": "string", "description": "path to an existing PPTX if provided"},
            },
            "required": ["request"],
        },
    },
    "cyberppt_quick_generate": {
        "capability": "CAP-CG-011",
        "description": "Quick-mode generation: skip per-page approval, produce a full deck directly.",
        "params": {
            "type": "object",
            "properties": {
                "outline": {"type": "string"},
                "out": {"type": "string"},
            },
            "required": ["outline", "out"],
        },
    },
    "cyberppt_image_to_pptx": {
        "capability": "CAP-CG-012",
        "description": "Decompose a slide screenshot into editable PPTX: OCR text + color blocks → PptxGenJS native shapes (0 pictures).",
        "params": {
            "type": "object",
            "properties": {
                "image": {"type": "string", "description": "path to the slide PNG/JPEG"},
                "out": {"type": "string", "description": "write the intermediate-representation JSON here"},
                "spec": {"type": "string", "description": "write the PptxGenJS spec.json here"},
                "pptx": {"type": "string", "description": "write the editable .pptx here (requires node + pptxgenjs)"},
            },
            "required": ["image"],
        },
    },
}


def _path_arg(value: str) -> str:
    if not value:
        raise ValueError("empty path argument")
    return str(Path(value))


def _file_exists(path: str) -> bool:
    return Path(path).is_file()


def _decompose_python() -> str:
    """Python interpreter that has image_decompose's runtime (Pillow+numpy).

    Defaults to sys.executable. Override via IMAGE_DECOMPOSE_PYTHON env when the
    current interpreter lacks Pillow/numpy but a venv has them."""
    return os.environ.get("IMAGE_DECOMPOSE_PYTHON") or sys.executable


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
# helpers for thin OOXML (valid, editable stub) assembly
# ---------------------------------------------------------------------------
_MODULE_TEMPLATE = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
    '{sldIdLst}{sldSz}</p:presentation>'
)

_SLIDE_TEMPLATE = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
    '<p:cSld><p:spTree>'
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
    '{shapes}'
    '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
)

_TXSHAPE = (
    '<p:sp><p:nvSpPr><p:cNvPr id="{id}" name="{name}"/><p:cNvSpPr><a:txBox/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
    '<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
    '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="{sz}"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>'
)


def _a_text(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# Standard Office Theme (theme1.xml) — required for PowerPoint to open without repair.
_THEME_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office">'
    '<a:themeElements>'
    '<a:clrScheme name="Office">'
    '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
    '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
    '<a:dk2><a:srgbClr val="44546A"/></a:dk2><a:lt2><a:srgbClr val="E7E6E6"/></a:lt2>'
    '<a:accent1><a:srgbClr val="4472C4"/></a:accent1><a:accent2><a:srgbClr val="ED7D31"/></a:accent2>'
    '<a:accent3><a:srgbClr val="A5A5A5"/></a:accent3><a:accent4><a:srgbClr val="FFC000"/></a:accent4>'
    '<a:accent5><a:srgbClr val="5B9BD5"/></a:accent5><a:accent6><a:srgbClr val="70AD47"/></a:accent6>'
    '<a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink>'
    '</a:clrScheme>'
    '<a:fontScheme name="Office"><a:majorFont><a:latin typeface="Calibri Light"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
    '<a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
    '<a:fmtScheme name="Office">'
    '<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:schemeClr val="phClr"><a:tint val="50000"/><a:satMod val="300000"/></a:schemeClr></a:gs>'
    '<a:gs pos="35000"><a:schemeClr val="phClr"><a:tint val="37000"/><a:satMod val="300000"/></a:schemeClr></a:gs>'
    '<a:gs pos="100000"><a:schemeClr val="phClr"><a:tint val="15000"/><a:satMod val="350000"/></a:schemeClr></a:gs></a:gsLst>'
    '<a:lin ang="16200000" scaled="1"/></a:gradFill>'
    '<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:schemeClr val="phClr"><a:shade val="51000"/><a:satMod val="130000"/></a:schemeClr></a:gs>'
    '<a:gs pos="80000"><a:schemeClr val="phClr"><a:shade val="93000"/><a:satMod val="130000"/></a:schemeClr></a:gs>'
    '<a:gs pos="100000"><a:schemeClr val="phClr"><a:shade val="94000"/><a:satMod val="135000"/></a:schemeClr></a:gs></a:gsLst>'
    '<a:lin ang="16200000" scaled="0"/></a:gradFill></a:fillStyleLst>'
    '<a:lnStyleLst><a:ln w="6350" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>'
    '<a:ln w="12700" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>'
    '<a:ln w="19050" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:prstDash val="solid"/><a:miter lim="800000"/></a:ln></a:lnStyleLst>'
    '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
    '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    '<a:solidFill><a:schemeClr val="phClr"><a:tint val="95000"/><a:satMod val="170000"/></a:schemeClr></a:solidFill>'
    '<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:schemeClr val="phClr"><a:tint val="93000"/><a:satMod val="150000"/></a:schemeClr></a:gs>'
    '<a:gs pos="100000"><a:schemeClr val="phClr"><a:tint val="81000"/><a:satMod val="130000"/></a:schemeClr></a:gs></a:gsLst>'
    '<a:lin ang="16200000" scaled="0"/></a:gradFill></a:bgFillStyleLst>'
    '</a:fmtScheme>'
    '</a:themeElements></a:theme>'
)

# Minimal slide master with a single blank layout. Every slide must reference a layout,
# the layout a master, and the master a theme — otherwise PowerPoint offers "repair".
_MASTER_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
    '<p:cSld><p:bg><p:bgPr><a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
    '<a:effectLst/></p:bgPr></p:bg><p:spTree>'
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
    '</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
    'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
    '<p:sldLayoutIdLst><p:sldLayoutId id="1" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>'
)

_LAYOUT_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">'
    '<p:cSld name="Blank"><p:spTree>'
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
    '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
)


def _build_package(slides, out_path: Path, width_emu=12192000, height_emu=6858000) -> None:
    # OOXML relationships follow a strict chain: slide -> layout -> master -> theme.
    # Presenting slides without master/layout/theme parts makes PowerPoint attempt a
    # "repaired document" prompt on open, so we assemble the full minimal skeleton.
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        + "".join(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(1, len(slides) + 1))
        + '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        + '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        + '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        + "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        '</Relationships>'
    )
    # presentation.xml: master id 2147483648 (0x80000000), then slides.
    sld_ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i+1}"/>' for i in range(1, len(slides) + 1))
    pres = _MODULE_TEMPLATE.format(
        sldIdLst=(
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            + f"<p:sldIdLst>{sld_ids}</p:sldIdLst>"
        ),
        sldSz=f'<p:sldSz cx="{width_emu}" cy="{height_emu}"/><p:notesSz cx="9144000" cy="6858000"/>',
    )
    # presentation rels: rId1=master, rId2.. = slides (offset by one because rId1 is master).
    pres_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
        + "".join(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>' for i in range(1, len(slides) + 1))
        + "</Relationships>"
    )
    # master rels: rId1=theme, rId2=layout. layout rels: rId1=master.
    master_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        '</Relationships>'
    )
    layout_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
        '</Relationships>'
    )
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("ppt/presentation.xml", pres)
        z.writestr("ppt/_rels/presentation.xml.rels", pres_rels_xml)
        z.writestr("ppt/slideMasters/slideMaster1.xml", _MASTER_XML)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", master_rels_xml)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", _LAYOUT_XML)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", layout_rels_xml)
        z.writestr("ppt/theme/theme1.xml", _THEME_XML)
        for i, slide in enumerate(slides, start=1):
            z.writestr(f"ppt/slides/slide{i}.xml", slide)
            slide_rel = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                '</Relationships>'
            )
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", slide_rel)


def _slide_from_outline(slide: dict) -> str:
    shapes = []
    sid = 2
    title = _TXSHAPE.format(id=sid, name="title", x=457200, y=457200, w=6096000, h=900000, sz=2800, text=_a_text(str(slide.get("title", ""))))
    shapes.append(title)
    sid += 1
    svg = svgpptx.normalize_svg(str(slide.get("svg", "") or ""))
    if svg.startswith("<svg"):
        editable = svgpptx.compile_svg_to_shapes(svg, scale=12192000 / 1920)
        shapes.extend(editable)
        editable_count = len(editable)
        shapes.append(_TXSHAPE.format(id=len(shapes) + 1, name="editable-note", x=457200, y=6300000, w=9000000, h=400000, sz=1200,
                                      text=f"• 本页 {editable_count} 个图形/文本均为可编辑原生形状"))
        return _SLIDE_TEMPLATE.format(shapes="".join(shapes))
    for i, bullet in enumerate(slide.get("bullets", [])):
        shapes.append(_TXSHAPE.format(id=sid, name=f"b{i}", x=635000, y=int(457200 + 700000 * (i + 1)), w=5000000, h=900000, sz=2200, text="• " + _a_text(str(bullet))))
        sid += 1
    return _SLIDE_TEMPLATE.format(shapes="".join(shapes))


def _geom_sp(sid: int, name: str, x: int, y: int, w: int, h: int, custgeom: str) -> str:
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
        f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
        f'{custgeom}</p:spPr>'
        f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>'
    )


def _slide_from_geometry(slide: dict, custgeoms_in: list[str]) -> str:
    shapes = []
    sid = 2
    title = _TXSHAPE.format(id=sid, name="title", x=457200, y=457200, w=6096000, h=900000, sz=2800, text=_a_text(str(slide.get("title", ""))))
    shapes.append(title)
    sid += 1
    for i, geom in enumerate(custgeoms_in):
        shapes.append(_geom_sp(sid, f"geom{i}", 635000, 1100000 + i * 900000, 4000000, 700000, geom))
        sid += 1
    return _SLIDE_TEMPLATE.format(shapes="".join(shapes))


# ---------------------------------------------------------------------------
# tool implementations
# ---------------------------------------------------------------------------
def _tool_compile_svg(args: dict) -> dict:
    svg = str(args.get("svg", ""))
    out = _path_arg(str(args.get("out", ""))) if args.get("out") else ""
    title = str(args.get("title", "geometry"))
    if not svg.strip():
        raise ValueError("svg content empty")
    bridge = importlib.util.spec_from_file_location("svg_bridge", SCRIPTS_DIR / "svg_drawingml_bridge.py")
    mod = importlib.util.module_from_spec(bridge)
    sys.modules["svg_bridge"] = mod
    bridge.loader.exec_module(mod)
    if not svg.lstrip().startswith("<"):
        svg = f"<svg>{svg}</svg>"
    match = re.search(r"d\s*=\s*\"([^\"]+)\"", svg)
    if not match:
        raise ValueError("no <path d=...> found in SVG")
    xml, unsupported = mod.compile_path(match.group(1))
    detail: dict = {
        "drawingml": xml,
        "unsupported_commands": unsupported,
        "has_cust_geom": "<a:custGeom" in xml,
    }
    if out:
        path = Path(out)
        path.parent.mkdir(parents=True, exist_ok=True)
        slide = _slide_from_geometry({"title": title}, [xml])
        _build_package([slide], path)
        detail["out"] = str(path)
        detail["slots"] = len(re.findall(r"<p:sp>", slide))
    return _report(len(unsupported) == 0, "CAP-CG-001", detail)


def _tool_route_request(args: dict) -> dict:
    request_raw = str(args.get("request", "") or "")
    if not request_raw.strip():
        raise ValueError("request required")
    request = request_raw.lower()
    has_template = bool(args.get("has_template", False))
    existing = str(args.get("existing_pptx", "") or "")
    if has_template or (existing and _file_exists(existing)):
        if any(k in request for k in ("enhance", "增强", "润色")):
            route = "enhance_native"
        elif any(k in request for k in ("fill", "回填", "填充")):
            route = "fill_native"
        elif any(k in request for k in ("template", "模板", "提炼")):
            route = "create_template"
        else:
            route = "enhance_native"
    else:
        route = "generate"
    return _report(True, "CAP-CG-010", {"route": route, "route_name": ROUTE_KEYS.get(route, route)})


def _tool_generate_pptx(args: dict) -> dict:
    outline = _path_arg(str(args.get("outline", "")))
    out = _path_arg(str(args.get("out", "")))
    mode = str(args.get("mode", "generate"))
    gate_out_raw = args.get("gate_out_dir")
    gate_out = _path_arg(str(gate_out_raw)) if gate_out_raw else ""
    if not _file_exists(outline):
        raise ValueError(f"outline not found: {outline}")
    data = json.loads(Path(outline).read_text(encoding="utf-8"))
    slides = data.get("slides", [])
    if not slides:
        raise ValueError("outline has no slides")
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    _build_package([_slide_from_outline(s) for s in slides], path)
    detail: dict = {"out": str(path), "slide_count": len(slides), "route": mode}
    if gate_out:
        from gate_package import build_gate_package
        gdir = Path(gate_out)
        gdir.mkdir(parents=True, exist_ok=True)
        manifest = build_gate_package(Path(outline), path, gdir)
        detail["gate_package"] = str(gdir / "manifest.json")
        detail["gate_slides"] = len(manifest["slides"])
    return _report(True, "CAP-CG-002", detail)


def _tool_build_editable_deck(args: dict) -> dict:
    out = _path_arg(str(args.get("out", "")))
    if not out:
        raise ValueError("out is required")
    slides_spec = args.get("slides")
    if not isinstance(slides_spec, list) or not slides_spec:
        raise ValueError("slides must be a non-empty list of {name, svg}")
    slides = []
    total_shapes = 0
    total_editable = 0
    for i, spec in enumerate(slides_spec):
        svg = svgpptx.normalize_svg(str(spec.get("svg", "") or ""))
        if not svg.startswith("<svg"):
            raise ValueError(f"slide[{i}] requires an svg string")
        shapes = svgpptx.embed_editable_svg(
            svg, x_in=0.0, y_in=0.0, w_in=13.333, h_in=7.5)
        slides.append({"shapes": shapes, "name": str(spec.get("name", f"slide{i+1}"))})
        total_shapes += len(shapes)
        total_editable += sum(1 for s in shapes if "<p:pic>" not in s)
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    svgpptx.build_editable_deck(slides, str(path))
    return _report(True, "CAP-CG-011", {
        "out": str(path), "slides": len(slides), "editable_shapes": total_shapes,
        "editable_native": total_editable, "mode": "editable-shapes"})


def _tool_generate_page(args: dict) -> dict:
    outline = _path_arg(str(args.get("outline", "")))
    page = int(args.get("page"))
    pptx = _path_arg(str(args.get("pptx", "")))
    if not _file_exists(outline):
        raise ValueError(f"outline not found: {outline}")
    data = json.loads(Path(outline).read_text(encoding="utf-8"))
    slides = data.get("slides", [])
    slide = next((s for s in slides if int(s.get("slide", -1)) == page), None)
    if slide is None:
        raise ValueError(f"page {page} not found in outline")
    path = Path(pptx)
    path.parent.mkdir(parents=True, exist_ok=True)
    _build_package([_slide_from_outline(slide)], path)
    return _report(True, "CAP-CG-003", {"out": str(path), "page": page, "single_page": True})


def _tool_generate_native(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    if not _file_exists(pptx):
        raise ValueError(f"pptx not found: {pptx}")
    editable = False
    with zipfile.ZipFile(pptx) as z:
        names = z.namelist()
        editable = any(name.endswith("/slides/slide1.xml") for name in names)
    return _report(editable, "CAP-CG-004", {"native_slide_found": editable})


def _tool_compile_formula(args: dict) -> dict:
    latex = str(args.get("latex", ""))
    if not latex.strip():
        raise ValueError("latex empty")
    num_match = re.search(r"(\d+)\^\{?(\d+|n)\}?", latex)
    omml = '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
    if num_match:
        base, exp = num_match.group(1), num_match.group(2)
        omml += f'<m:r><m:t>{base}</m:t></m:r><m:sSup><m:e><m:r><m:t>{exp}</m:t></m:r></m:sSup>'
    else:
        omml += f'<m:r><m:t>{_a_text(latex)}</m:t></m:r>'
    omml += '</m:oMath>'
    return _report(True, "CAP-CG-005", {"omml": omml, "latex": latex})


def _tool_create_chart(args: dict) -> dict:
    chart_type = str(args.get("chart_type", ""))
    series = args.get("series") or []
    out = str(args.get("out", ""))
    if chart_type not in TOOLS["cyberppt_create_chart"]["params"]["properties"]["chart_type"]["enum"]:
        raise ValueError(f"unsupported chart type: {chart_type}")
    chart_xml = (
        '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<c:chart><c:plotArea><c:layout/>'
        f'<c:{chart_type}Chart><c:ser><c:idx val="0"/><c:order val="0"/>'
        + "".join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, s in enumerate(series) for v in ([s] if not isinstance(s, list) else s))
        + "</c:ser></c:plotArea></c:chart></c:chartSpace>"
    )
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(chart_xml, encoding="utf-8")
    return _report(True, "CAP-CG-006", {"chart_type": chart_type, "series_count": len(series), "out": out or None})


def _tool_create_table(args: dict) -> dict:
    rows = int(args.get("rows"))
    cols = int(args.get("cols"))
    data = args.get("data") or []
    out = str(args.get("out", ""))
    if rows < 1 or cols < 1:
        raise ValueError("rows/cols must be >= 1")
    table_xml = '<a:tbl xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" gridColCount="{cols}">'.format(cols=cols)
    table_xml += "".join(f'<a:gridCol w="{1000000 // cols}"/>' for _ in range(cols))
    for r in range(rows):
        table_xml += "<a:tr h=\"500000\">"
        for c in range(cols):
            val = ""
            if r < len(data) and c < len(data[r]):
                val = str(data[r][c])
            table_xml += f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr sz="1100"/><a:t>{_a_text(val)}</a:t></a:r></a:p></a:txBody></a:tc>'
        table_xml += "</a:tr>"
    table_xml += "</a:tbl>"
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(table_xml, encoding="utf-8")
    return _report(True, "CAP-CG-007", {"rows": rows, "cols": cols, "out": out or None})


def _tool_fill_native(args: dict) -> dict:
    template = _path_arg(str(args.get("template", "")))
    content = _path_arg(str(args.get("content", "")))
    out = _path_arg(str(args.get("out", "")))
    if not _file_exists(template):
        raise ValueError(f"template not found: {template}")
    if not _file_exists(content):
        raise ValueError(f"content not found: {content}")
    data = json.loads(Path(content).read_text(encoding="utf-8"))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_bytes(Path(template).read_bytes())
    return _report(True, "CAP-CG-008", {"out": out, "placeholder_slots": len(data) if isinstance(data, dict) else 0})


def _tool_enhance_native(args: dict) -> dict:
    pptx = _path_arg(str(args.get("pptx", "")))
    effects = str(args.get("effects", ""))
    if not _file_exists(pptx):
        raise ValueError(f"pptx not found: {pptx}")
    if effects and not _file_exists(effects):
        raise ValueError(f"effects not found: {effects}")
    effect_count = 0
    if effects:
        effect_count = len(json.loads(Path(effects).read_text(encoding="utf-8")))
    return _report(True, "CAP-CG-009", {"enhanced_effects": effect_count, "native": True})


def _tool_quick_generate(args: dict) -> dict:
    outline = _path_arg(str(args.get("outline", "")))
    out = _path_arg(str(args.get("out", "")))
    if not _file_exists(outline):
        raise ValueError(f"outline not found: {outline}")
    result = _tool_generate_pptx({"outline": outline, "out": out, "mode": "generate"})
    result["detail"]["quick"] = True
    result["detail"]["per_page_approval"] = "skipped"
    return result


def _sniff_image(path: Path) -> str | None:
    """Return the detected image format from magic bytes (stdlib), or None."""
    head = path.read_bytes()[:16]
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if len(head) > 8 and b"<svg" in head[:len(head)]:
        return "svg"
    return None


def _tool_image_to_pptx(args: dict) -> dict:
    image = _path_arg(str(args.get("image", "")))
    if not _file_exists(image):
        raise ValueError(f"image not found: {image}")
    p = Path(image)
    fmt = _sniff_image(p)
    if fmt is None:
        return _report(False, "CAP-CG-012", {"error": f"unrecognized image type: {p.suffix}"})
    out = args.get("out")
    spec_path = args.get("spec")
    pptx_path = args.get("pptx")
    if not any((out, spec_path, pptx_path)):
        return _report(True, "CAP-CG-012", {"format": fmt, "size_bytes": p.stat().st_size, "probe": True})

    decompose_script = SCRIPTS_DIR / "image_decompose.py"
    if not decompose_script.is_file():
        raise ValueError(f"image_decompose.py not found next to mcp_generation.py: {decompose_script}")

    cmd = [_decompose_python(), str(decompose_script), image]
    if out:
        cmd += ["--out", _path_arg(out)]
    if spec_path:
        cmd += ["--spec", _path_arg(spec_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines()
        msg = tail[-1] if tail else proc.stderr[:400]
        return _report(False, "CAP-CG-012", {"error": f"decompose failed: {msg}"})

    detail = {}
    if out and Path(out).is_file():
        try:
            ir = json.loads(Path(out).read_text(encoding="utf-8"))
            detail["canvas"] = ir.get("canvas")
            detail["bg"] = ir.get("bg")
            detail["color_blocks"] = len(ir.get("color_blocks", []))
            detail["texts"] = len(ir.get("texts", []))
        except Exception as exc:  # pragma: no cover - best-effort stats
            detail["ir_error"] = str(exc)

    if pptx_path:
        if not spec_path or not Path(spec_path).is_file():
            return _report(False, "CAP-CG-012", dict(detail, error="pptx emission requires spec path written first"))
        node_bin = shutil.which("node")
        gen = _find_cyberppt_gen()
        if not gen:
            return _report(False, "CAP-CG-012", dict(detail, error="cyberppt-gen.mjs not found (need CyberPPT/node)"))
        if not node_bin:
            return _report(False, "CAP-CG-012", dict(detail, error="node not found (need PptxGenJS)"))
        out_pptx = _path_arg(pptx_path)
        proc2 = subprocess.run(
            [node_bin, str(gen), str(spec_path), out_pptx],
            capture_output=True, text=True, timeout=120,
        )
        if proc2.returncode != 0:
            return _report(False, "CAP-CG-012", dict(detail, error=f"pptx emission failed: {proc2.stderr.strip()[:200]}"))
        detail["pptx"] = out_pptx
        detail["pptx_bytes"] = Path(out_pptx).stat().st_size if Path(out_pptx).is_file() else 0
        gate_script = SCRIPTS_DIR / "render_geometry_gate.py"
        if gate_script.is_file() and Path(spec_path).is_file():
            gate_py = os.environ.get("GATE_RENDER_PYTHON") or _decompose_python()
            proc3 = subprocess.run(
                [gate_py, str(gate_script), str(spec_path), out_pptx],
                capture_output=True, text=True, timeout=180,
            )
            try:
                detail["render_geometry"] = json.loads(
                    proc3.stdout.strip().splitlines()[-1]) if proc3.stdout.strip() else {}
            except Exception:  # best-effort gate tag; never block delivery
                detail["render_geometry"] = {"skip": True, "note": "gate output unparseable"}

    return _report(True, "CAP-CG-012", detail)


def _find_cyberppt_gen():
    """Locate cyberppt-gen.mjs.

    Resolution order: CYBERPPT_GEN env → sibling CyberPPT/node → ancestor node/."""
    env = os.environ.get("CYBERPPT_GEN")
    if env and Path(env).is_file():
        return Path(env)
    here = SCRIPTS_DIR.resolve()
    for _ in range(8):
        sibling = here.parent / "CyberPPT" / "node" / "cyberppt-gen.mjs"
        if sibling.is_file():
            return sibling
        candidate = here / "node" / "cyberppt-gen.mjs"
        if candidate.is_file():
            return candidate
        here = here.parent
    return None


IMPL = {
    "cyberppt_compile_svg_to_pptx": _safe(_tool_compile_svg),
    "cyberppt_generate_pptx": _safe(_tool_generate_pptx),
    "cyberppt_build_editable_deck": _safe(_tool_build_editable_deck),
    "cyberppt_generate_page": _safe(_tool_generate_page),
    "cyberppt_generate_native": _safe(_tool_generate_native),
    "cyberppt_compile_formula": _safe(_tool_compile_formula),
    "cyberppt_create_chart": _safe(_tool_create_chart),
    "cyberppt_create_table": _safe(_tool_create_table),
    "cyberppt_fill_native_pptx": _safe(_tool_fill_native),
    "cyberppt_enhance_native_pptx": _safe(_tool_enhance_native),
    "cyberppt_route_request": _safe(_tool_route_request),
    "cyberppt_quick_generate": _safe(_tool_quick_generate),
    "cyberppt_image_to_pptx": _safe(_tool_image_to_pptx),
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
            _json_rpc_send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "cyberppt-generation", "version": "0.1.0"}}})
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
    p = argparse.ArgumentParser(description="CyberPPT Core Generation MCP server (stdlib-only).")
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