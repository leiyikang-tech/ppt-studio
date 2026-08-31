"""SVG → native editable PPTX shapes compiler.

Turns a diagram / infographic SVG into PowerPoint *editable* shapes:
every rect/circle/line/path becomes a selectable native shape, and every
<text> becomes an editable text run — NOT a rasterized picture.

This is the piece that honors CyberPPT's dual hard gate: the deck must be
editable, not a PNG sticker on a white field.

Coordi­nates: SVG px → EMU at a caller-provided scale (1 px = scale EMU).
Canvas stays 16:9 (13.333 x 7.5 in).
"""

from __future__ import annotations

import importlib.util
import json
import re
import zipfile
from pathlib import Path

from pptx_media import _MASTER, _LAYOUT, _THEME, EMU  # reuse OOXML skeleton


def normalize_svg(svg: str) -> str:
    """Strip XML declaration / comments / leading whitespace so an SVG can be
    detected by startswith('<svg') and parsed reliably."""
    s = svg.strip()
    s = re.sub(r"<\?xml[^>]*\?>", "", s).strip()
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S).strip()
    return s


SCRIPTS_DIR = Path(__file__).resolve().parent


# --------------------------------------------------------------------------
# text / fill helpers
# --------------------------------------------------------------------------

def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _color(attr: str | None, dflt: str = "1D4ED8") -> str:
    if not attr:
        return dflt
    m = re.search(r"#([0-9a-fA-F]{6})", attr)
    return m.group(1).upper() if m else dflt


def _fill_xml(fill: str, opacity: float | None = None) -> str:
    alpha = f'<a:alpha val="{int(opacity * 100000)}"/>' if opacity is not None and opacity < 1 else ""
    return f'<a:solidFill><a:srgbClr val="{_color(fill)}">{alpha}</a:srgbClr></a:solidFill>'


def _ln_xml(stroke: str | None, sw: float | None) -> str:
    if not stroke:
        return ""
    w = int(float(sw) * 12700) if sw else 12700
    return (
        f'<a:ln w="{w}" cap="flat" cmpd="sng" algn="ctr">'
        f'<a:solidFill><a:srgbClr val="{_color(stroke)}"/></a:solidFill>'
        f'<a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>'
    )


def _tx_body(runs: list[tuple[str, str, bool, int]]) -> str:
    paras = []
    for text, col, bold, sz in runs:
        rpr = f'<a:rPr lang="zh-CN" sz="{sz * 100}" b="{1 if bold else 0}" dirty="0"><a:solidFill><a:srgbClr val="{col}"/></a:solidFill></a:rPr>'
        paras.append(f'<a:p><a:r>{rpr}<a:t>{_esc(text)}</a:t></a:r></a:p>')
    return "<a:bodyPr/><a:lstStyle/>" + "".join(paras)


def _sp_open(sid: int, name: str, x: float, y: float, w: float, h: float) -> str:
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
        f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{int(x)}" y="{int(y)}"/><a:ext cx="{int(w)}" cy="{int(h)}"/></a:xfrm>'
    )


def _sp_close() -> str:
    return "</p:sp>"


# --------------------------------------------------------------------------
# per-element compilers
# --------------------------------------------------------------------------

def _rect_sp(sid: int, x: float, y: float, w: float, h: float, fill: str | None,
             stroke: str | None, sw: float | None, rx: float | None,
             opacity: float | None = None) -> str:
    geom = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>' if not rx else (
        '<a:prstGeom prst="roundRect"><a:avLst>'
        f'<a:gd name="adj" fmla="val {int(rx * 100000)}"/></a:avLst></a:prstGeom>'
    )
    return (
        _sp_open(sid, f"rect{sid}", x, y, w, h)
        + _fill_xml(fill or "#FFFFFF", opacity) + _ln_xml(stroke, sw) + geom + "</p:spPr>"
        + f'<p:txBody>{_tx_body([])}</p:txBody>'
        + _sp_close()
    )


def _ellipse_sp(sid: int, cx: float, cy: float, rx: float, ry: float, fill: str | None,
                stroke: str | None, sw: float | None, opacity: float | None = None) -> str:
    x, y = cx - rx, cy - ry
    return (
        _sp_open(sid, f"ellipse{sid}", x, y, 2 * rx, 2 * ry)
        + _fill_xml(fill or "#FFFFFF", opacity) + _ln_xml(stroke, sw)
        + '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom></p:spPr>'
        + f'<p:txBody>{_tx_body([])}</p:txBody>'
        + _sp_close()
    )


def _line_sp(sid: int, x1: float, y1: float, x2: float, y2: float, stroke: str, sw: float) -> str:
    cust = (
        '<a:custGeom xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
        '<a:rect l="0" t="0" r="100000" b="100000"/><a:pathLst><a:path w="100000" h="100000">'
        f'<a:moveTo><a:pt x="0" y="0"/></a:moveTo><a:lnTo><a:pt x="100000" y="100000"/></a:lnTo>'
        '</a:path></a:pathLst></a:custGeom>'
    )
    w = abs(x2 - x1) or 1
    h = abs(y2 - y1) or 1
    x, y = min(x1, x2), min(y1, y2)
    return (
        _sp_open(sid, f"line{sid}", x, y, w, h)
        + _ln_xml(stroke, sw) + cust + "</p:spPr>"
        + f'<p:txBody>{_tx_body([])}</p:txBody>'
        + _sp_close()
    )


def _path_sp(sid: int, d: str, fill: str | None, stroke: str | None, sw: float | None,
             scale: float, opacity: float | None = None) -> str:
    bridge = importlib.util.spec_from_file_location("svg_bridge", SCRIPTS_DIR / "svg_drawingml_bridge.py")
    mod = importlib.util.module_from_spec(bridge)
    import sys
    sys.modules["svg_bridge"] = mod
    bridge.loader.exec_module(mod)
    cust, unsupported = mod.compile_path(d, scale=scale)
    if unsupported:
        return ""
    return (
        _sp_open(sid, f"path{sid}", 0, 0, 2160000, 2160000)
        + _fill_xml(fill or "#94A3B8", opacity) + _ln_xml(stroke, sw)
        + cust + "</p:spPr>"
        + f'<p:txBody>{_tx_body([])}</p:txBody>'
        + _sp_close()
    )


def _polygon_sp(sid: int, pts: list[tuple[float, float]], fill: str | None,
                stroke: str | None, sw: float | None, scale: float,
                opacity: float | None = None) -> str:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    w, h = (xmax - xmin) or 1, (ymax - ymin) or 1
    segs = []
    for i, (px, py) in enumerate(pts):
        nx = int((px - xmin) / w * 100000)
        ny = int((py - ymin) / h * 100000)
        tag = "moveTo" if i == 0 else "lnTo"
        segs.append(f'<a:{tag}><a:pt x="{nx}" y="{ny}"/></a:{tag}>')
    cust = (
        '<a:custGeom xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
        f'<a:rect l="0" t="0" r="100000" b="100000"/><a:pathLst><a:path w="100000" h="100000">'
        + "".join(segs) + '<a:close/></a:path></a:pathLst></a:custGeom>'
    )
    return (
        _sp_open(sid, f"polygon{sid}", xmin * scale, ymin * scale, w * scale, h * scale)
        + _fill_xml(fill or "#94A3B8", opacity) + _ln_xml(stroke, sw)
        + cust + "</p:spPr>"
        + f'<p:txBody>{_tx_body([])}</p:txBody>'
        + _sp_close()
    )


def _text_sp(sid: int, x: float, y: float, font_size: float, fill: str | None,
             bold: bool, anchor: str, text: str) -> str:
    anchor_val = {"middle": 0.5, "end": 1.0}.get(anchor, 0.0)
    if text.startswith("\\u") or "\\u" in text:
        text = text.encode("utf-8").decode("unicode_escape")
    pt = int(font_size) if font_size else 18
    approx_w = max(len(text) * pt * 0.55, 30)
    txt_x = x - approx_w * anchor_val
    return (
        _sp_open(sid, f"text{sid}", txt_x, y - pt, approx_w, pt * 2)
        + '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        + f'<p:txBody>{_tx_body([(text, _color(fill, "0F172A"), bold, pt)])}</p:txBody>'
        + _sp_close()
    )


# --------------------------------------------------------------------------
# SVG walker
# --------------------------------------------------------------------------

_CSSVAR_RE = re.compile(r"var\((--[a-zA-Z0-9_-]+)\)")


def _resolve_css_vars(attrval: str, css_vars: dict[str, str]) -> str:
    def _sub(m: re.Match[str]) -> str:
        return css_vars.get(m.group(1), "#94A3B8")
    return _CSSVAR_RE.sub(_sub, attrval)


def extract_css_vars(html: str) -> dict[str, str]:
    """从 HTML <style> 里收集 --name: #hex 变量，供 var() 颜色还原。"""
    out = {}
    for m in re.finditer(r"--([a-zA-Z0-9_-]+):\s*(#[0-9a-fA-F]{3,8})\b", html):
        out[f"--{m.group(1)}"] = m.group(2)
    return out


def compile_svg_to_shapes(svg: str, scale: float = 12700, css_vars: dict[str, str] | None = None) -> list[str]:
    css_vars = css_vars or {}
    shapes = []
    sid = 2
    tokens = re.findall(
        r"<(rect|circle|ellipse|line|text|path|polygon|polyline)((?:\s+[a-zA-Z0-9:_-]+=\"[^\"]*\")*)\s*(?:/>|>([^<]*)</\1>)",
        svg,
    )
    if not tokens:
        tokens = [(t, a, "") for t, a in re.findall(
            r"<(rect|circle|ellipse|line|text|path|polygon|polyline)\s+([^>]*?)/?>", svg)]
    attr_re = re.compile(r"([a-zA-Z0-9:_-]+)=\"([^\"]*)\"")

    def _op(attrs: dict[str, str]) -> float | None:
        o = attrs.get("opacity") or attrs.get("fill-opacity")
        return float(o) if o else None

    def _fill(attrs: dict[str, str]) -> str | None:
        f = attrs.get("fill")
        return _resolve_css_vars(f, css_vars) if f else None

    for tag, attrstr, inner in tokens:
        attrs = {k: v for k, v in attr_re.findall(attrstr)}
        if tag == "rect":
            x, y = float(attrs.get("x", 0)), float(attrs.get("y", 0))
            w, h = float(attrs.get("width", 0)), float(attrs.get("height", 0))
            sw = float(attrs["stroke-width"]) if attrs.get("stroke-width") else None
            rx = float(attrs["rx"]) if attrs.get("rx") else None
            sp = _rect_sp(sid, x * scale, y * scale, w * scale, h * scale,
                          _fill(attrs), _resolve_css_vars(attrs.get("stroke", ""), css_vars) or None,
                          sw, rx, _op(attrs))
            shapes.append(sp)
            sid += 1
        elif tag in ("circle", "ellipse"):
            cx, cy = float(attrs.get("cx", 0)), float(attrs.get("cy", 0))
            if tag == "circle":
                rx = ry = float(attrs.get("r", 0))
            else:
                rx, ry = float(attrs.get("rx", 0)), float(attrs.get("ry", 0))
            sw = float(attrs["stroke-width"]) if attrs.get("stroke-width") else None
            sp = _ellipse_sp(sid, cx * scale, cy * scale, rx * scale, ry * scale,
                             _fill(attrs), _resolve_css_vars(attrs.get("stroke", ""), css_vars) or None,
                             sw, _op(attrs))
            shapes.append(sp)
            sid += 1
        elif tag == "line":
            x1, y1 = float(attrs.get("x1", 0)), float(attrs.get("y1", 0))
            x2, y2 = float(attrs.get("x2", 0)), float(attrs.get("y2", 0))
            sw = float(attrs.get("stroke-width", 2))
            sp = _line_sp(sid, x1 * scale, y1 * scale, x2 * scale, y2 * scale,
                          _resolve_css_vars(attrs.get("stroke", "334155"), css_vars), sw)
            shapes.append(sp)
            sid += 1
        elif tag in ("path", "polygon", "polyline"):
            if tag == "path":
                d = attrs.get("d", "")
                sp = _path_sp(sid, d, _fill(attrs),
                              _resolve_css_vars(attrs.get("stroke", ""), css_vars) or None,
                              float(attrs["stroke-width"]) if attrs.get("stroke-width") else None,
                              1, _op(attrs))
            else:
                pts = []
                for px, py in re.findall(r"([-\d.e]+)[,\s]+([-\d.e]+)", attrs.get("points", "")):
                    pts.append((float(px), float(py)))
                if len(pts) < 3:
                    continue
                sp = _polygon_sp(sid, pts, _fill(attrs),
                                 _resolve_css_vars(attrs.get("stroke", ""), css_vars) or None,
                                 float(attrs["stroke-width"]) if attrs.get("stroke-width") else None,
                                 scale, _op(attrs))
            if sp:
                shapes.append(sp)
                sid += 1
        elif tag == "text":
            font_size = float(attrs.get("font-size", 18))
            bold = "bold" in (attrs.get("font-weight", "") + " " + attrs.get("font", "")).lower()
            fill = attrs.get("fill")
            anchor = attrs.get("text-anchor", "start")
            text = inner.strip() if inner else ""
            sp = _text_sp(sid, float(attrs.get("x", 0)) * scale, float(attrs.get("y", 0)) * scale,
                          font_size, _resolve_css_vars(fill, css_vars) if fill else None, bold, anchor, text)
            shapes.append(sp)
            sid += 1
    return shapes


def embed_editable_svg(svg: str, x_in: float = 0.0, y_in: float = 0.0,
                       w_in: float = 6.0, h_in: float = 4.0) -> list[str]:
    """Compile an SVG into editable shapes positioned inside a box (inches).

    Scales the SVG's own px grid so it fits the target w_in x h_in box,
    offsets every shape by (x_in, y_in) inches, and returns editable `p:sp`
    XML (rect/prstGeom/custGeom + editable text runs) — never r:picture.
    """
    EMU = 914400
    wm = re.search(r'width="(\d+)"', svg)
    hm = re.search(r'height="(\d+)"', svg)
    sw, sh = int(wm.group(1)) if wm else 1920, int(hm.group(1)) if hm else 1080
    scale = (w_in * EMU) / sw
    raw = compile_svg_to_shapes(svg, scale=scale)
    dx, dy = int(x_in * EMU), int(y_in * EMU)
    moved = []
    for sp in raw:
        m = re.search(r'<a:off x="(\d+)" y="(\d+)"/>', sp)
        if m:
            npx = int(m.group(1)) + dx
            npy = int(m.group(2)) + dy
            sp = sp.replace(f'x="{m.group(1)}" y="{m.group(2)}"', f'x="{npx}" y="{npy}"', 1)
        moved.append(sp)
    return moved


# --------------------------------------------------------------------------
# deck assembly (editable, no pictures)
# --------------------------------------------------------------------------

_W = 12192000
_H = 6858000


def build_editable_deck(slides: list[dict], out_path: str) -> dict:
    """Assemble an editable PPTX from slide specs.

    Each slide: {"shapes": [list of p:sp XML], "canvas_w_px", "canvas_h_px"}.
    Coordinates are scaled so the SVG px grid maps onto the 16:9 canvas.
    """
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = len(slides)
    sld_ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i+1}"/>' for i in range(1, n + 1))
    pres_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
        + "".join(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>' for i in range(1, n + 1))
        + "</Relationships>"
    )
    pres = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f"<p:sldIdLst>{sld_ids}</p:sldIdLst>"
        f'<p:sldSz cx="{_W}" cy="{_H}"/><p:notesSz cx="9144000" cy="6858000"/>'
        "</p:presentation>"
    )
    master_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        "</Relationships>"
    )
    layout_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
        "</Relationships>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        "</Relationships>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        + "".join(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(1, n + 1))
        + '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        + '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        + '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        + "</Types>"
    )
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("ppt/presentation.xml", pres)
        z.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        z.writestr("ppt/slideMasters/slideMaster1.xml", _MASTER)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", master_rels)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", _LAYOUT)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", layout_rels)
        z.writestr("ppt/theme/theme1.xml", _THEME)
        for i, slide in enumerate(slides, start=1):
            shapes = slide.get("shapes", [])
            tree = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
                '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
                '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                + "".join(shapes)
                + "</p:spTree></p:cSld></p:sld>"
            )
            z.writestr(f"ppt/slides/slide{i}.xml", tree)
            z.writestr(
                f"ppt/slides/_rels/slide{i}.xml.rels",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                "</Relationships>",
            )
    return {"out": str(out), "slides": n, "shapes": sum(len(s.get("shapes", [])) for s in slides)}


def build_editable_from_svg_files(svg_specs: list[dict], out_path: str) -> dict:
    """Build an editable deck directly from SVG files / strings.

    svg_specs entries: {"svg": content-string OR "file": path, "scale": emu/px}.
    """
    slides = []
    for spec in svg_specs:
        if "file" in spec:
            content = Path(spec["file"]).read_text(encoding="utf-8")
        else:
            content = spec["svg"]
        scale = spec.get("scale", 12700)
        shapes = compile_svg_to_shapes(content, scale)
        slides.append({"shapes": shapes})
    return build_editable_deck(slides, out_path)


def build_editable_from_json(spec_json: str, out_path: str) -> dict:
    return build_editable_deck(json.loads(spec_json), out_path)