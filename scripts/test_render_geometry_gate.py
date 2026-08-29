#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for render_geometry_gate.py (CAP-QG-017).

Uses a *synthetic* render (Pillow-drawn) so bar/column assertions are
deterministic and do not require LibreOffice. The pure measurement helpers
(extract_bar_extents, check_column_balance, check_dead_band, check_palette)
are tested against hand-built images where the expected geometry is known by
construction.
"""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).with_name("render_geometry_gate.py")


def load_gate():
    spec = importlib.util.spec_from_file_location("render_geometry_gate", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def draw_bars(path, cells):
    """Draw accent bars with known proportional widths on a light canvas.

    `cells`: [{x, y, w, bar_h, data}] in inches, canvas 13.333x7.5.
    The bar for each cell spans [x, x + w*data/max(data)) and is drawn in a
    dark accent; the track (light gray) spans the full w. Returns max(data).
    """
    from PIL import Image
    PPI = 96
    im = Image.new("RGB", (int(13.333 * PPI), int(7.5 * PPI)), (247, 246, 240))
    px = im.load()
    maxd = max(c["data"] for c in cells) or 1
    for c in cells:
        bx, by = int(c["x"] * PPI), int(c["y"] * PPI)
        bw = int(c["w"] * PPI)
        bh = int(c.get("bar_h", 0.10) * PPI)
        for yy in range(by, by + bh):
            for x in range(bx, bx + bw):
                px[x, yy] = (216, 222, 231)  # track
        wid = int(bw * c["data"] / maxd)
        for yy in range(by, by + bh):
            for x in range(bx, bx + wid):
                px[x, yy] = (0, 0, 155)  # accent
    im.save(path)
    return maxd


class TestExtractBarExtents(unittest.TestCase):
    def test_proportional_widths_measured(self):
        g = load_gate()
        cells = [
            {"x": 0.5, "y": 2.0, "w": 4.0, "data": 16},
            {"x": 0.5, "y": 2.5, "w": 4.0, "data": 8},
            {"x": 0.5, "y": 3.0, "w": 4.0, "data": 2},
        ]
        with tempfile.TemporaryDirectory() as t:
            png = str(Path(t) / "bars.png")
            maxd = draw_bars(png, cells)
            bars = cells
            meas = g.extract_bar_extents(png, bars, 96)
        self.assertEqual(maxd, 16)
        self.assertEqual(len(meas), 3)
        self.assertTrue(all(m["measurable"] for m in meas))
        m0, m1, m2 = meas
        self.assertAlmostEqual(m0["width_in"], 4.0, delta=0.05)   # 16/16
        self.assertAlmostEqual(m1["width_in"], 2.0, delta=0.05)   # 8/16
        self.assertAlmostEqual(m2["width_in"], 0.5, delta=0.05)   # 2/16

    def test_unmeasurable_when_no_accent(self):
        g = load_gate()
        cells = [{"x": 0.5, "y": 2.0, "w": 4.0, "data": 16}]
        with tempfile.TemporaryDirectory() as t:
            from PIL import Image
            png = str(Path(t) / "blank.png")
            Image.new("RGB", (1280, 720), (247, 246, 240)).save(png)
            meas = g.extract_bar_extents(png, cells, 96)
        self.assertFalse(meas[0]["measurable"])


class TestColumnBalance(unittest.TestCase):
    def test_balanced_columns_pass(self):
        g = load_gate()
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            png = str(Path(t) / "bal.png")
            im = Image.new("RGB", (1280, 720), (247, 246, 240))
            px = im.load()
            # content in all three columns ending near y=6.0in (576px)
            for col in (100, 470, 900):  # px centers of 3 cols
                for x in range(col, col + 60):
                    for y in range(400, 576):
                        px[x, y] = (16, 16, 16)
            im.save(png)
            slide = {"columns": [{"name": "a", "x": 0.5, "w": 4.0},
                                 {"name": "b", "x": 4.66, "w": 4.0},
                                 {"name": "c", "x": 8.82, "w": 4.0}]}
            r = g.check_column_balance(png, slide, 96, footer_top_in=6.5)
        self.assertTrue(r["passed"], r)

    def test_jagged_columns_fail(self):
        g = load_gate()
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            png = str(Path(t) / "jag.png")
            im = Image.new("RGB", (1280, 720), (247, 246, 240))
            px = im.load()
            # col1 short (ends 450px), col2/col3 long (ends 576px)
            for x in range(100, 160):
                for y in range(400, 460):
                    px[x, y] = (16, 16, 16)
            for x in range(470, 530):
                for y in range(400, 576):
                    px[x, y] = (16, 16, 16)
            for x in range(900, 960):
                for y in range(400, 576):
                    px[x, y] = (16, 16, 16)
            im.save(png)
            slide = {"columns": [{"name": "a", "x": 0.5, "w": 4.0},
                                 {"name": "b", "x": 4.66, "w": 4.0},
                                 {"name": "c", "x": 8.82, "w": 4.0}]}
            r = g.check_column_balance(png, slide, 96, footer_top_in=6.5, col_tol_in=0.15)
        self.assertFalse(r["passed"])


class TestDeadBand(unittest.TestCase):
    def test_large_gap_flagged(self):
        g = load_gate()
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            png = str(Path(t) / "dead.png")
            im = Image.new("RGB", (1280, 720), (247, 246, 240))
            px = im.load()
            # col1 has content only up to 300px, then empty until footer -> dead band
            for x in range(100, 160):
                for y in range(200, 300):
                    px[x, y] = (16, 16, 16)
            im.save(png)
            slide = {"columns": [{"name": "a", "x": 0.5, "w": 4.0}]}
            r = g.check_dead_band(png, slide, 96, dead_in=0.55, footer_top_in=6.5)
        self.assertFalse(r["passed"])


class TestPaletteOnBrand(unittest.TestCase):
    def test_off_brand_detected(self):
        g = load_gate()
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            png = str(Path(t) / "pal.png")
            im = Image.new("RGB", (1280, 720), (247, 246, 240))
            px = im.load()
            # put a bright off-brand pink in the middle
            for x in range(500, 700):
                for y in range(200, 400):
                    px[x, y] = (255, 0, 150)
            im.save(png)
            palette = {"bg": "#F7F6F0", "accent": "#00009B"}
            r = g.check_palette_on_brand(png, palette, tol=24)
        self.assertFalse(r["passed"])
        self.assertTrue(any("F" in o["color"] for o in r["off_brand"]))


class TestCalibrate(unittest.TestCase):
    def test_calibrate_returns_positive_tolerance(self):
        g = load_gate()
        cells = [{"x": 0.5, "y": 2.0, "w": 4.0, "data": 16},
                 {"x": 0.5, "y": 2.5, "w": 4.0, "data": 8}]
        with tempfile.TemporaryDirectory() as t:
            png = str(Path(t) / "b.png")
            draw_bars(png, cells)
            tol = g.calibrate_bar_tolerance(png, cells, 96)
        self.assertGreater(tol, 0.0)
        self.assertLessEqual(tol, 0.5)


class TestIrisRenderer(unittest.TestCase):
    """renderer=iris (real Chrome) path. Requires iris binary + a Chrome that
    can launch (root containers need a --no-sandbox wrapper via IRIS_CHROME).
    Branches on availability like the engine-dependent media tests."""

    @staticmethod
    def _spec_and_html():
        import json
        spec = {"slides": [{"bars": [
            {"label": "A", "x": 0.5, "y": 1.2, "w": 4.0, "data": 90},
            {"label": "B", "x": 0.5, "y": 2.2, "w": 4.0, "data": 40},
            {"label": "C", "x": 0.5, "y": 3.2, "w": 4.0, "data": 70},
        ]}]}
        html = ("<!doctype html><html><head><meta charset='utf-8'><style>"
                "html,body{margin:0;background:#fff;width:1280px;height:720px}"
                ".bar{position:absolute;left:48px;height:12px;background:#1f2937}"
                "#bA{top:115px;width:384px}#bB{top:211px;width:171px}#bC{top:307px;width:299px}"
                "</style></head><body>"
                "<div id='bA' class='bar'></div><div id='bB' class='bar'></div>"
                "<div id='bC' class='bar'></div></body></html>")
        return spec, html

    def test_iris_renderer_measures_real_bars(self):
        import json, os, shutil
        g = load_gate()
        if not (os.environ.get("IRIS_BIN") or shutil.which("iris")):
            self.skipTest("iris binary not available")
        spec, html = self._spec_and_html()
        with tempfile.TemporaryDirectory() as t:
            html_path = Path(t) / "slide.html"
            html_path.write_text(html, encoding="utf-8")
            png = g.render_html(str(html_path), str(Path(t) / "out.png"), 96)[0]
            meas = g.extract_bar_extents(str(png), spec["slides"][0]["bars"], 96)
        self.assertTrue(all(m["measurable"] for m in meas))
        for m in meas:
            self.assertAlmostEqual(m["width_in"], m["expected_in"], delta=0.05)

    def test_iris_renderer_full_gate_strict_passes(self):
        import json, os, shutil
        g = load_gate()
        if not (os.environ.get("IRIS_BIN") or shutil.which("iris")):
            self.skipTest("iris binary not available")
        spec, html = self._spec_and_html()
        with tempfile.TemporaryDirectory() as t:
            html_path = Path(t) / "slide.html"
            html_path.write_text(html, encoding="utf-8")
            rep = g.run_gate(spec, str(html_path), renderer="iris", strict=True)
        self.assertTrue(rep["passed"])
        self.assertEqual(rep["failure_count"], 0)
        self.assertEqual(rep["render"]["pngs"][0].split("/")[-1], "slide-1.png")


if __name__ == "__main__":
    unittest.main()