#!/usr/bin/env python3
"""svg_to_pptx — HTML/SVG → 可编辑 PPTX bridge CLI (stdlib-only).

Fusion contract for EpicInfographics × ppt-studio P2: an Epic scene (a
self-contained HTML whose canvas is inline SVG) lands as *editable* PPTX
shapes — discrete p:sp geometry, never a raster — via the svg_pptx_editable
bridge. Same path serves P1 (ppt-studio MCP tool) and R1 (--geometry-gate).

Input: a path to either a self-contained .html (the main <svg> is extracted
and its inline CSS vars --x resolved) or a bare .svg.
Output: an editable .pptx, plus optional soffice render to PNG as self-check.

Invocation:
    python3 scripts/svg_to_pptx.py scene.html out.pptx [--render-png out.png]
    python3 scripts/svg_to_pptx.py scene.svg  out.pptx
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svg_pptx_editable as svgpptx  # noqa: E402


def extract_main_svg(html_path: Path) -> str:
    html = html_path.read_text(encoding="utf-8")
    m = re.search(r"<svg(?![^>]*width=\"0\")(?![^>]*height=\"0\")[^>]*?>.*?</svg>", html, re.S)
    if not m:
        raise ValueError(f"no usable <svg> found in {html_path}")
    return m.group(0)


def read_scene(path: Path) -> tuple[str, dict[str, str]]:
    """Return (main svg, css_vars). For a .html the main svg is extracted and
    inline <style> vars are collected; for a .svg the file is used as-is."""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".html", ".htm"):
        return extract_main_svg(path), svgpptx.extract_css_vars(text)
    return text, {}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Epic SVG/HTML scene -> editable PPTX")
    ap.add_argument("input", type=Path, help="scene .html (self-contained) or bare .svg")
    ap.add_argument("out", type=Path, help="output editable .pptx path")
    ap.add_argument("--render-png", type=Path, default=None,
                    help="after building, soffice-render to this PNG dir as a gate")
    ap.add_argument("--report", type=Path, default=None, help="write a JSON report of the result")
    args = ap.parse_args(argv)

    report = {"input": str(args.input)}
    try:
        svg, css_vars = read_scene(args.input)
        shapes = svgpptx.compile_svg_to_shapes(svg, css_vars=css_vars)
        svgpptx.build_editable_deck([{"shapes": shapes}], str(args.out))
        report.update({
            "ok": True,
            "shapes": len(shapes),
            "css_vars_resolved": len(css_vars),
            "pptx": str(args.out),
            "pptx_bytes": args.out.stat().st_size,
        })
        print(f"[svg_to_pptx] {args.input} -> {args.out}: {len(shapes)} editable shapes, "
              f"{len(css_vars)} css vars")
    except Exception as e:  # pragma: no cover - report the failure path
        report.update({"ok": False, "error": str(e)})
        print(f"[svg_to_pptx] FAIL: {e}", file=sys.stderr)

    if args.render_png:
        png = soffice_render(args.out, args.render_png)
        if png:
            ink = png_ink_ratio(png)
            report["render_png"] = str(png)
            report["render_ink_ratio"] = round(ink, 4)
            # a real pixel gate: a blank (all-white) deck means the vector
            # geometry failed to paint -> gate fails, not silently passed.
            report["render_ok"] = ink > 0.0005
            print(f"[svg_to_pptx] soffice -> {png} ink_ratio={ink:.4%}")
        else:
            report["render_png"] = None
            report["render_ok"] = False
            print("[svg_to_pptx] soffice -> FAIL")

    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    return 0 if report.get("ok") else 1


def soffice_render(pptx: Path, outdir: Path) -> Path | None:
    outdir.mkdir(parents=True, exist_ok=True)
    cmd = ["soffice", "--headless", "--convert-to", "png", "--outdir", str(outdir), str(pptx)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    produced = outdir / (pptx.stem + ".png")
    return produced if r.returncode == 0 and produced.exists() else None


def png_ink_ratio(png: Path, stride: int = 3) -> float:
    """Fraction of non-white pixels in a PNG, sampled every `stride` px.

    Uses Pillow (the same optional dep as render_geometry_gate's raster path)
    for correct PNG unfiltering; a hand-rolled zlib reader misreads filtered
    scanlines, so stdlib-only is deliberately not attempted here.
    """
    from PIL import Image
    im = Image.open(png).convert("RGB")
    w, h = im.size
    px = im.load()
    inks = 0
    total = 0
    for y in range(0, h, stride):
        for x in range(0, w, stride):
            r, g, b = px[x, y]
            total += 1
            if not (r > 250 and g > 250 and b > 250):
                inks += 1
    return inks / total if total else 0.0


if __name__ == "__main__":
    raise SystemExit(main())