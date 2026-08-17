#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
image_decompose.py — Image → editable-PPTX decomposition engine.

Given a screenshot of a slide/deck (PNG/JPEG), decompose it into a structured
intermediate representation (IR) that a PPTX emitter (CyberPPT's PptxGenJS
generator) can rebuild as *native editable* shapes — NOT a raster picture.

The decomposition is fully deterministic (no LLM in the loop):

  1. Background color  — corner-color flood fill from all border pixels
     (the color that paints the whole slide is what bg tiles assume).
  2. OCR text blocks   — system `tesseract` TSV output (left/top/width/height/
     conf/text) grouped into text lines; per-line bbox + derived font size.
  3. Color blocks      — after masking out text pixels, quantize the remaining
     foreground into flat-colored rectangles (fill_ratio gate rejects text
     fragments / anti-aliased seams).
  4. IR JSON           — `{canvas, bg, color_blocks[], texts[]}` in source px.
  5. IR → spec.json    — map px onto CyberPPT's 13.333×7.5 in canvas: bg→
     slide bgColor, color_blocks→native `shapes[] rect`, texts→native
     `texts[]` (editable textboxes). Feed the result to `cyberppt-gen.mjs`.

Stdlib-only runtime (argparse/json/subprocess/shutil/deque). Image I/O uses
Pillow (OPTIONAL, same as measure_blueprint.py). OCR uses the system
`tesseract` binary via subprocess — no Python OCR package required.

IR is the single source of truth and is validated by
`test_image_decompose.py` before any PPTX emission.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections import deque
from pathlib import Path

CANVAS_W_IN = 13.333
CANVAS_H_IN = 7.5
FONT_DPI = 96.0  # per-line font size = bbox_height_px * 72 / 96
COLOR_TOLERANCE = 10  # squared-distance tolerance for background flood fill
BLOCK_MIN_AREA_PX = 600  # ignore color regions smaller than this
BLOCK_FILL_RATIO = 0.6  # a color region must fill ≥ this share of its bbox
OCR_MIN_CONF = 30.0  # drop Tesseract words below this confidence


def _load_pil():
    """Import PIL lazily (optional dependency)."""
    try:
        from PIL import Image
    except Exception:  # pragma: no cover - depends on optional Pillow
        sys.exit("Pillow is required for image decomposition (pip install Pillow)")
    return Image


def extract_background(im):
    """Flood-fill from border pixels within COLOR_TOLERANCE of the corner color.

    Returns (foreground_rgba: Image, bg_rgb: (int,int,int)). Interior regions
    matching the background color are preserved (not filled), so we return the
    raw bg color, not the painted mask.
    """
    from PIL import Image as _PILImage

    Image = _PILImage
    w, h = im.size
    px = im.load()
    corners = [(1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2)]
    cr = sum(px[x, y][0] for x, y in corners) // 4
    cg = sum(px[x, y][1] for x, y in corners) // 4
    cb = sum(px[x, y][2] for x, y in corners) // 4
    bg = (cr, cg, cb)

    tol2 = COLOR_TOLERANCE * COLOR_TOLERANCE

    def is_bg(x, y):
        r, g, b = px[x, y]
        return (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2 <= tol2

    mask = bytearray(w * h)
    seen = bytearray(w * h)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            i = y * w + x
            if not seen[i] and is_bg(x, y):
                seen[i] = 1
                mask[i] = 1
                dq.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            i = y * w + x
            if not seen[i] and is_bg(x, y):
                seen[i] = 1
                mask[i] = 1
                dq.append((x, y))
    while dq:
        x, y = dq.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                i = ny * w + nx
                if not seen[i]:
                    seen[i] = 1
                    if is_bg(nx, ny):
                        mask[i] = 1
                        dq.append((nx, ny))

    alpha = bytearray(w * h)
    for i in range(w * h):
        alpha[i] = 0 if mask[i] else 255
    fg = im.convert("RGBA")
    fg.putalpha(Image.frombytes("L", (w, h), bytes(alpha)))
    return fg, bg


def run_ocr(im, lang="eng+chi_sim"):
    """Run system tesseract on the image, return TSV rows as list of dicts.

    Uses `tesseract <tmpfile> stdout <lang> tsv` via subprocess. Raises
    RuntimeError if the tesseract binary is unavailable.
    """
    exe = shutil.which("tesseract")
    if not exe:
        raise RuntimeError("tesseract binary not found on PATH")
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = tf.name
    try:
        im.save(tmp)
        proc = subprocess.run(
            [exe, tmp, "stdout", "-l", lang, "tsv"],
            capture_output=True, text=True, timeout=180,
        )
    finally:
        Path(tmp).unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(f"tesseract failed: {proc.stderr[:300]}")

    rows = []
    for lineno, line in enumerate(proc.stdout.splitlines()):
        if lineno == 0:
            continue
        parts = line.split("\t")
        if len(parts) < 12:
            continue
        try:
            level = int(parts[0])
            conf = float(parts[10])
            text = parts[11]
        except ValueError:
            continue
        if level != 5 or not text.strip():
            continue
        left, top, width, height = int(parts[6]), int(parts[7]), int(parts[8]), int(parts[9])
        rows.append({
            "left": left, "top": top, "width": width, "height": height,
            "conf": conf, "text": text,
        })
    return rows


def ocr_text_lines(im, lang="eng+chi_sim"):
    """Group tesseract word rows into text lines; return list of dicts:
    {x, y, w, h, text, font_size, conf}. Word bboxes are merged by vertical
    overlap + horizontal gap into reading lines."""
    rows = [r for r in run_ocr(im, lang) if r["conf"] >= OCR_MIN_CONF]
    if not rows:
        return []
    rows.sort(key=lambda r: (r["top"], r["left"]))

    lines = []
    cur = None
    for r in rows:
        top, left, bott, right = r["top"], r["left"], r["top"] + r["height"], r["left"] + r["width"]
        if cur is None:
            cur = [top, left, right, bott, r["text"], r["conf"]]
            continue
        c_top, c_left, c_right, c_bott, c_text, c_conf = cur
        c_cy = (c_top + c_bott) / 2
        r_cy = (top + bott) / 2
        v_overlap = c_bott >= top and bott >= c_top
        if v_overlap and abs(c_cy - r_cy) <= max(10, (c_bott - c_top) * 0.6):
            if left <= c_right + max(24, (c_bott - c_top) * 4):
                cur = [
                    min(c_top, top), c_left, max(c_right, right), max(c_bott, bott),
                    c_text + " " + r["text"], min(c_conf, r["conf"]),
                ]
                continue
        lines.append(cur)
        cur = [top, left, right, bott, r["text"], r["conf"]]
    if cur:
        lines.append(cur)

    result = []
    for top, left, right, bott, text, conf in lines:
        h = bott - top
        result.append({
            "x": left, "y": top, "w": right - left, "h": h,
            "text": text.strip(), "font_size": round(h * 72 / FONT_DPI, 1),
            "conf": round(conf, 1),
        })
    return result


def _connected_blocks(mask, min_area):
    """BFS connected components of a boolean mask; yield (ymin,ymax,xmin,xmax,area).
    Skips components smaller than min_area. Only the largest in each region is
    kept via the selector below (caller applies fill-ratio gate)."""
    import numpy as np

    h, w = mask.shape
    seen = np.zeros((h, w), dtype=bool)
    ys, xs = np.nonzero(mask)
    dq = deque()
    out = []
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        dq.append((y0, x0))
        comp = []
        ymin = ymax = y0
        xmin = xmax = x0
        while dq:
            y, x = dq.popleft()
            comp.append((y, x))
            ymin = min(ymin, y); ymax = max(ymax, y)
            xmin = min(xmin, x); xmax = max(xmax, x)
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and mask[ny, nx]:
                    seen[ny, nx] = True
                    dq.append((ny, nx))
        area = len(comp)
        if area >= min_area:
            out.append((ymin, ymax, xmin, xmax, area))
    return out


def extract_color_blocks(fg, bg, texts=()):
    """From the foreground (background already knocked out), find flat-colored
    rectangles. Text regions (from OCR) are excluded from the fill-ratio gate so
    text inside a colored panel does not fragment it into a non-rectangle.
    Uses BFS connected components so disjoint same-color panels (e.g. a left and
    right card of identical fill) are reported separately, not merged."""
    import numpy as np

    arr = np.array(fg)
    if arr.ndim != 3 or arr.shape[2] != 4:
        return []
    h, w, _ = arr.shape
    opaque = arr[:, :, 3] > 128
    rgb = arr[:, :, :3]

    text_mask = np.zeros((h, w), dtype=bool)
    for t in texts:
        x0, y0, x1, y1 = t["x"], t["y"], t["x"] + t["w"], t["y"] + t["h"]
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(w, int(x1)), min(h, int(y1))
        if x1 > x0 and y1 > y0:
            text_mask[y0:y1, x0:x1] = True

    quant = (rgb // 15) * 15
    flat_view = quant.reshape(-1, 3).view(np.dtype([("rgb", quant.dtype, (3,))])).reshape(-1)
    uniq_colors, inverse = np.unique(flat_view, return_inverse=True)
    labels = inverse.reshape(h, w)

    blocks = []
    for cid in np.unique(labels):
        m = (labels == cid) & opaque & ~text_mask
        if int(m.sum()) < BLOCK_MIN_AREA_PX:
            continue
        for ymin, ymax, xmin, xmax, area in _connected_blocks(m, BLOCK_MIN_AREA_PX):
            bbox_area = (xmax - xmin + 1) * (ymax - ymin + 1)
            if bbox_area == 0:
                continue
            fill = area / bbox_area
            if fill < BLOCK_FILL_RATIO:
                continue
            med = np.median(rgb[ymin:ymax + 1, xmin:xmax + 1][m[ymin:ymax + 1, xmin:xmax + 1]], axis=0).astype(int)
            blocks.append({
                "x": int(xmin), "y": int(ymin),
                "w": int(xmax - xmin + 1), "h": int(ymax - ymin + 1),
                "color": "#%02X%02X%02X" % tuple(med),
                "fill_ratio": round(float(fill), 2),
                "area_px": area,
            })
    blocks.sort(key=lambda b: -b["area_px"])
    return blocks


def decompose(image_path, lang="eng+chi_sim"):
    """Full pipeline: image → IR dict {canvas, bg, color_blocks, texts}."""
    Image = _load_pil()
    im = Image.open(image_path).convert("RGB")
    w, h = im.size
    fg, bg = extract_background(im)
    bgr, bgg, bgb = bg
    texts = ocr_text_lines(im, lang)
    color_blocks = extract_color_blocks(fg, bg, texts)
    return {
        "canvas": [w, h],
        "bg": "#%02X%02X%02X" % (bgr, bgg, bgb),
        "color_blocks": color_blocks,
        "texts": texts,
    }


def ir_to_spec(ir):
    """Map IR (px) onto CyberPPT's 13.333×7.5 inch canvas.

    Returns a spec.json dict for `cyberppt-gen.mjs`: bg→slide bgColor,
    color_blocks→native `shapes[]` rects, texts→native `texts[]` textboxes.
    Coordinates are percent-mapped: inch = px / img_dim * canvas_dim.
    """
    cw, ch = ir["canvas"]
    sx = CANVAS_W_IN / cw
    sy = CANVAS_H_IN / ch

    def px2in(x, y, w, h):
        return round(x * sx, 3), round(y * sy, 3), round(w * sx, 3), round(h * sy, 3)

    slide = {"bgColor": ir["bg"], "shapes": [], "texts": []}
    for b in ir["color_blocks"]:
        x, y, w, h = px2in(b["x"], b["y"], b["w"], b["h"])
        slide["shapes"].append({
            "type": "rect", "x": x, "y": y, "w": w, "h": h,
            "fill": b["color"], "line": b["color"],
        })
    for t in ir["texts"]:
        x, y, w, h = px2in(t["x"], t["y"], t["w"], t["h"])
        slide["texts"].append({
            "x": x, "y": y, "w": w, "h": h, "text": t["text"],
            "fontSize": t["font_size"], "color": "#1A1A1A", "valign": "middle",
        })
    return {
        "canvas": {"width": CANVAS_W_IN, "height": CANVAS_H_IN},
        "slides": [slide],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Decompose a slide screenshot into a PPTX-ready IR (editable).")
    parser.add_argument("image", help="path to slide PNG/JPEG")
    parser.add_argument("--out", default=None, help="write IR JSON here (default: stdout)")
    parser.add_argument("--spec", default=None, help="also write PptxGenJS spec.json here")
    parser.add_argument("--lang", default="eng+chi_sim", help="tesseract language (default eng+chi_sim)")
    parser.add_argument("--to-spec", action="store_true", help="emit spec.json only")
    args = parser.parse_args(argv)

    ir = decompose(args.image, args.lang)
    if args.to_spec:
        spec = ir_to_spec(ir)
        out = json.dumps(spec, ensure_ascii=False, indent=2)
    else:
        out = json.dumps(ir, ensure_ascii=False, indent=2)

    if args.spec and not args.to_spec:
        Path(args.spec).write_text(json.dumps(ir_to_spec(ir), ensure_ascii=False, indent=2), encoding="utf-8")
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())