#!/usr/bin/env python3
"""M0 — 验证桥：Epic SVG → 可编辑 PPTX → soffice 渲染门控."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / ".." / "scripts"))
import svg_pptx_editable as s  # noqa: E402


def extract_main_svg(html_path: Path) -> str:
    html = html_path.read_text(encoding="utf-8")
    m = re.search(r"<svg(?![^>]*width=\"0\")(?![^>]*height=\"0\")[^>]*?>.*?</svg>", html, re.S)
    if not m:
        raise ValueError(f"no usable <svg> found in {html_path}")
    return m.group(0)


def main() -> int:
    ap = argparse.ArgumentParser(description="M0 bridge verify")
    ap.add_argument("html", type=Path)
    ap.add_argument("out_pptx", type=Path)
    ap.add_argument("--render-png", type=Path, default=None)
    args = ap.parse_args()

    html = args.html.read_text(encoding="utf-8")
    svg = extract_main_svg(args.html)
    css_vars = s.extract_css_vars(html)
    tokens = re.findall(
        r"<(rect|circle|ellipse|line|text|path|polygon|polyline)((?:\s+[a-zA-Z0-9:_-]+=\"[^\"]*\")*)\s*(?:/>|>([^<]*)</\1>)", svg
    )
    src = Counter(t[0] for t in tokens)
    print(f"[M0] 源 SVG: 元素={dict(src)}  css_vars={len(css_vars)}")

    shapes = s.compile_svg_to_shapes(svg, css_vars=css_vars)
    n_poly = sum(1 for sh in shapes if "name=\"polygon" in sh)
    n_alpha = "".join(shapes).count("<a:alpha")
    print(f"[M0] 编译出可编辑 shapes: {len(shapes)} (polygon={n_poly}, alpha半透明={n_alpha})")

    out2 = args.out_pptx.with_name(args.out_pptx.stem + "_norm.pptx")
    s.build_editable_deck([{"shapes": shapes}], str(out2))
    print(f"[M0] 可编辑 PPTX 已生成: {out2} ({out2.stat().st_size} bytes)")

    if args.render_png:
        cmd = [
            "soffice", "--headless", "--convert-to", "png",
            "--outdir", str(args.render_png.parent), str(out2),
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        produced = args.render_png.parent / (out2.stem + ".png")
        if r.returncode == 0 and produced.exists():
            print(f"[M0] PASS 渲染成功: {produced} ({produced.stat().st_size} bytes)")
            return 0
        print(f"[M0] FAIL soffice rc={r.returncode} stderr={r.stderr.strip()[:200]}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())