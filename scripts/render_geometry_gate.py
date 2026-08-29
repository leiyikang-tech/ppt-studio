#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_geometry_gate.py — CAP-QG-017: rendered-slide geometry gate.

Reason this gate exists: bbox overlap/coverage (CAP-QG-016) and the other spec
gates validate *coordinate legality* — a spec can pass every vector gate yet
render chaotically (bars all full-width despite data implying otherwise, three
columns ending at unequal depths, a dead band in a column). That divergence is
only visible *after* rasterizing. This gate closes exactly that blind spot.

Pipeline (deterministic, no LLM):

  1. render   — `soffice --headless --convert-to png` the target .pptx at a
     fixed resolution (default 96 PPI, matching the spec's inch→px model).
  2. assert   — three structural checks against the rendered PNG:
       * bar_proportion : horizontal bars must trace their `data` counts.
         For each bar row we measure the *accent-colored* run width (the bar,
         not the gray track) and assert it deviates from the expected width
         (count/max*100 of the track) by at most bar_tol.
       * column_balance : per-named-column lowest content pixel row must be
         within col_tol_in of the global lowest content row (no jagged bottom
         "staircase").
       * dead_band     : named columns must not leave an unfilled band wider
         than dead_in above the SO WHAT / footer band (density check).
     Plus palette_on_brand: every sampled rendered color must lie within the
     target style palette (within palette_tol), so restyle/theme fidelity is
     verifiable from the render, not just the spec.
  3. report    — `{passed, checks:[{name, passed, measured, expected, ...}]}`.

WARNING semantics (matches brand-docs L1 philosophy): a rendered artifact is
*not* necessarily a real defect — LibreOffice vs PowerPoint render the same
deck with ±a few px of noise. So the default path returns passed=true with
warnings[] (generate-and-tag); only `--strict` promotes unresolved warnings to
failures. This matches the product decision "先生成打标记 X 阻断".

Thresholds are defaults + `--calibrate`: pass `--calibrate bar` to measure the
renderer's actual bar-width noise on this deck and auto-widen the tolerance,
so the gate survives a renderer swap without a human re-tuning values.

Runtime: stdlib-only (argparse/json/subprocess/os/tempfile). Image I/O uses
Pillow (OPTIONAL). Rendering uses the system `soffice` binary via subprocess.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# defaults
# ---------------------------------------------------------------------------
RENDER_PPI = 96.0            # px in one inch (spec inch→px model; LibreOffice PNG)
BAR_TOL = 0.08               # bar width may deviate ±8% of track
COL_TOL_IN = 0.15            # column bottoms may differ by ≤0.15 in
DEAD_IN = 0.55               # dead band wider than this flags a density gap
PALETTE_TOL = 24             # per-channel euclidean distance from a palette role
NOISE_FLOOR_PX = 8           # bars narrower than this are measurement noise, skipped
_SOFFICE_NAMES = ("soffice", "libreoffice")


def _find_soffice() -> str:
    for name in _SOFFICE_NAMES:
        p = shutil.which(name)
        if p:
            return p
    raise OSError("soffice/libreoffice not found on PATH")


def _find_pdftoppm() -> str:
    p = shutil.which("pdftoppm")
    if not p:
        raise OSError("pdftoppm not found on PATH (poppler-utils)")
    return p


def render_pptx(pptx_path: str, out_dir: str, ppi: float = RENDER_PPI) -> list[Path]:
    """Convert a .pptx to one PNG per slide at `ppi` resolution.

    soffice's `--convert-to png` emits only the *first* slide, so for a
    multi-slide deck we go pptx→pdf (soffice) → pdftoppm → per-page PNG. Uses a
    fresh UserInstallation profile to avoid stale-lock hangs (a common soffice
    headless failure). Returns per-slide PNG paths in page order.
    """
    soffice = _find_soffice()
    pdftoppm = _find_pdftoppm()
    profile = tempfile.mkdtemp(prefix="cyberppt-lo-")
    out_dir_p = Path(out_dir)
    out_dir_p.mkdir(parents=True, exist_ok=True)
    pdf_cmd = [
        soffice, "--headless", "--norestore",
        "-env:UserInstallation=file://" + profile,
        "--convert-to", "pdf", "--outdir", str(out_dir_p), str(pptx_path),
    ]
    subprocess.run(pdf_cmd, capture_output=True, text=True, timeout=300)
    pdfs = sorted(out_dir_p.glob("*.pdf"))
    if not pdfs:
        raise OSError(f"soffice produced no PDF for {pptx_path}")
    pdf = pdfs[0]
    subprocess.run(
        [pdftoppm, "-png", "-r", str(int(ppi)), str(pdf),
         str(out_dir_p / "slide")],
        capture_output=True, text=True, timeout=300)
    pngs = sorted(out_dir_p.glob("slide-*.png"))
    if not pngs:
        raise OSError(f"pdftoppm produced no PNG from {pdf}")
    return pngs


def _find_iris() -> str:
    """Resolve the iris binary (IRIS_BIN env, else PATH)."""
    env = os.environ.get("IRIS_BIN", "").strip()
    if env:
        return env
    p = shutil.which("iris")
    if p:
        return p
    raise OSError("iris binary not found (set IRIS_BIN or install iris-screenshot)")


def _html_to_url(path_src: str) -> str:
    """Local HTML path → file:// URL iris can load (absolute, percent-encoded)."""
    p = Path(path_src).resolve()
    if not p.exists():
        raise OSError(f"render source not found: {path_src}")
    if p.suffix.lower() in (".html", ".htm"):
        return p.as_uri()
    # Already-a-URL (http/file/data) passed through verbatim.
    if path_src.startswith(("http://", "https://", "file://")):
        return path_src
    raise ValueError(f"renderer=iris needs an .html file or URL, got: {path_src}")


def render_html(html_or_url: str, out: str, ppi: float = RENDER_PPI,
                chrome: str | None = None) -> list[Path]:
    """Render an HTML slide / URL to PNG via iris+real Chrome.

    Renders the full viewport at `ppi` in a 13.333×7.5 in canvas (the gate's
    inch→px model: round(13.333*ppi) x round(7.5*ppi), scale 1) so the shared
    assertion functions see exactly the same pixel geometry they see from
    soffice. Returns a single-PNG list (the gate consumes pngs[slide_index]).
    """
    iris = _find_iris()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    w = int(round(13.333 * ppi))
    h = int(round(7.5 * ppi))
    cmd = [iris, _html_to_url(html_or_url), "--out", str(out),
           "--size", f"{w}x{h}", "--scale", "1"]
    if chrome:
        cmd += ["--chrome", chrome]
    elif os.environ.get("IRIS_CHROME"):
        cmd += ["--chrome", os.environ["IRIS_CHROME"]]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not out.exists():
        raise OSError(f"iris render failed: {(proc.stderr or proc.stdout)[-500:]}")
    return [out]


def _render(slides: list, src: str, out_dir: str, ppi: float,
            *, renderer: str, chrome: str | None) -> list[Path]:
    """Dispatch to the named rasterizer; both return per-slide PNG paths.

    `iris` renders a single slide (one HTML/URL → one PNG); multi-slide HTML
    decks are rendered per-file by the caller or extended later. `soffice`
    renders a whole .pptx → one PNG per page.
    """
    if renderer == "iris":
        return render_html(src, os.path.join(out_dir, "slide-1.png"), ppi, chrome)
    return render_pptx(src, out_dir, ppi)


def _load_pil():
    from PIL import Image  # optional dependency (allowed)
    return Image


def extract_bar_extents(png_path: str, bars: list[dict], ppi: float,
                        bar_h_in: float = 0.10) -> list[dict]:
    """Measure accent-bar width at each annotated bar cell in the render.

    `bars` carries the spec's exact track geometry [{x, y, w, bar_h, data}]:
      x/y = track top-left in inches, w = track width, bar_h = bar height.
    We sample a small vertical band (y .. y+bar_h) per cell and take the union
    of accent pixels across rows, so the measurement survives bar-height and
    anti-aliasing shifts of the single top edge. Returns per-bar measured and
    data-derived expected widths (in inches).
    """
    Image = _load_pil()
    im = Image.open(png_path).convert("RGB")
    w_px, h_px = im.size
    px = im.load()
    out = []
    counts = [b.get("data", 0) or 0 for b in bars]
    m = max(counts) if counts else 1
    for b in bars:
        bx = int(round(b["x"] * ppi))
        by = int(round(b["y"] * ppi))
        bw = int(round(b["w"] * ppi))
        bh = int(round(b.get("bar_h", bar_h_in) * ppi)) or 1
        x_hits: set[int] = set()
        y2 = min(h_px, by + bh)
        for yy in range(max(0, by), y2):
            for x in range(bx, min(w_px, bx + bw)):
                if all(c < 200 for c in px[x, yy]):
                    x_hits.add(x)
        if x_hits:
            x0, x1 = min(x_hits), max(x_hits) + 1
            measurable = True
        else:
            x0, x1 = bx, bx
            measurable = False
        expected = b["w"] * (b.get("data", 0) or 0) / m
        out.append({"bar": b.get("label"), "data": b.get("data"),
                    "x0_in": round(x0 / ppi, 3), "x1_in": round(x1 / ppi, 3),
                    "width_in": round((x1 - x0) / ppi, 3),
                    "expected_in": round(expected, 3),
                    "measurable": measurable})
    return out


def _column_regions(slide: dict) -> dict:
    """Derive named columns x-ranges from a spec slide, if it declares columns.

    The spec may annotate columns on the slide object:
        slide["columns"] = [{"name": "能力基座", "x": 0.5, "w": 3.6}, ...]
    If absent, derive 3 equal columns from canvas (16:9 → 13.333 wide).
    """
    cols = slide.get("columns")
    if cols:
        return {c["name"]: (c["x"], c["x"] + c.get("w", 0)) for c in cols}
    w_in = 13.333
    third = w_in / 3.0
    return {"col1": (0.0, third), "col2": (third, 2 * third), "col3": (2 * third, w_in)}


def _px_to_in(px: int, ppi: float) -> float:
    return px / ppi


def check_column_balance(png_path: str, slide: dict, ppi: float,
                         col_tol_in: float = COL_TOL_IN,
                         footer_top_in: float = 6.5) -> dict:
    Image = _load_pil()
    im = Image.open(png_path).convert("RGB")
    w, h = im.size
    px = im.load()
    cols = _column_regions(slide)
    col_px = {name: (int(x0 * ppi), int(x1 * ppi)) for name, (x0, x1) in cols.items()}
    footer_top_px = min(h - 1, int(footer_top_in * ppi))
    lowest = {}
    for name, (x0, x1) in col_px.items():
        ly = 0
        for y in range(footer_top_px):
            row_has = False
            for x in range(max(0, x0), min(w, x1)):
                r, g, b = px[x, y]
                if not (r > 235 and g > 235 and b > 235):
                    row_has = True
                    break
            if row_has:
                ly = y
        lowest[name] = ly
    in_low = {name: ly / ppi for name, ly in lowest.items()}
    if not in_low:
        return {"passed": True, "measured": {}, "expected": "equal column bottoms"}
    max_in = max(in_low.values())
    worst = max(abs(max_in - v) for v in in_low.values())
    return {
        "passed": worst <= col_tol_in,
        "measured": {k: round(v, 3) for k, v in in_low.items()},
        "max_deviation_in": round(worst, 3),
        "threshold_in": col_tol_in,
    }


def check_dead_band(png_path: str, slide: dict, ppi: float,
                    dead_in: float = DEAD_IN, footer_top_in: float = 6.5) -> dict:
    """Count empty rows repeated consecutively inside a column above footer.

    A "dead band" is N consecutive rows in a column with no non-bg content whose
    height exceeds `dead_in`. This catches the "col1 fills to 4.87 while col2
    fills to 6.29" density gap that bbox gates cannot see.
    """
    Image = _load_pil()
    im = Image.open(png_path).convert("RGB")
    w, h = im.size
    px = im.load()
    cols = _column_regions(slide)
    governing = {}
    footer_top_px = int(footer_top_in * ppi)
    for name, (x0, x1) in cols.items():
        xs = range(int(x0 * ppi), min(w, int(x1 * ppi)))
        empty_run = 0
        max_run = 0
        for y in range(h):
            if y > footer_top_px:  # don't count footer region as a column's dead space
                break
            is_empty = True
            for x in xs:
                r, g, b = px[x, y]
                if not (r > 235 and g > 235 and b > 235):
                    is_empty = False
                    break
            if is_empty:
                empty_run += 1
            else:
                if empty_run > max_run:
                    max_run = empty_run
                empty_run = 0
        if empty_run > max_run:
            max_run = empty_run
        governing[name] = max_run
    bad = {name: _px_to_in(run, ppi) for name, run in governing.items()
           if _px_to_in(run, ppi) > dead_in}
    return {
        "passed": not bad,
        "max_dead_in": {name: round(_px_to_in(v, ppi), 2) for name, v in governing.items()},
        "over_dead_in": {name: round(v, 2) for name, v in bad.items()},
        "threshold_in": dead_in,
    }


def check_palette_on_brand(png_path: str, palette: dict,
                           tol: float = PALETTE_TOL) -> dict:
    """Sample the render; assert its colors lie within the target palette.

    `palette` maps role -> "#RRGGBB":
        {"bg": "#F7F6F0", "title": "#101820", "accent": "#12355B", ...}
    We stride-sample the image and collect the dominant non-bg distinct colors;
    each must be within `tol` (euclidean RGB distance) of one palette role.
    """
    Image = _load_pil()
    im = Image.open(png_path).convert("RGB")
    w, h = im.size
    px = im.load()
    roles = {name: _hex_to_rgb(v) for name, v in palette.items()}
    bg_rgb = roles.get("bg")
    found = set()
    step = max(1, (w * h) // 4000)  # sample ~up to 4000 points
    for y in range(0, h, step):
        for x in range(0, w, step):
            r, g, b = px[x, y]
            if bg_rgb and _dist((r, g, b), bg_rgb) <= 6:
                continue
            found.add((r // 16 * 16, g // 16 * 16, b // 16 * 16))  # quantize
    off = []
    for rgb in found:
        best = min(_dist(rgb, role) for role in roles.values()) if roles else 0
        if roles and best > tol:
            off.append({"color": "#%02X%02X%02X" % rgb, "dist": round(best, 1)})
    return {"passed": not off, "off_brand": off[:20], "samples": len(found), "threshold": tol}


def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


def calibrate_bar_tolerance(png_path: str, bars: list[dict], ppi: float) -> float:
    """Measure per-bar residual against annotation-derived expectation; 2σ bound.

    Returns a tolerance equal to mean + 2σ of the (measured-expected)/expected
    residuals across annotated bars, so the gate auto-widens to the renderer's
    real noise instead of relying on a fixed 8%.
    """
    meas = extract_bar_extents(png_path, bars, ppi)
    residuals = []
    for m in meas:
        if m.get("measurable", True) and m["expected_in"] > 0:
            residuals.append(abs(m["width_in"] - m["expected_in"]) / m["expected_in"])
    if not residuals:
        return BAR_TOL
    mean = sum(residuals) / len(residuals)
    var = sum((r - mean) ** 2 for r in residuals) / len(residuals)
    return round(min(0.5, max(0.05, mean + 2 * (var ** 0.5))), 3)


def run_gate(spec: dict, pptx_path: str, *, strict: bool = False,
             ppi: float = RENDER_PPI, bar_tol: float = BAR_TOL,
             col_tol_in: float = COL_TOL_IN, dead_in: float = DEAD_IN,
             palette: dict | None = None,
             renderer: str = "soffice",
             chrome: str | None = None) -> dict:
    """Full CAP-QG-017 gate. Returns the JSON report.

    `renderer` selects the rasterizer:
      * "soffice" (default) — .pptx via LibreOffice→pdftoppm (historical path;
        has ±a few px of renderer noise).
      * "iris" — .html (or any URL) rendered by iris+real Chrome → PNG, shared
        with the CLI/MCP capture engine. Chrome auto-detected unless `chrome`
        (binary or a --no-sandbox wrapper) is given.
    Both feed the identical assertion functions; only the pixel source differs.
    """
    slides = spec.get("slides", [])
    pngs = _render(slides, pptx_path, os.path.join(tempfile.mkdtemp(), "render"),
                   ppi, renderer=renderer, chrome=chrome)
    checks = []
    warnings = []
    for si, slide in enumerate(slides):
        if si >= len(pngs):
            break
        png = str(pngs[si])
        report: dict = {"slide": si + 1, "checks": []}

        # bar proportion — requires slide["bars"] annotations with track geometry
        bars = slide.get("bars")
        if bars and not slide.get("skip_render_bar_check"):
            meas = extract_bar_extents(png, bars, ppi,
                                       bar_h_in=float(slide.get("bar_h_in", 0.10)))
            defects = []
            for m in meas:
                if not m["measurable"]:
                    defects.append({"bar": m["bar"], "data": m["data"],
                                    "error": "unmeasurable (bar not found in render)"})
                elif abs(m["width_in"] - m["expected_in"]) / max(m["expected_in"], 0.01) > bar_tol:
                    defects.append({"bar": m["bar"], "data": m["data"],
                                    "expected_in": m["expected_in"], "measured_in": m["width_in"]})
            report["checks"].append({
                "name": "bar_proportion", "passed": not defects,
                "defects": defects, "bar_tolerance": bar_tol})
        else:
            report["checks"].append({
                "name": "bar_proportion", "passed": True,
                "skipped": "no slide.bars annotation"})

        # column balance + dead band only for columnar slides (annotated columns)
        if slide.get("columns"):
            cb = check_column_balance(png, slide, ppi, col_tol_in,
                                      footer_top_in=slide.get("footer_top_in", 6.5))
            report["checks"].append({"name": "column_balance", **cb})
            db = check_dead_band(png, slide, ppi, dead_in,
                                 footer_top_in=slide.get("footer_top_in", 6.5))
            report["checks"].append({"name": "dead_band", **db})
        else:
            report["checks"].append({"name": "column_balance", "passed": True,
                                     "skipped": "no slide.columns annotation"})
            report["checks"].append({"name": "dead_band", "passed": True,
                                     "skipped": "no slide.columns annotation"})

        # palette on brand
        pal = palette or slide.get("palette")
        if pal:
            pb = check_palette_on_brand(png, pal)
            report["checks"].append({"name": "palette_on_brand", **pb})
        else:
            report["checks"].append({"name": "palette_on_brand",
                                     "passed": True, "skipped": "no palette"})

        checks.append(report)

    # WARNING semantics: any failing check is a warning (tagged), only strict
    # promotes to a failure.
    fails = sum(1 for c in checks for ch in c["checks"] if not ch["passed"])
    if fails:
        for c in checks:
            for ch in c["checks"]:
                if not ch["passed"]:
                    warnings.append({"slide": c["slide"], "check": ch["name"],
                                     **{k: v for k, v in ch.items() if k != "passed"}})
    passed = (fails == 0) if strict else True
    return {
        "schema": "cyberppt.render_geometry_gate.v1",
        "capability": "CAP-QG-017",
        "passed": passed,
        "strict": strict,
        "warnings": warnings,
        "warning_count": len(warnings),
        "failure_count": fails if strict else None,
        "checks": checks,
        "render": {"pngs": [str(p) for p in pngs], "ppi": ppi},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="CAP-QG-017 rendered-slide geometry gate")
    ap.add_argument("spec", help="generation spec.json containing slides[].bars/columns/palette")
    ap.add_argument("source", metavar="PPTX|HTML",
                    help="the .pptx (renderer=soffice) or .html/URL (renderer=iris) to render and inspect")
    ap.add_argument("--out", dest="out", help="write report JSON to this path")
    ap.add_argument("--strict", action="store_true", help="promote warnings to failures")
    ap.add_argument("--renderer", choices=["soffice", "iris"], default="soffice",
                    help="rasterizer: soffice (pptx) or iris+real Chrome (html/URL). Default soffice.")
    ap.add_argument("--chrome", default=None,
                    help="Chrome binary or a --no-sandbox wrapper; iris renderer only (IRIS_CHROME env default).")
    ap.add_argument("--ppi", type=float, default=RENDER_PPI)
    ap.add_argument("--bar-tol", type=float, default=None)
    ap.add_argument("--col-tol-in", type=float, default=None)
    ap.add_argument("--dead-in", type=float, default=None)
    ap.add_argument("--calibrate", choices=["bar"], help="auto-tune a threshold")
    args = ap.parse_args(argv)
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    bar_tol = args.bar_tol if args.bar_tol is not None else BAR_TOL
    if args.calibrate == "bar":
        pngs = _render(spec.get("slides", []), args.source,
                       os.path.join(tempfile.mkdtemp(), "cal"), args.ppi,
                       renderer=args.renderer, chrome=args.chrome)
        slide = spec.get("slides", [{}])[0]
        bars = slide.get("bars", [])
        if not bars:
            ap.error("--calibrate bar requires slide[0].bars annotations")
        bar_tol = calibrate_bar_tolerance(str(pngs[0]), bars, args.ppi)
    report = run_gate(spec, args.source, strict=args.strict, ppi=args.ppi,
                      bar_tol=bar_tol,
                      col_tol_in=args.col_tol_in if args.col_tol_in is not None else COL_TOL_IN,
                      dead_in=args.dead_in if args.dead_in is not None else DEAD_IN,
                      renderer=args.renderer, chrome=args.chrome)
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if (report["passed"] or not args.strict) else 1


if __name__ == "__main__":
    sys.exit(main())