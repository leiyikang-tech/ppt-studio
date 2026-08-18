#!/usr/bin/env python3
"""html-ppt → editable PPTX MCP server (stdlib-only).

Exposes the vendored html-ppt template system (third_party/html-ppt, MIT)
as deterministic MCP tools that render theme-consistent, *editable* PPTX
(native shapes + text runs — never rasterized pictures), honoring CyberPPT's
dual hard gate (editable × visual fidelity).

Pipeline:
    html-ppt template (HTML themes) ──> html_ppt_engine ──> svg_pptx_editable
                                   (semantic blocks)       (native OOXML)

Domain capabilities (CAP-HT-###):
    CAP-HT-001 list_themes   — enumerate bundled themes
    CAP-HT-002 list_decks    — enumerate bundled full-deck templates
    CAP-HT-003 render_deck   — deck HTML + theme -> editable PPTX
    CAP-HT-004 theme_spec    — dump a theme's design tokens (colors/fonts)
    CAP-HT-005 render_layout — single-page layout + theme -> editable PPTX

Follows the shared mcp_common server pattern (dual-form: in-process IMPL +
subprocess call_cli must produce bit-identical JSON).
"""

from __future__ import annotations

import html.parser  # noqa: F401  (keep html parser importable for profiling)
import json
import sys
from pathlib import Path

import html_ppt_engine as hpptx
import mcp_common as common

SCHEMA = "cyberppt.htmlppt.v1"

_SCRIPTS_DIR = Path(__file__).resolve().parent
_THIRD_PARTY = _SCRIPTS_DIR.parent / "third_party" / "html-ppt"
_THEMES_DIR = _THIRD_PARTY / "assets" / "themes"
_DECKS_DIR = _THIRD_PARTY / "templates" / "full-decks"
_LAYOUTS_DIR = _THIRD_PARTY / "templates" / "single-page"


def _themes() -> list[str]:
    d = _THEMES_DIR if _THEMES_DIR.exists() else Path(hpptx._SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "assets" / "themes")
    return sorted(f.stem for f in d.glob("*.css")) if d.exists() else []


def _decks() -> list[str]:
    d = _DECKS_DIR if _DECKS_DIR.exists() else Path(hpptx._SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "templates" / "full-decks")
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []


def _layouts() -> list[str]:
    d = _LAYOUTS_DIR if _LAYOUTS_DIR.exists() else Path(hpptx._SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "templates" / "single-page")
    return sorted(p.stem for p in d.glob("*.html")) if d.exists() else []


def _theme_path(theme: str) -> Path:
    for base in (_THEMES_DIR, Path(hpptx._SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "assets" / "themes")):
        p = base / f"{theme}.css"
        if p.is_file() and common.is_safe_path(str(base.resolve()), str(p.resolve())):
            return p
    raise ValueError(f"unknown theme: {theme!r}")


def _deck_path(deck: str) -> Path:
    for base in (_DECKS_DIR, Path(hpptx._SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "templates" / "full-decks")):
        p = base / deck / "index.html"
        if p.is_file() and common.is_safe_path(str(base.resolve()), str(p.resolve())):
            return p
    raise ValueError(f"unknown deck: {deck!r}")


def _layout_path(layout: str) -> Path:
    for base in (_LAYOUTS_DIR, Path(hpptx._SCRIPTS_DIR.parent / "third_party" / "html-ppt" / "templates" / "single-page")):
        p = base / f"{layout}.html"
        if p.is_file() and common.is_safe_path(str(base.resolve()), str(p.resolve())):
            return p
    raise ValueError(f"unknown layout: {layout!r}")


_report = common.make_report(SCHEMA)
_safe = common.make_safe(SCHEMA)

DEFAULT_THEME = "corporate-clean"


def _tool_list_themes(args: dict) -> dict:
    return _report(True, "cyberppt_htmlppt_list_themes",
                   {"themes": _themes(), "count": len(_themes()), "enabled": bool(_themes())})


def _tool_list_decks(args: dict) -> dict:
    return _report(True, "cyberppt_htmlppt_list_decks",
                   {"decks": _decks(), "layouts": _layouts(),
                    "deck_count": len(_decks()), "layout_count": len(_layouts())})


def _tool_theme_spec(args: dict) -> dict:
    theme = args.get("theme") or DEFAULT_THEME
    path = _theme_path(theme)
    tokens = hpptx.load_theme(path.read_text(encoding="utf-8"))
    return _report(True, "cyberppt_htmlppt_theme_spec",
                   {"theme": theme, "tokens": tokens, "source": str(path)})


def _tool_render_deck(args: dict) -> dict:
    theme = args.get("theme") or DEFAULT_THEME
    deck = args.get("deck") or "pitch-deck"
    out = args.get("out")
    if not out:
        raise ValueError("missing 'out' path argument")
    deck_path = _deck_path(deck)
    theme_path = _theme_path(theme)
    result = hpptx.build_deck_from_files(str(deck_path), str(theme_path), str(common.path_arg(out)))
    return _report(result["shapes"] > 0, "cyberppt_htmlppt_render_deck",
                   {**result, "deck": deck, "theme": theme, "engine": "html-ppt",
                    "editable": True, "pictures": 0,
                    "needs_install": []})


def _tool_render_layout(args: dict) -> dict:
    theme = args.get("theme") or DEFAULT_THEME
    layout = args.get("layout")
    out = args.get("out")
    if not layout:
        raise ValueError("missing 'layout' argument")
    if not out:
        raise ValueError("missing 'out' path argument")
    layout_path = _layout_path(layout)
    theme_path = _theme_path(theme)
    # single-page layouts are standalone .slide-in-body files; parse their blocks
    html = layout_path.read_text(encoding="utf-8")
    tokens = hpptx.load_theme(theme_path.read_text(encoding="utf-8"))
    slides = hpptx.parse_deck(html) or [{"center": True, "title": layout,
                                         "blocks": [], "cards": [], "metrics": [], "pills": []}]
    deck_slides, skipped = [], []
    for i, slide in enumerate(slides, 1):
        try:
            shapes, _ = hpptx.slide_to_shapes(slide, tokens)
        except Exception as exc:  # noqa: BLE001
            skipped.append(f"slide#{i}: {exc}")
            continue
        if shapes:
            deck_slides.append({"shapes": shapes})
    if not deck_slides:
        raise ValueError("layout produced no renderable slides")
    from svg_pptx_editable import build_editable_deck as _assemble
    result = _assemble(deck_slides, str(common.path_arg(out)))
    result["skipped"] = skipped
    return _report(result["shapes"] > 0, "cyberppt_htmlppt_render_layout",
                   {**result, "layout": layout, "theme": theme, "engine": "html-ppt",
                    "editable": True, "pictures": 0, "needs_install": []})


IMPL = {
    "cyberppt_htmlppt_list_themes": _tool_list_themes,
    "cyberppt_htmlppt_list_decks": _tool_list_decks,
    "cyberppt_htmlppt_theme_spec": _safe(_tool_theme_spec),
    "cyberppt_htmlppt_render_deck": _safe(_tool_render_deck),
    "cyberppt_htmlppt_render_layout": _safe(_tool_render_layout),
}

TOOLS = {
    "cyberppt_htmlppt_list_themes": {
        "fn": IMPL["cyberppt_htmlppt_list_themes"],
        "capability": "CAP-HT-001",
        "description": "List available html-ppt themes (design tokens).",
        "params": {},
    },
    "cyberppt_htmlppt_list_decks": {
        "fn": IMPL["cyberppt_htmlppt_list_decks"],
        "capability": "CAP-HT-002",
        "description": "List available html-ppt full-deck templates and single-page layouts.",
        "params": {},
    },
    "cyberppt_htmlppt_theme_spec": {
        "fn": IMPL["cyberppt_htmlppt_theme_spec"],
        "capability": "CAP-HT-004",
        "description": "Dump a theme's design tokens (colors, fonts, radius, shadows).",
        "params": {"theme": {"type": "string", "description": "theme name (default corporate-clean)"}},
    },
    "cyberppt_htmlppt_render_deck": {
        "fn": IMPL["cyberppt_htmlppt_render_deck"],
        "capability": "CAP-HT-003",
        "description": "Render an html-ppt full-deck template + theme into an editable PPTX.",
        "params": {
            "deck": {"type": "string", "description": "deck template name (pitch-deck, tech-sharing, product-launch, weekly-report, ...)"},
            "theme": {"type": "string", "description": "theme name (corporate-clean, dracula, cyberpunk-neon, neo-brutalism, swiss-grid, ...)"},
            "out": {"type": "string", "description": "output .pptx path"},
        },
    },
    "cyberppt_htmlppt_render_layout": {
        "fn": IMPL["cyberppt_htmlppt_render_layout"],
        "capability": "CAP-HT-005",
        "description": "Render a single-page layout + theme into an editable PPTX.",
        "params": {
            "layout": {"type": "string", "description": "layout name (cover, kpi-grid, comparison, timeline, ...)"},
            "theme": {"type": "string", "description": "theme name"},
            "out": {"type": "string", "description": "output .pptx path"},
        },
    },
}

PUBLIC_TOOLS = list(TOOLS.keys())


def main(argv: list[str] | None = None) -> int:
    return common.main(
        IMPL, TOOLS, SCHEMA, "cyberppt-htmlppt",
        argv=argv, prog="mcp_htmlppt",
        description="CyberPPT html-ppt → editable PPTX MCP server (stdlib-only).",
        public=PUBLIC_TOOLS,
    )


if __name__ == "__main__":
    raise SystemExit(main())