#!/usr/bin/env python3
"""CyberPPT DR Module — Design Rule MCP server (stdlib-only).

Encodes the "landing-page-design" design-system rules from the
ai-design-skills collection (github.com/elayadesign/ai-design-skills) as
deterministic, runnable, testable MCP tools.  This is the concrete wiring of
the "ai-design-skills <-> ppt-studio" complement: ppt-studio provides the
execution/verification layer, ai-design-skills provides the rule set.

Exposes the design-rule capabilities as MCP-compatible tools:

    CAP-DR-001  cyberppt_design_rule_pick_layout    意图 → 落地页/单页布局选择 (A1/A3)
    CAP-DR-002  cyberppt_design_rule_check_visual   对生成 spec 的视觉断言 (B1–B7)
    CAP-DR-003  cyberppt_design_rule_check_content  内容保真闸 (B8 + A5 文案规则)
    CAP-DR-004  cyberppt_design_rule_dump_rulebank  机器可读规则库 (供其它工具消费)
    CAP-DR-005  cyberppt_design_rule_hero_text_gradient 从 Aura 渐变库选 hero 文字渐变端点（仅文字，B4 平底约束）

Contract follows mcp_common: TOOLS dict + _tool_* fns + list-tools / call /
serve.  Every rule value below is a faithful, resolvable encoding of the
source skill's Part B (visual system) so the rule bank never invents ad-hoc
values.

Invocation:
    python3 mcp_designrule.py list-tools
    python3 mcp_designrule.py call  --tool <name> --args '<json>'
    python3 mcp_designrule.py serve
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import mcp_common as common

SCHEMA = "cyberppt.design_rule.v1"

# ---------------------------------------------------------------------------
# Rule banks — faithful encoding of ai-design-skills landing-page-design values
# ---------------------------------------------------------------------------
# B1 Typography: allowed / forbidden families and the Tailwind default type scale.
ALLOWED_FONTS = ("Geist", "Manrope", "Geist Mono", "Poppins")
FORBIDDEN_FONTS = ("Inter", "Roboto", "Arial", "Open Sans", "Helvetica")

# Tailwind default type scale: class -> (size_px, line_height).
TYPE_SCALE: dict[str, tuple[int, int]] = {
    "text-xs": (12, 16), "text-sm": (14, 20), "text-base": (16, 24),
    "text-lg": (18, 28), "text-xl": (20, 28), "text-2xl": (24, 32),
    "text-3xl": (30, 36), "text-4xl": (36, 40), "text-5xl": (48, 48),
    "text-6xl": (60, 60), "text-7xl": (72, 72), "text-8xl": (96, 96),
    "text-9xl": (128, 128),
}

# B2 Spacing tokens: token -> px.
SPACING_TOKENS: dict[str, int] = {
    "Spacing-0": 0, "Spacing-25": 2, "Spacing-50": 4, "Spacing-75": 8,
    "Spacing-100": 12, "Spacing-200": 16, "Spacing-300": 24, "Spacing-400": 32,
    "Spacing-500": 40, "Spacing-600": 48, "Spacing-700": 64, "Spacing-800": 80,
    "Spacing-900": 96,
}
_APPROVED_SPACING_PX = set(SPACING_TOKENS.values())

# B4 Dark-mode background whitelist (exact hex).
DARK_BG_ALLOWED = {"000000", "181818", "1F1F1F", "272727", "313131", "131209"}

# B3 Corner radius — Tailwind radius values (px). Nested rule handled in check.
RADIUS_PX = {0, 2, 4, 6, 8, 12, 16, 20, 24}

ALLOWED_ICON_SETS = ("Phosphor", "Solar", "Iconamoon")
FORBIDDEN_ICON_SETS = ("Material Icons", "Material Symbols")

# B5 Hero text gradient endpoints (only on text, never on background).
HERO_TEXT_GRADIENT = {"dark": ["#FFFFFF", "#9B9B9B"], "light": ["#000000", "#666666"]}
HERO_MAX_WIDTH_PX = 680

# B8 Content realism — AI-cliche stopwords, placeholder brands/names, and
# "round fake number" signals (integer, no organic error-tail).
CLICHE_WORDS = (
    "elevate", "seamless", "unleash", "next gen", "next-gen", "game changer",
    "game-changer", "delve", "tapestry", "in the world of", "learn more",
    "submit", "optimize", "streamline", "effortlessly",
)
PLACEHOLDER_BRANDS = ("acme", "nexus", "smartflow", "lorem ipsum", "loremipsum")
PLACEHOLDER_NAMES = ("john doe", "jane smith", "john smith")
_ROUND_NUM_RE = re.compile(
    r"(?<![\d.])-?"
    r"(?P<pct>\d{1,3})(?!\.\d)\s*%"
    r"|(?<!\d)\$(?:[1-9]\d{1,2})\b(?!\.\d{1,2})"
)

# ---------------------------------------------------------------------------
# antislop-pptx P-XX cross-reference — the machine-checkable subset of the
# /anti-slop antislop-pptx.md fixed-canvas rules (P-01..P-17). This bank is the
# authoritative mapping used by both the antislop spec gate (CAP-DR-006) and
# the rulebank dump (CAP-DR-004). The full, mostly-subjective rule set lives in
# the document; only the decidable checks live here.
# ---------------------------------------------------------------------------
ANTISLOP_RULES: dict[str, dict] = {
    "P-01": {"tier": "hard", "title": "One message per slide (single focal point)", "machine_checkable": True},
    "P-02": {"tier": "hard", "title": "No em dash / no AI-speak", "machine_checkable": True},
    "P-05": {"tier": "hard", "title": "Fits the frame (no crowding / overflow)", "machine_checkable": False},
    "P-07": {"tier": "hard", "title": "Data & numbers are real", "machine_checkable": False},
    "P-08": {"tier": "hard", "title": "Color contrast meets WCAG AA", "machine_checkable": True},
    "P-11": {"tier": "purpose", "title": "Gradients / shadows / glow need a purpose", "machine_checkable": False},
    "P-12": {"tier": "purpose", "title": "Shapes / transparency / radius need a purpose", "machine_checkable": False},
    "P-15": {"tier": "purpose", "title": "Motion and transitions match the MOTION dial", "machine_checkable": True},
    "P-17": {"tier": "quality", "title": "One coherent identity / palette budget", "machine_checkable": True},
}

# Active-palette budget (P-17): at most 3 core colors + 1 accent; neutrals
# (white / grey / black) do not count toward the core budget.
CORE_COLOR_BUDGET = 3
ACCENT_COLOR_BUDGET = 1
_NEUTRAL_HEX = {"ffffff", "000000", "fafafa", "f3f4f6", "e5e7eb", "d1d5db", "9ca3af", "6b7280", "374151"}

# WCAG AA minimums (P-08): 4.5:1 normal text, 3:1 large text (18px+ equivalent).
CONTRAST_NORMAL_MIN = 4.5
CONTRAST_LARGE_MIN = 3.0

# Dials (P-15): three intended positions for the liveliness dials.
DIAL_LEVELS = (1, 2, 3)


# A5 copy rules.
CTA_FORBIDDEN = ("learn more", "submit", "click here", "read more")
_BAD_PUNCT_CHAR = {"-", "\u2014"}  # hyphen / em-dash inside copy


# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------
def _norm_hex(value: str) -> str:
    """Normalise a hex colour: '#8B1E1E' -> '8b1e1e'."""
    s = str(value).strip().strip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    return s.lower()


def _issue(code: str, message: str, *, node: str = "") -> dict:
    item: dict = {"code": code, "message": message}
    if node:
        item["node"] = node
    return item


_report = common.make_report(SCHEMA)
_safe = common.make_safe(SCHEMA)

# --- Aura gradient palette helpers (hero text gradient endpoints) ---
_AURA_DB = Path(__file__).resolve().parent.parent / "assets" / "gradients" / "gradients.json"


def _load_gradient_db(path: str) -> dict:
    p = Path(path) if path else _AURA_DB
    if not Path(p).is_file():
        raise ValueError(f"gradient DB not found: {p}")
    data = json.loads(Path(p).read_text(encoding="utf-8"))
    if "gradients" not in data:
        raise ValueError("gradient DB missing 'gradients' array")
    return data


def _layer_colors(gradient: dict) -> list[str]:
    colors: list[str] = []
    base = _norm_hex(gradient.get("base", ""))
    for layer in gradient.get("layers", []):
        for stop in layer.get("stops", []):
            if stop.get("opacity", 1) < 0.55:
                continue
            hexc = _norm_hex(stop.get("hex", ""))
            if hexc in {"ffffff", base}:
                continue
            key = "#" + hexc
            if key in colors:
                continue
            colors.append(key)
    return colors


def _relative_luminance(hex_color: str) -> float:
    h = _norm_hex(hex_color)
    if len(h) != 6:
        return 0.0
    vals = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = _relative_luminance(c1), _relative_luminance(c2)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def _gradient_endpoints(gradient: dict, mode: str, min_ratio: float) -> list[str]:
    """Pick 2 contrast-safe endpoint colors, preserving true hues when readable."""
    colors = _layer_colors(gradient)
    reference = "#000000" if mode == "dark" else "#ffffff"
    fallback = "#e8e8e8" if mode == "dark" else "#2e2e2e"
    direction = sorted(colors, key=_relative_luminance, reverse=(mode == "dark"))
    endpoints = [c for c in direction if _contrast_ratio(c, reference) >= min_ratio]
    return (endpoints + [fallback, fallback])[:2]


# ---------------------------------------------------------------------------
# CAP-DR-001: intent -> layout selection (A1/A3)
# ---------------------------------------------------------------------------
_LAYOUTS = {
    "classic": {
        "name": "Classic hero + sections",
        "use_when": "The product is understandable from a hero screenshot. Most common.",
        "signals": ["screenshot", "demo", "product", "so easy to grasp"],
    },
    "long_form": {
        "name": "Long form story",
        "use_when": "You need to educate and overcome skepticism.",
        "signals": ["educate", "skeptic", "complex", "explain", "story"],
    },
    "minimal": {
        "name": "Minimal conversion page",
        "use_when": "High intent traffic (email to known users), or a short offer like a download or waitlist.",
        "signals": ["waitlist", "download", "high intent", "known users", "registered"],
    },
    "comparison": {
        "name": "Comparison page",
        "use_when": "Search intent includes alternatives (X vs Y, best for). Usually paired with SEO pages.",
        "signals": ["vs", "versus", "alternative", "compare", "best for", "seo"],
    },
}


def _tool_pick_layout(args: dict) -> dict:
    """CAP-DR-001: choose a landing/slide layout type from intent signals and explain why."""
    intent = str(args.get("intent", "")).strip()
    signals = [str(s).strip().lower() for s in (args.get("signals") or []) if str(s).strip()]
    audience = str(args.get("audience", "")).strip().lower()
    traffic = str(args.get("traffic", "")).strip().lower()

    haystack = " ".join([intent.lower(), *signals, audience, traffic])

    scored: list[tuple[int, str]] = []
    for key, layout in _LAYOUTS.items():
        score = 0
        for signal in layout["signals"]:
            if signal in haystack:
                score += 1
        # traffic heuristics
        if key == "minimal" and ("waitlist" in traffic or "download" in traffic):
            score += 1
        if key == "comparison" and traffic == "search":
            score += 1
        if key == "classic" and not score:
            score = 0  # never default to classic on zero signals; explicit recommendation below
        scored.append((score, key))

    # tie-break order: classic (most common) preferred as neutral default.
    scored.sort(key=lambda item: (-item[0], list(_LAYOUTS).index(item[1])))
    best_score, best_key = scored[0]
    if best_score == 0:
        best_key, best_score = "classic", 1  # explicit fallback, not silent

    layout = _LAYOUTS[best_key]
    detail = {
        "selected": best_key,
        "name": layout["name"],
        "reason": layout["use_when"],
        "intent_score": best_score,
        "candidates": [
            {"layout": key, "name": _LAYOUTS[key]["name"], "score": score}
            for score, key in scored
        ],
        "hero_headline_formula": "Pick a Part A headline formula before layout: {Outcome} without {pain} / The {category} for {audience} / Ship {result} in {time}.",
    }
    return _report(True, "CAP-DR-001", detail)


# ---------------------------------------------------------------------------
# CAP-DR-002: visual-system assertions over a generation spec (B1–B7)
# ---------------------------------------------------------------------------
def _collect_candidate_specs(value: object):
    """Accept either a spec path (string) or an inline dict; yield each slide/notation object."""
    if isinstance(value, str):
        path = Path(value)
        if not path.is_file():
            raise ValueError(f"spec file not found: {value}")
        data = json.loads(path.read_text(encoding="utf-8"))
    elif isinstance(value, dict):
        data = value
    else:
        raise ValueError("spec must be a JSON path or inline object")

    slides = data.get("slides", []) if isinstance(data, dict) else []
    for slide in slides:
        if isinstance(slide, dict):
            yield slide


def _font_snap_issues(font_size_px: float) -> list[str]:
    """Return reasons the size does not land on a Tailwind scale step, else []."""
    matched = any(abs(font_size_px - size_px) < 0.01 for _cls, (size_px, _lh) in TYPE_SCALE.items())
    if matched:
        return []
    return [f"size {font_size_px:g}px not on Tailwind scale; snap to closest step below"]


def _tool_check_visual(args: dict) -> dict:
    """CAP-DR-002: run the visual-system rule bank over a generation spec.

    The spec may opt-in per slide with a `designrule` key carrying the values
    the build intends (fonts, font sizes, spacing, radius, background, borders,
    gradients, heading width).  Fields absent from a slide are not asserted,
    so this is an additive audit for specs that declare intent.
    """
    defects: list[dict] = []

    for slide in _collect_candidate_specs(args.get("spec")):
        rule = slide.get("designrule")
        if not isinstance(rule, dict):
            continue
        slide_no = slide.get("slide") or slide.get("id") or "?"

        # -- B1 typography -------------------------------------------------
        font = str(rule.get("font", "")).strip()
        if font:
            if font in FORBIDDEN_FONTS:
                defects.append(_issue("B1_FORBIDDEN_FONT", f"font '{font}' is on the blacklist", node=f"slide{slide_no}"))
            if font not in ALLOWED_FONTS:
                defects.append(_issue("B1_UNRECOGNIZED_FONT", f"font '{font}' not in allowlist {ALLOWED_FONTS}", node=f"slide{slide_no}"))
        if rule.get("italic"):
            defects.append(_issue("B1_ITALIC", "italic fonts are forbidden in the interface", node=f"slide{slide_no}"))
        weight = str(rule.get("font_weight", "")).strip()
        if weight in ("900", "800", "black", "ultra"):
            defects.append(_issue("B1_ULTRA_BOLD", "ultra-bold weights (900/black) are forbidden; cap at semibold/bold", node=f"slide{slide_no}"))
        for fs in (rule.get("font_size_px") or []):
            if isinstance(fs, (int, float)) and not isinstance(fs, bool):
                defects.extend(
                    _issue("B1_OFF_SCALE", reason, node=f"slide{slide_no}")
                    for reason in _font_snap_issues(float(fs))
                )

        # -- B2 spacing ----------------------------------------------------
        for token_key, px in (rule.get("spacing") or {}).items():
            if isinstance(px, (int, float)) and not isinstance(px, bool) and int(px) not in _APPROVED_SPACING_PX:
                defects.append(_issue("B2_OFF_TOKEN", f"spacing {token_key}={px}px not in spacing table", node=f"slide{slide_no}"))

        # -- B3 corner radius ----------------------------------------------
        radius = rule.get("corner_radius_px")
        if isinstance(radius, (int, float)) and not isinstance(radius, bool) and int(radius) not in RADIUS_PX:
            defects.append(_issue("B3_RADIUS", f"corner radius {radius:g}px not in Tailwind radius set {sorted(RADIUS_PX)}", node=f"slide{slide_no}"))

        # -- B4 borders / backgrounds --------------------------------------
        if rule.get("single_sided_border"):
            defects.append(_issue("B4_SINGLE_BORDER", "single-sided card border is forbidden; border all the way around or not at all", node=f"slide{slide_no}"))
        if rule.get("background_gradient"):
            defects.append(_issue("B4_BG_GRADIENT", "background gradients are forbidden; backgrounds are flat", node=f"slide{slide_no}"))
        bg = str(rule.get("dark_background", "")).strip()
        if bg and _norm_hex(bg) not in DARK_BG_ALLOWED:
            defects.append(_issue("B4_DARK_BG", f"dark background #{_norm_hex(bg)} not in whitelist {DARK_BG_ALLOWED}", node=f"slide{slide_no}"))

        # -- B5 hero -------------------------------------------------------
        if rule.get("heading_overflow"):
            defects.append(_issue("B5_HEADING_WIDTH", f"hero heading/subheading exceeds max width {HERO_MAX_WIDTH_PX}px", node=f"slide{slide_no}"))

        # -- B6 icons ------------------------------------------------------
        icon_set = str(rule.get("icon_set", "")).strip()
        if icon_set:
            if icon_set in FORBIDDEN_ICON_SETS:
                defects.append(_issue("B6_FORBIDDEN_ICON", f"icon set '{icon_set}' forbidden", node=f"slide{slide_no}"))
            if icon_set not in ALLOWED_ICON_SETS:
                defects.append(_issue("B6_UNRECOGNIZED_ICON", f"icon set '{icon_set}' not in allowlist {ALLOWED_ICON_SETS}", node=f"slide{slide_no}"))

    return _report(len(defects) == 0, "CAP-DR-002", {"violations": defects, "violation_count": len(defects)})


# ---------------------------------------------------------------------------
# CAP-DR-003: content-realistic gate (B8 + A5 copy rules)
# ---------------------------------------------------------------------------
def _match_placeholder_brand(text: str) -> bool:
    lower = text.lower()
    return any(b in lower for b in PLACEHOLDER_BRANDS)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Za-z'\u4e00-\u9fff]+", text.lower())


def _tool_check_content(args: dict) -> dict:
    """CAP-DR-003: audit copy for AI-slop / placeholder / fake-number tells.

    Accepts a flat list of copy strings (`copy`) or a list of dicts (`items`)
    with a `text` field, plus an optional `heading`/`cta` field for orphaning
    / CTA checks.
    """
    defects: list[dict] = []
    copy: list[str] = []
    for c in (args.get("copy") or []):
        copy.append(str(c))
    for item in (args.get("items") or []):
        if isinstance(item, dict):
            text = str(item.get("text", ""))
            copy.append(text)
            # CTA field rule (A5)
            cta = str(item.get("cta", "")).strip().lower()
            if cta in CTA_FORBIDDEN or cta in CLICHE_WORDS:
                defects.append(_issue("A5_CTA", f"CTA '{item.get('cta')}' is a generic/filler call-to-action", node=str(item.get("id", "?"))))
    if args.get("heading"):
        copy.append(str(args["heading"]))

    for idx, text in enumerate(copy):
        node = f"copy[{idx}]"
        lower = text.lower()
        for word in CLICHE_WORDS:
            if re.search(rf"\b{re.escape(word)}\b", lower):
                defects.append(_issue("B8_CLICHE", f"AI-cliche phrase: '{word}'", node=node))
        if _match_placeholder_brand(text):
            defects.append(_issue("B8_PLACEHOLDER_BRAND", "placeholder/filler brand detected (Acme, Nexus, SmartFlow, lorem ipsum)", node=node))
        for name in PLACEHOLDER_NAMES:
            if name in lower:
                defects.append(_issue("B8_PLACEHOLDER_NAME", f"placeholder name '{name}'", node=node))
                break
        if re.search(r"!\s*$", text.strip()):
            defects.append(_issue("B8_EXCLAMATION", "exclamation mark in copy/highlight — prefer direct statement", node=node))
        for ch in _BAD_PUNCT_CHAR:
            if ch in text:
                defects.append(_issue("B8_HYPHEN", f"hyphen/dash '{ch}' inside copy is forbidden; rewrite the phrase", node=node))
        if _ROUND_NUM_RE.search(text):
            defects.append(_issue("B8_ROUND_NUMBER", "suspicious round/fake number (e.g. 100%, 50%, $100.00); use organic data", node=node))

    return _report(len(defects) == 0, "CAP-DR-003", {"violations": defects, "violation_count": len(defects)})


# ---------------------------------------------------------------------------
# CAP-DR-004: dump the machine-readable rule bank for other tools
# ---------------------------------------------------------------------------
def _tool_dump_rulebank(args: dict) -> dict:
    """CAP-DR-004: emit the full rule bank as data for downstream consumers."""
    bank = {
        "source": "ai-design-skills/landing-page-design",
        "typography": {
            "allowed_fonts": list(ALLOWED_FONTS),
            "forbidden_fonts": list(FORBIDDEN_FONTS),
            "tailwind_type_scale": {k: {"px": v[0], "line_height": v[1]} for k, v in TYPE_SCALE.items()},
            "italic_forbidden": True,
            "ultra_bold_forbidden": True,
        },
        "spacing": {k: {"px": v} for k, v in SPACING_TOKENS.items()},
        "corner_radius_px": sorted(RADIUS_PX),
        "dark_background_whitelist": sorted(DARK_BG_ALLOWED),
        "hero": {"max_width_px": HERO_MAX_WIDTH_PX, "text_gradient": HERO_TEXT_GRADIENT},
        "icons": {"allowed": list(ALLOWED_ICON_SETS), "forbidden": list(FORBIDDEN_ICON_SETS)},
        "content": {
            "cliche_words": list(CLICHE_WORDS),
            "placeholder_brands": list(PLACEHOLDER_BRANDS),
            "placeholder_names": list(PLACEHOLDER_NAMES),
            "cta_forbidden": list(CTA_FORBIDDEN),
        },
        "antislop": {
            "source": "anti-slop/antislop-pptx.md",
            "rules": ANTISLOP_RULES,
            "palette_budget": {"core": CORE_COLOR_BUDGET, "accent": ACCENT_COLOR_BUDGET},
            "contrast_min": {"normal": CONTRAST_NORMAL_MIN, "large": CONTRAST_LARGE_MIN},
            "dials": {"levels": list(DIAL_LEVELS)},
        },
    }
    return _report(True, "CAP-DR-004", bank)


def _tool_hero_text_gradient(args: dict) -> dict:
    gid = str(args.get("gradient_id", "")).strip()
    mode = str(args.get("background_mode", "dark")).strip().lower()
    min_ratio = float(args.get("min_contrast", 3.0))
    if not gid:
        raise ValueError("gradient_id is required")
    if mode not in {"dark", "light"}:
        raise ValueError("background_mode must be dark or light")
    db = _load_gradient_db(str(args.get("index", "")))
    gradient = next((g for g in db["gradients"] if g["id"] == gid), None)
    if gradient is None:
        raise ValueError(f"gradient not found: {gid}")

    reference = "#000000" if mode == "dark" else "#ffffff"
    endpoints = _gradient_endpoints(gradient, mode, min_ratio)
    ratios = [round(_contrast_ratio(c, reference), 2) for c in endpoints]
    decomposition = {
        "gradient_id": gid,
        "gradient_name": gradient.get("name"),
        "background_mode": mode,
        "reference": reference,
        "endpoints": endpoints,
        "contrast_ratios": ratios,
        "min_contrast": min_ratio,
        "compliant": all(r >= min_ratio for r in ratios),
        "note": "hero text gradient only; slide backgrounds remain flat (B4)",
    }
    return _report(True, "CAP-DR-005", decomposition)


# ---------------------------------------------------------------------------
# CAP-DR-006: antislop spec gate — machine-decidable checks only
# ---------------------------------------------------------------------------
def _collect_color_pairs(slide: dict) -> list[tuple[str, str, str]]:
    """Yield (label, fg, bg) contrast pairs from a slide's designrule."""
    rule = slide.get("designrule") if isinstance(slide, dict) else None
    if not isinstance(rule, dict):
        return []
    pairs: list[tuple[str, str, str]] = []
    fg = str(rule.get("foreground", "")).strip()
    bg = str(rule.get("background", "")).strip()
    if fg and bg:
        pairs.append((f"slide{slide.get('id', slide.get('slide', '?'))}/fg-bg", fg, bg))
    accent = str(rule.get("accent", "")).strip()
    on_accent = str(rule.get("on_accent", "")).strip()
    if accent and on_accent:
        pairs.append((f"slide{slide.get('id', slide.get('slide', '?'))}/on-accent", on_accent, accent))
    return pairs

def _collect_slide_accents(slide: dict) -> list[str]:
    """Collect the accent colors a slide declares, for the accent-budget tally."""
    rule = slide.get("designrule") if isinstance(slide, dict) else None
    if not isinstance(rule, dict):
        return []
    accents: list[str] = []
    accent = str(rule.get("accent", "")).strip()
    if accent:
        accents.append(_norm_hex(accent))
    palette = rule.get("palette")
    if isinstance(palette, dict) and isinstance(palette.get("accent"), list):
        accents.extend(_norm_hex(str(v)) for v in palette["accent"])
    return accents


def _collect_slide_colors(slide: dict) -> list[str]:
    """Collect every hex a slide surface uses, for the palette-budget tally."""
    rule = slide.get("designrule") if isinstance(slide, dict) else None
    if not isinstance(rule, dict):
        return []
    hexes: list[str] = []
    for key in ("background", "foreground", "accent", "on_accent"):
        value = str(rule.get(key, "")).strip()
        if value:
            hexes.append(_norm_hex(value))
    palette = rule.get("palette")
    if isinstance(palette, dict):
        for group in ("core", "accent", "neutral"):
            hexes.extend(_norm_hex(str(v)) for v in (palette.get(group) or []))
    return hexes


def _tool_antislop_spec(args: dict) -> dict:
    """CAP-DR-006: run the antislop-pptx P-XX gate over a generation spec.

    Decides P-01 (focal declaration), P-08 (WCAG AA contrast on declared
    foreground/background pairs), P-15 (declared dials are well-formed and
    consistent), and P-17 (active-palette budget). Content-text slop scanning
    is delegated to CAP-DR-003 (check_content); this tool owns layout, color,
    contrast, and dials. Accepts a spec path or an inline dict.
    """
    defects: list[dict] = []

    value = args.get("spec")
    data: object
    if isinstance(value, str):
        path = Path(value)
        if not path.is_file():
            raise ValueError(f"spec file not found: {value}")
        data = json.loads(path.read_text(encoding="utf-8"))
    elif isinstance(value, dict):
        data = value
    else:
        raise ValueError("spec must be a JSON path or inline object")

    antislop = data.get("antislop") if isinstance(data, dict) else None
    slides = data.get("slides", []) if isinstance(data, dict) else []

    dials = antislop.get("dials") if isinstance(antislop, dict) else None
    if not isinstance(dials, dict):
        defects.append(_issue("P-15_DIALS_MISSING", "top-level antislop.dials must declare ENERGY/RHYTHM/MOTION", node="antislop"))
    else:
        for key in ("ENERGY", "RHYTHM", "MOTION"):
            if key not in dials or dials[key] not in DIAL_LEVELS:
                defects.append(_issue("P-15_DIAL_INVALID", f"{key} must be one of {DIAL_LEVELS}", node="antislop.dials." + key))

    # P-01: focal completeness — every slide must declare a focal point.
    for slide in slides:
        if not isinstance(slide, dict):
            continue
        rule = slide.get("designrule")
        slide_no = slide.get("id") or slide.get("slide") or "?"
        if isinstance(rule, dict) and "focal" in rule:
            continue
        defects.append(_issue(
            "P-01_FOCAL_MISSING",
            "every slide must declare designrule.focal (the single focal point)",
            node=f"slide{slide_no}",
        ))

    # P-08: contrast on every declared foreground/background pair.
    for slide in slides:
        if not isinstance(slide, dict):
            continue
        for label, fg, bg in _collect_color_pairs(slide):
            ratio = _contrast_ratio(fg, bg)
            rule = slide.get("designrule", {}) if isinstance(slide, dict) else {}
            is_large = bool(rule.get("large_text", False))
            minimum = CONTRAST_LARGE_MIN if is_large else CONTRAST_NORMAL_MIN
            if ratio < minimum:
                defects.append(_issue(
                    "P-08_CONTRAST",
                    f"contrast {ratio:.2f}:1 below WCAG AA {minimum:g}:1 ({fg} on {bg})",
                    node=label,
                ))

    # P-17: active-palette budget at the slide level (core <= 3, accent <= 1).
    for slide in slides:
        if not isinstance(slide, dict):
            continue
        slides_colors = _collect_slide_colors(slide)
        if not slides_colors:
            continue
        slide_no = slide.get("id") or slide.get("slide") or "?"
        core = [c for c in slides_colors if c not in _NEUTRAL_HEX]
        accent = _collect_slide_accents(slide)
        if len(core) > CORE_COLOR_BUDGET:
            defects.append(_issue("P-17_CORE_BUDGET", f"slide uses {len(core)} non-neutral colors; budget {CORE_COLOR_BUDGET}", node=f"slide{slide_no}"))
        if len(accent) > ACCENT_COLOR_BUDGET:
            defects.append(_issue("P-17_ACCENT_BUDGET", f"slide uses {len(accent)} accent colors; budget {ACCENT_COLOR_BUDGET}", node=f"slide{slide_no}"))

    return _report(len(defects) == 0, "CAP-DR-006", {
        "violations": defects,
        "violation_count": len(defects),
        "rules_mapped": {k: v["tier"] for k, v in ANTISLOP_RULES.items()},
    })


# ---------------------------------------------------------------------------
# registry
# ---------------------------------------------------------------------------
TOOLS: dict[str, dict] = {
    "cyberppt_design_rule_pick_layout": {
        "capability": "CAP-DR-001",
        "description": "Intent -> landing/slide layout selection (Classic/Long-form/Minimal/Comparison) with reason.",
        "params": {
            "type": "object",
            "properties": {
                "intent": {"type": "string", "description": "free-text goal of the page/deck"},
                "signals": {"type": "array", "items": {"type": "string"}, "description": "contextual signals (screenshot, education, waitlist, comparison...)"},
                "audience": {"type": "string"},
                "traffic": {"type": "string", "enum": ["search", "ads", "social", "email"]},
            },
        },
    },
    "cyberppt_design_rule_check_visual": {
        "capability": "CAP-DR-002",
        "description": "Visual-system assertions over a generation spec (B1-B7): font/scale/weight, spacing token, radius, dark bg, borders, gradients, heading width.",
        "params": {
            "type": "object",
            "properties": {
                "spec": {"type": "string", "description": "path to generation spec.json (slides[] may declare a 'designrule' field)"},
            },
            "required": ["spec"],
        },
    },
    "cyberppt_design_rule_check_content": {
        "capability": "CAP-DR-003",
        "description": "Content realism gate (B8 + A5): AI-cliches, placeholder brands/names, fake round numbers, hyphens, exclamation marks, generic CTAs.",
        "params": {
            "type": "object",
            "properties": {
                "copy": {"type": "array", "items": {"type": "string"}, "description": "flat list of copy strings"},
                "items": {"type": "array", "items": {"type": "object"}, "description": "objects with {text, cta?, id?}"},
                "heading": {"type": "string"},
            },
        },
    },
    "cyberppt_design_rule_dump_rulebank": {
        "capability": "CAP-DR-004",
        "description": "Emit the machine-readable rule bank (fonts, spacing, radius, palette, icons, formulas) for downstream consumers.",
        "params": {"type": "object", "properties": {}},
    },
    "cyberppt_design_rule_hero_text_gradient": {
        "capability": "CAP-DR-005",
        "description": "Pick contrast-safe hero text gradient endpoints from the Aura gradient library (text only; backgrounds stay flat, B4).",
        "params": {"type": "object", "properties": {
            "gradient_id": {"type": "string", "description": "Aura gradient id"},
            "background_mode": {"type": "string", "enum": ["dark", "light"], "default": "dark"},
            "min_contrast": {"type": "number", "default": 3.0, "description": "minimum WCAG contrast against reference background"},
            "index": {"type": "string", "description": "optional gradient DB path"},
        }, "required": ["gradient_id"]},
    },
    "cyberppt_design_rule_antislop_spec": {
        "capability": "CAP-DR-006",
        "description": "Antislop-pptx P-XX spec gate: P-01 focal declaration, P-08 WCAG AA contrast, P-15 dial well-formedness, P-17 palette budget. Content slop defers to check_content.",
        "params": {
            "type": "object",
            "properties": {
                "spec": {"type": "string", "description": "path to generation spec.json or an inline object (may carry a top-level 'antislop' block)"},
            },
            "required": ["spec"],
        },
    },
}


IMPL = {
    "cyberppt_design_rule_pick_layout": _safe(_tool_pick_layout),
    "cyberppt_design_rule_check_visual": _safe(_tool_check_visual),
    "cyberppt_design_rule_check_content": _safe(_tool_check_content),
    "cyberppt_design_rule_dump_rulebank": _safe(_tool_dump_rulebank),
    "cyberppt_design_rule_hero_text_gradient": _safe(_tool_hero_text_gradient),
    "cyberppt_design_rule_antislop_spec": _safe(_tool_antislop_spec),
}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def cmd_list_tools() -> int:
    return common.cmd_list_tools(TOOLS)


def cmd_call(tool: str, args_json: str) -> int:
    return common.cmd_call(IMPL, TOOLS, SCHEMA, tool, args_json)


def cmd_serve() -> int:
    return common.cmd_serve(IMPL, TOOLS, SCHEMA, "cyberppt-design-rule")


def build_parser() -> argparse.ArgumentParser:
    return common.build_parser("CyberPPT Design Rule MCP server (stdlib-only).")


def main(argv: list[str] | None = None) -> int:
    return common.main(IMPL, TOOLS, SCHEMA, "cyberppt-design-rule",
                       argv=argv,
                       description="CyberPPT Design Rule MCP server (stdlib-only).")


if __name__ == "__main__":
    raise SystemExit(main())