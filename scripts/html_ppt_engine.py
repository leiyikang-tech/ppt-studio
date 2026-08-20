"""html-ppt → editable PPTX engine.

Bridges the open-design ``html-ppt`` template system (36 themes x 15 full
decks x 31 single-page layouts, MIT) into deterministic, native, EDITED
PPTX shapes — never rasterized pictures, honoring ppt-studio's dual hard
gate (editable + visual fidelity).

Pipeline (two-stage, no third-party deps at module top level):

    theme CSS tokens -->  dict            (load_theme)
    deck HTML         -->  slide blocks   (parse_deck: html.parser.HTMLParser)
    slide blocks      -->  native p:sp    (slide_to_shapes: theme-aware OOXML)
    slides            -->  .pptx          (build_deck: reuse svg_pptx_editable)

The theme token file and the layout primitives (base.css ``.card``/``.metric``/
``.pill``/``.kicker`` etc.) define a small, closed set of semantic block types
that map cleanly to PowerPoint AutoShapes.  Unsupported exotic blocks (canvas
FX, WebGL hero, code highlighting) are skipped gracefully and reported so the
caller knows what was approximated.

This module is stdlib-only at the top level.  The MCP server (mcp_htmlppt.py)
imports it through the flat-`scripts` convention used across the project.
"""

from __future__ import annotations

import zipfile
import re
import importlib.util
from html.parser import HTMLParser
from pathlib import Path
from pprint import pformat

from pptx_media import EMU

# ---------------------------------------------------------------------------
# canvas geometry (16:9, 13.333 x 7.5 in) — EMU
# ---------------------------------------------------------------------------
_CANVAS_W = 12192000
_CANVAS_H = 6858000
_PAD_X_IN = 1.05      # left/right padding (inches)
_PAD_Y_TOP_IN = 0.9   # top padding (inches)
_PAD_Y_BOT_IN = 0.8   # bottom padding (inches)

# theme token -> OOXML srgbClr fallback when a token is missing / malformed
_DEFAULT_TOKENS: dict[str, str] = {
    "bg": "FFFFFF",
    "bg-soft": "F7F7F8",
    "surface": "FFFFFF",
    "surface-2": "F2F2F4",
    "text-1": "111216",
    "text-2": "55596A",
    "text-3": "8A8F9E",
    "accent": "3B6CFF",
    "accent-2": "7A5CFF",
    "accent-3": "FF5C8A",
    "good": "1AAF6C",
    "warn": "F5A524",
    "bad": "E0445A",
}

_SCRIPTS_DIR = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# theme / CSS token parsing
# ---------------------------------------------------------------------------

def _hex6(value: str) -> str | None:
    """Extract 'RRGGBB' from any token value form (returns uppercase or None)."""
    m = re.search(r"#([0-9a-fA-F]{6})", value)
    if not m:
        return None
    return m.group(1).upper()


def _gradient_colors(value: str, max_colors: int = 8) -> list[str]:
    """Return up to `max_colors` hexadecimal colors found in a gradient frame."""
    if "gradient" not in value.lower() and value.lstrip().startswith("linear-gradient") is False \
            and "linear-gradient" not in value:
        return []
    return [_hex6(c) for c in re.findall(r"#[0-9a-fA-F]{6}", value) if _hex6(c)][:max_colors]


def load_theme(css_text: str | None = None, css_path: str | None = None) -> dict:
    """Parse an html-ppt theme CSS file into a token dict.

    Accepts either raw CSS text or a path.  Returns a flat dict keyed by
    semantic token names (bg, surface, text-1, accent, ...) with uppercase
    hex values (no '#'); gradient tokens are exposed as ``grad``/``grad_soft``
    tuples of two hex colors.  Missing tokens fall back to _DEFAULT_TOKENS.
    """
    if css_path is not None:
        css_text = Path(css_path).read_text(encoding="utf-8")
    if css_text is None:
        css_text = ""

    tokens: dict[str, str] = {}

    # Grab all --name:value; declarations, including inline in :root {}
    for m in re.finditer(r"--([a-zA-Z0-9_-]+)\s*:\s*([^;]+);", css_text):
        name, value = m.group(1).strip(), m.group(2).strip()
        tokens[name] = value

    out = dict(_DEFAULT_TOKENS)
    # resolve plain hex tokens
    for name, value in tokens.items():
        if name in ("grad", "grad-soft"):
            continue
        h = _hex6(value)
        if h:
            out[name] = h

    # gradient token colors (N-color gradients supported)
    for name in ("grad", "grad-soft"):
        if name in tokens:
            colors = _gradient_colors(tokens[name])
            if len(colors) >= 2:
                out[name] = colors
            display = _gradient_colors(tokens[name])
            if display:
                out[f"{name.replace('-', '_')}"] = display
    return out


def _color_to_hex(tokens: dict, key: str) -> str:
    """Return a 6-hex string (no '#') for a token key, applying fallbacks."""
    v = tokens.get(key, _DEFAULT_TOKENS.get(key, "000000"))
    if isinstance(v, list):
        v = v[0] if v else "000000"
    return str(v).lstrip("#").upper()


# ---------------------------------------------------------------------------
# HTML semantic parsing (stdlib html.parser)
# ---------------------------------------------------------------------------

# block classes that carry text we want to emit as native shapes; the
# ordering in _TEXT_CLASSES represents priority when nested.
_BLOCK_PROPS = {
    "kicker": {"kind": "kicker", "color": "accent", "size": 15},
    "eyebrow": {"kind": "kicker", "color": "text-3", "size": 14},
    "num-tag": {"kind": "kicker", "color": "accent", "size": 16},
    "h1": {"kind": "title", "size": 56},
    "title": {"kind": "title", "size": 56},
    "h2": {"kind": "title", "size": 46},
    "h3": {"kind": "title", "size": 34},
    "h4": {"kind": "card_title", "size": 22},
    "lede": {"kind": "lede", "color": "text-2", "size": 22},
    "dim": {"kind": "body", "color": "text-2", "size": 17},
    "dim2": {"kind": "body", "color": "text-3", "size": 15},
    "mega": {"kind": "mega", "color": "accent", "size": 110},
    "mega-sub": {"kind": "body", "color": "text-2", "size": 20},
    "n": {"kind": "metric_n", "color": "accent", "size": 60},
    "l": {"kind": "metric_l", "color": "text-2", "size": 17},
    "card": {"kind": "card_wrap"},
    "metric": {"kind": "metric_wrap"},
}


class _DeckParser(HTMLParser):
    """Extract slide blocks from an html-ppt deck.

    Walks top-level ``section.slide`` elements; for each, collects text
    blocks keyed by semantic class (kicker, title, lede, body text) plus
    card/metric/pill containers.  Text is deduplicated; whitespace collapsed.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.slides: list[dict] = []

        self._cur_slide: dict | None = None
        self._emit_stack: list[dict] = []
        self._card_stack: list[dict] = []      # open .card buckets (title/body)

    # -- helpers ----------------------------------------------------------
    def _classes(self, attrs) -> set[str]:
        for k, v in attrs:
            if k == "class":
                return set(v.split())
        return set()

    def _has(self, cls_specs: list[str]) -> bool:
        if not self._emit_stack:
            return False
        return any(cs in self._emit_stack[-1]["classes"] for cs in cls_specs)

    # -- HTMLParser callbacks ---------------------------------------------
    def handle_starttag(self, tag: str, attrs) -> None:
        classes = self._classes(attrs)
        # slide boundary
        if tag == "section" and ("slide" in classes):
            self._cur_slide = {
                "title": "",
                "kicker": "",
                "blocks": [],      # flat list of {kind, text, size}
                "cards": [],
                "metrics": [],
                "pills": [],
                "center": "center" in classes,
            }
            for k, v in attrs:
                if k == "data-title" and not self._cur_slide["title"]:
                    self._cur_slide["title"] = v
            if self._cur_slide is not None:
                self.slides.append(self._cur_slide)
            self._emit_stack.append({
                "tag": tag, "classes": classes, "text": "",
                "kind": "slide", "size": None, "color": None,
            })
            return

        if self._cur_slide is None:
            return

        # determine role of this node
        kind = None
        wrapping = False
        for node in self._emit_stack:
            k = node["kind"]
            if k and (k.endswith("_wrap") or k in ("card_body", "metric_body")):
                wrapping = True
                break

        if any(c == "card" or c.startswith("card-") or c == "team-card" for c in classes):
            kind = "card_wrap" if not wrapping else "card_body"
        elif "metric" in classes:
            kind = "metric_wrap"
        elif "pill" in classes:
            kind = "pill"

        for cls in _BLOCK_PROPS:
            if cls in classes:
                kind = _BLOCK_PROPS[cls]["kind"]
                break

        tag_kinds = {"h1": "title", "h2": "title", "h3": "subtitle", "h4": "card_title"}
        if kind in (None, "card_body") and tag in tag_kinds:
            kind = tag_kinds[tag]

        if "grid" in classes:
            kind = None  # grids are layout wrappers, not content

        # maintain the open-card stack
        if kind == "card_wrap":
            self._card_stack.append({"title": "", "body": "", "accent": False})
        elif kind == "metric_wrap":
            self._card_stack.append({"metric": True, "value": "", "label": ""})

        self._emit_stack.append({
            "tag": tag,
            "classes": classes,
            "text": "",
            "kind": kind,
            "size": (_BLOCK_PROPS.get(cls, {}).get("size") for cls in classes if cls in _BLOCK_PROPS),
            "color": next((_BLOCK_PROPS[cls]["color"] for cls in classes if cls in _BLOCK_PROPS and "color" in _BLOCK_PROPS[cls]), None),
        })

    def handle_endtag(self, tag: str) -> None:
        if not self._emit_stack:
            return
        node = self._emit_stack.pop()
        text = " ".join(node["text"].split())

        # closing a slide wrapper
        if node["kind"] == "slide" and node["tag"] == "section":
            if self._cur_slide is not None:
                self._cur_slide["kicker"] = self._cur_slide.get("kicker") or next(
                    (b["text"] for b in self._cur_slide["blocks"] if b["kind"] == "kicker"), "")
            self._cur_slide = None
            return

        if self._cur_slide is None:
            if text and node["tag"] in ("span", "em", "strong", "b", "a") and self._emit_stack:
                self._emit_stack[-1]["text"] += " " + text
            return

        k = node["kind"]
        slide = self._cur_slide

        # close a card/metric wrapper: flush its bucket into the slide
        if k == "card_wrap":
            bucket = self._card_stack.pop() if self._card_stack else None
            if bucket and (bucket.get("title") or bucket.get("body")):
                slide.setdefault("cards", []).append(
                    {"title": bucket.get("title", ""), "body": bucket.get("body", ""),
                     "accent": bucket.get("accent", False)})
            return
        if k == "metric_wrap":
            bucket = self._card_stack.pop() if self._card_stack else None
            if bucket and bucket.get("value"):
                slide.setdefault("metrics", []).append(
                    {"value": bucket["value"], "label": bucket.get("label", ""), "accent": bucket.get("accent", True)})
            return

        if not text:
            return

        # route text: inside a card? -> card bucket; metric n/l? -> metric bucket
        card_ctx = self._card_stack[-1] if self._card_stack else None

        if k == "pill":
            slide.setdefault("pills", []).append({"text": text, "accent": "pill-accent" in node["classes"]})
            return

        if k in ("metric_n", "metric_l") and card_ctx and card_ctx.get("metric"):
            if k == "metric_n":
                card_ctx["value"] = text
            elif k == "metric_l":
                card_ctx["label"] = text
            return

        if card_ctx and not card_ctx.get("metric"):
            if k == "card_title":
                card_ctx["title"] = (card_ctx["title"] + " " + text).strip()
            elif k in ("body", "lede", "dim", "dim2", "card_body"):
                card_ctx["body"] = (card_ctx["body"] + " " + text).strip()
            return

        # nested emphasis propagated into the parent open block
        if text and node["tag"] in ("span", "em", "strong", "b", "a") and self._emit_stack:
            self._emit_stack[-1]["text"] += " " + text
            return

        # standard text block (skip pure wrappers with no role)
        if k is None or k in ("slide", "card_wrap", "metric_wrap", "card_body"):
            return
        slide.setdefault("blocks", []).append({"kind": k, "text": text})
        if k == "title" and not slide["title"]:
            slide["title"] = text

    def handle_data(self, data: str) -> None:
        if not self._emit_stack:
            return
        self._emit_stack[-1]["text"] += data

    def handle_startendtag(self, tag: str, attrs) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)


def parse_deck(html_text: str) -> list[dict]:
    """Parse html-ppt deck HTML into a list of slide dicts.

    Each slide: {title, kicker, center, blocks[], cards[], metrics[], pills[]}
    """
    p = _DeckParser()
    p.feed(html_text)
    return p.slides


# ---------------------------------------------------------------------------
# native OOXML shape builders (theme-aware)
# ---------------------------------------------------------------------------

def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _text_run(text: str, color: str, size_pt: int, bold: bool = False) -> str:
    rpr = (f'<a:rPr lang="zh-CN" sz="{size_pt * 100}" b="{1 if bold else 0}" dirty="0">'
           f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr>')
    return f'<a:p><a:pPr algn="l"/><a:r>{rpr}<a:t>{_esc(text)}</a:t></a:r></a:p>'


def _shape(sid: int, name: str, x: int, y: int, w: int, h: int,
           *, fill: str | None = None, ln_color: str | None = None, ln_w: int = 12700,
           text_xml: str = "", round_r: float = 0.0, prst: str = "rect") -> str:
    """Build a native p:sp (AutoShape) at EMU coords."""
    geom = f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>'
    if prst == "roundRect" and round_r > 0:
        geom = (f'<a:prstGeom prst="roundRect"><a:avLst>'
                f'<a:gd name="adj" fmla="val {int(round_r * 100000)}"/></a:avLst></a:prstGeom>')
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else '<a:noFill/>'
    ln_xml = ""
    if ln_color:
        ln_xml = (f'<a:ln w="{ln_w}" cap="flat" cmpd="sng" algn="ctr">'
                  f'<a:solidFill><a:srgbClr val="{ln_color}"/></a:solidFill>'
                  f'<a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>')
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
        f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{int(x)}" y="{int(y)}"/><a:ext cx="{int(w)}" cy="{int(h)}"/></a:xfrm>'
        f'{fill_xml}{ln_xml}{geom}</p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="91440" tIns="45720" rIns="91440" bIns="45720" anchor="t"/>'
        f'<a:lstStyle/>{text_xml}</p:txBody></p:sp>'
    )


def _text_shape(sid: int, name: str, x_in: float, y_in: float, w_in: float, h_in: float,
                text: str, color: str, size_pt: int, bold: bool = False,
                anchor: str = "t", align: str = "l") -> str:
    """A dedicated text box shape positioned in inches, with a single run."""
    rpr = (f'<a:rPr lang="zh-CN" sz="{size_pt * 100}" b="{1 if bold else 0}" dirty="0">'
           f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr>')
    algn_map = {"l": "l", "c": "ctr", "r": "r"}
    anchor_map = {"t": "t", "m": "ctr", "b": "b"}
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
        f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{int(x_in * EMU)}" y="{int(y_in * EMU)}"/>'
        f'<a:ext cx="{int(w_in * EMU)}" cy="{int(h_in * EMU)}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        f'<a:solidFill><a:srgbClr val="{_DEFAULT_TOKENS["surface"]}"/></a:solidFill>'
        f'</p:spPr><p:txBody><a:bodyPr anchor="{anchor_map[anchor]}" lIns="0" tIns="0" rIns="0" bIns="0"/>'
        f'<a:lstStyle/><a:p><a:pPr algn="{algn_map[align]}"/><a:r>{rpr}<a:t>{_esc(text)}</a:t></a:r></a:p></p:txBody></p:sp>'
    )


def _gradient_fill(grad_colors: list[str], angle_deg: float = 135.0) -> str:
    """Build an <a:gradFill> from N hex colors (>=1), ang in degrees (SVG-135 → DrawingML 90-axis)."""
    if not grad_colors or len(grad_colors) < 1:
        return ""
    rgbs = [c.lstrip("#").upper() for c in grad_colors if c]
    if len(rgbs) == 1:
        rgbs = [rgbs[0], rgbs[0]]
    # DrawingML angle: 0 = right, convention 5400000 = down-left diag for 45deg.
    # Map a CSS 135deg (up-right) onto a nice diagonal: use 5400000 (~90°).
    n = len(rgbs)
    stops = "".join(
        f'<a:gs pos="{round(i * 100000 / (n - 1))}"><a:srgbClr val="{rgbs[i]}"/></a:gs>'
        for i in range(n)
    )
    return (
        '<a:gradFill rotWithShape="1"><a:gsLst>'
        f'{stops}'
        '</a:gsLst>'
        f'<a:lin ang="5400000" scaled="1"/></a:gradFill>'
    )


def _rounded_rect(sid: int, name: str, x_in: float, y_in: float, w_in: float, h_in: float,
                  *, fill: str | None = None, ln_color: str | None = None,
                  radius_in: float = 0.18, grad: list[str] | None = None,
                  text_xml: str = "") -> str:
    """A rounded-rect AutoShape, the workhorse for cards / metric chips / buttons."""
    geom_r = round(radius_in / 0.18)  # approx adj fraction, keep sane
    adj = int(max(0.0, min(0.5, radius_in / max(w_in, 0.1))) * 100000)
    fill_xml = ""
    if grad:
        fill_xml = f"<a:gradFill rotWithShape='1'>{''.join(grad)}</a:gradFill>"
    elif fill:
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
    else:
        fill_xml = "<a:noFill/>"
    ln_xml = ""
    if ln_color:
        ln_xml = (f'<a:ln w="9525" cap="flat" cmpd="sng" algn="ctr">'
                  f'<a:solidFill><a:srgbClr val="{ln_color}"/></a:solidFill>'
                  f'<a:prstDash val="solid"/><a:miter lim="800000"/></a:ln>')
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/>'
        f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{int(x_in * EMU)}" y="{int(y_in * EMU)}"/>'
        f'<a:ext cx="{int(w_in * EMU)}" cy="{int(h_in * EMU)}"/></a:xfrm>'
        f'{fill_xml}{ln_xml}'
        f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst></a:prstGeom>'
        f'</p:spPr><p:txBody><a:bodyPr wrap="square" lIns="182880" tIns="91440" rIns="182880" bIns="91440" anchor="t"/>'
        f'<a:lstStyle/>{text_xml}</p:txBody></p:sp>'
    )


# ---------------------------------------------------------------------------
# slide → shapes
# ---------------------------------------------------------------------------

def slide_to_shapes(slide: dict, tokens: dict, sid_start: int = 2) -> tuple[list[str], int]:
    """Convert one parsed slide into a list of native p:sp XML shapes.

    Returns (shapes, next_sid).  Uses theme tokens for colors/backgrounds.
    """
    shapes: list[str] = []
    sid = sid_start
    px, py0 = _PAD_X_IN, _PAD_Y_TOP_IN
    content_w = (_CANVAS_W / EMU) - 2 * px
    bg = _color_to_hex(tokens, "bg")
    bg_soft = _color_to_hex(tokens, "bg-soft")
    surface = _color_to_hex(tokens, "surface")
    surface2 = _color_to_hex(tokens, "surface-2")
    text1 = _color_to_hex(tokens, "text-1")
    text2 = _color_to_hex(tokens, "text-2")
    accent = _color_to_hex(tokens, "accent")
    border = tokens.get("border", "")
    bdr = _hex6(border) or "CCCCCC"

    is_cover = bool(slide.get("center")) or not (
        slide.get("cards") or slide.get("metrics") or slide.get("pills"))

    # ---- background rect ----
    shapes.append(_shape(sid, "bg", 0, 0, _CANVAS_W, _CANVAS_H, fill=bg_soft if is_cover else bg))
    sid += 1

    y = py0
    left = px  # kicker/title/lede column x

    # kicker line
    kicker = (slide.get("kicker") or "").strip()
    if not kicker:
        for b in slide.get("blocks", []):
            if b["kind"] == "kicker" and b["text"]:
                kicker = b["text"]
                break
    if kicker:
        shapes.append(_text_shape(sid, "kicker", left, y, content_w, 0.4,
                                  kicker, _color_to_hex(tokens, "accent"), 15, bold=True))
        sid += 1
        y += 0.5

    # title
    title = (slide.get("title") or "").strip()
    # pick the largest title block (h1 > h2) from blocks if title didn't come from data-title
    title_size = 44
    title_color = text1
    headline = next((b["text"] for b in slide.get("blocks", [])
                     if b["kind"] == "title" and b["text"]), "")
    if headline:
        title = headline
        title_size = next((int(b.get("size") or 44) for b in slide.get("blocks", [])
                           if b["kind"] == "title" and b["text"]), 44)
    if title:
        # split on <br> handled at parse (we collapsed); multi-line via newline
        lines = title.split(" <br> ")[:2]
        shapes.append(_text_shape(sid, "title", left, y, content_w, 1.1,
                                  "\n".join(lines) if len(lines) > 1 else title,
                                  title_color, title_size, bold=True))
        sid += 1
        y += 1.2

    # lede / body paragraphs (flat blocks)
    body_texts = [b["text"] for b in slide.get("blocks", []) if b["kind"] in ("lede", "body", "mega-sub")]
    if body_texts:
        lede = body_texts[0]
        shapes.append(_text_shape(sid, "lede", left, y, content_w, 0.7,
                                  lede, _color_to_hex(tokens, "text-2"), 20))
        sid += 1
        y += 0.8

    # ---- cards grid ----
    metrics = slide.get("metrics", [])
    cards = slide.get("cards", [])
    if cards:
        n = len(cards)
        cols = min(n, 3)
        if n % 3 == 0 and n > 3:
            cols = 3
        elif n > 4 and cols < 4:
            cols = 4 if n % 4 == 0 else cols
        gap = 0.25
        cw = (content_w - gap * (cols - 1)) / cols
        fixed_ch = 2.6 if cols > 1 else 2.2
        rows = (len(cards) + cols - 1) // cols
        avail = (_CANVAS_H / EMU) - y - 0.3
        ch = min(fixed_ch, (avail - gap * (rows - 1)) / rows)
        ch = max(ch, 0.8)
        for i, card in enumerate(cards):
            col = i % cols
            row = i // cols
            cx = px + col * (cw + gap)
            cy = y + row * (ch + gap)
            shapes.append(_rounded_rect(sid, f"card{i + 1}", cx, cy, cw, ch,
                                        fill=surface, ln_color=bdr, radius_in=0.1))
            sid += 1
            body_extra = ""
            if not card.get("body") and metrics and i < len(metrics):
                body_extra = f"{metrics[i].get('value','')} {metrics[i].get('label','')}".strip()
            if card.get("title"):
                shapes.append(_text_shape(sid, f"cardt{i + 1}", cx + 0.2, cy + 0.15, cw - 0.4, 0.5,
                                          card["title"], text1, 19, bold=True))
                sid += 1
            body_text = card.get("body") or body_extra
            if body_text:
                shapes.append(_text_shape(sid, f"cardb{i + 1}", cx + 0.2, cy + 0.65, cw - 0.4, ch - 0.9,
                                          body_text, text2, 14))
                sid += 1
        y += rows * (ch + gap)

    # ---- metrics ----
    if metrics and not slide.get("cards"):
        n = len(metrics)
        cols = min(n, 3)
        gap = 0.4
        cw = (content_w - gap * (cols - 1)) / cols
        rows = (n + cols - 1) // cols
        avail = (_CANVAS_H / EMU) - y - 0.3
        pitch = min(2.2, (avail - gap * (rows - 1)) / rows)
        for i, m in enumerate(metrics):
            col = i % cols
            row = i // cols
            cx = px + col * (cw + gap)
            cy = y + row * pitch
            shapes.append(_text_shape(sid, f"mval{i + 1}", cx, cy, cw, min(1.0, pitch - 0.6),
                                      m.get("value", ""), _color_to_hex(tokens, "accent"), 52, bold=True))
            sid += 1
            if m.get("label"):
                shapes.append(_text_shape(sid, f"mlab{i + 1}", cx, cy + 1.0, cw, 0.6,
                                          m["label"], _color_to_hex(tokens, "text-2"), 15))
                sid += 1
        y += rows * pitch

    # ---- pills (tags) ----
    pills = slide.get("pills", [])
    if pills:
        px_pill = px
        for i, pill in enumerate(pills):
            w_pill = min(2.4, max(0.9, len(pill["text"]) * 0.09 + 0.4))
            shapes.append(_rounded_rect(sid, f"pill{i + 1}", px_pill, y, w_pill, 0.5,
                                        fill=_color_to_hex(tokens, "accent") if pill.get("accent") else surface2,
                                        grad=None,
                                        radius_in=0.25))
            sid += 1
            shapes.append(_text_shape(sid, f"pillt{i + 1}", px_pill + 0.1, y + 0.04, w_pill - 0.2, 0.42,
                                      pill["text"],
                                      "FFFFFF" if pill.get("accent") else text2, 12, bold=pill.get("accent", False),
                                      anchor="m", align="c"))
            sid += 1
            px_pill += w_pill + 0.2
        y += 0.8

    return shapes, sid


# ---------------------------------------------------------------------------
# deck assembly — reuse svg_pptx_editable.build_editable_deck
# ---------------------------------------------------------------------------

def build_deck(html_text: str, theme_text: str | None, out_path: str,
               include_single: bool = False) -> dict:
    """Build an editable PPTX from deck HTML + theme CSS text.

    Returns {"out", "slides", "shapes", "skipped": [...]}.
    """
    tokens = load_theme(theme_text) if theme_text else load_theme("")
    slides = parse_deck(html_text)
    if not slides:
        raise ValueError("no <section class='slide'> found in deck HTML")

    deck_slides: list[dict] = []
    skipped: list[str] = []
    for i, slide in enumerate(slides, start=1):
        try:
            shapes, _ = slide_to_shapes(slide, tokens)
        except Exception as exc:  # noqa: BLE001 — degrade gracefully, report
            skipped.append(f"slide#{i}: {exc}")
            continue
        if not shapes:
            skipped.append(f"slide#{i}: no shapes produced")
            continue
        deck_slides.append({"shapes": shapes})
    if not deck_slides:
        raise ValueError("no slides could be rendered")

    from svg_pptx_editable import build_editable_deck as _assemble
    result = _assemble(deck_slides, out_path)
    result["skipped"] = skipped
    return result


def build_deck_from_files(html_path: str, theme_path: str, out_path: str,
                          include_single: bool = False) -> dict:
    """Build an editable PPTX from html-ppt deck + theme file paths."""
    html_text = Path(html_path).read_text(encoding="utf-8")
    theme_text = Path(theme_path).read_text(encoding="utf-8")
    return build_deck(html_text, theme_text, out_path, include_single=include_single)


# ---------------------------------------------------------------------------
# CLI (also used by MCP server through imports)
# ---------------------------------------------------------------------------

def _main(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(prog="html_ppt_engine", description="html-ppt → editable PPTX")
    sub = p.add_subparsers(dest="command", required=True)
    themes = sub.add_parser("list-themes", help="list bundled theme names")
    themes.add_argument("--themes-dir", default=str(_SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "assets" / "themes"))
    dec = sub.add_parser("license", help="print html-ppt license")
    ld = sub.add_parser("info", help="print bundling info")
    _ = ld
    _ = dec
    out = sub.add_parser("build", help="build editable pptx from html + theme")
    out.add_argument("--html", required=True)
    out.add_argument("--theme", required=True)
    out.add_argument("--out", required=True)
    args = p.parse_args(argv)

    if args.command == "list-themes":
        d = Path(args.themes_dir)
        names = sorted(f.stem for f in d.glob("*.css")) if d.exists() else []
        print("\n".join(names))
        return 0
    if args.command == "info":
        print("html-ppt engine: 36 themes x 15 full decks x 31 single-page layouts (MIT)")
        return 0
    if args.command == "build":
        result = build_deck_from_files(args.html, args.theme, args.out)
        print(f"ok out={result['out']} slides={result['slides']} shapes={result['shapes']} skipped={result.get('skipped', [])}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(_main())