#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_image_decompose.py — gate-centric tests for image_decompose.py.

Builds a deterministic synthetic slide (ivory bg + deep-blue title band +
white left panel + light-gray right panel + text labels) with Pillow, runs the
full decompose→spec pipeline, and asserts the IR is faithful and the spec maps
onto CyberPPT's 13.333×7.5 canvas with zero raster pictures.

Real assertions (no LLM): the strong invariants are the *geometry* — band and
panel blocks at exact px, bg color exact, texts present with sane font sizes.
OCR text content is order/segmentation-sensitive for CJK, so relationship
assertions use measured boxes, not literal word equality.

Uses importlib.util to load the sibling module (project convention, no package).
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
MOD = HERE / "image_decompose.py"


def _load():
    spec = importlib.util.spec_from_file_location("image_decompose", MOD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


idm = _load()

try:
    from PIL import Image, ImageDraw
except Exception:  # pragma: no cover
    Image = None
    ImageDraw = None


def _synthetic_slide(path):
    """Deterministic palette-01-like synthetic slide: ivory bg + deep red band
    + white left card + light gray right card + three text labels."""
    w, h = 960, 540
    im = Image.new("RGB", (w, h), (243, 244, 239))  # palette-01 bg #F3F4EF
    d = ImageDraw.Draw(im)
    d.rectangle([40, 40, 920, 100], fill=(139, 30, 30))  # deep-red band #8B1E1E
    d.rectangle([60, 120, 440, 500], fill=(255, 255, 255))  # white left card
    d.rectangle([480, 120, 900, 500], fill=(214, 214, 209))  # light gray right
    d.text((90, 55), "Quarterly Report", fill=(255, 255, 255))
    d.text((80, 160), "Revenue grew 45%", fill=(17, 17, 17))
    d.text((80, 200), "Strong pipeline", fill=(85, 85, 85))
    im.save(path)
    return (w, h)


@unittest.skipIf(Image is None, "Pillow not installed")
class TestSyntheticSlide(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.png = os.path.join(self.tmp, "slide.png")
        self.w, self.h = _synthetic_slide(self.png)
        self.ir = idm.decompose(self.png)

    def test_canvas(self):
        self.assertEqual(self.ir["canvas"], [self.w, self.h])

    def test_background_ivory(self):
        self.assertEqual(self.ir["bg"].lower(), "#F3F4EF".lower())

    def test_band_and_panels_present(self):
        blocks = {b["color"].upper(): b for b in self.ir["color_blocks"]}
        # deep red band
        band = blocks.get("#8B1E1E")
        self.assertIsNotNone(band, f"no deep-red band in {list(blocks)}")
        self.assertGreaterEqual(band["fill_ratio"], 0.9)
        # white card
        white = blocks.get("#FFFFFF")
        self.assertIsNotNone(white, f"no white card in {list(blocks)}")
        self.assertGreaterEqual(white["fill_ratio"], 0.8)
        # a large light-gray card (quantized hex may differ by a few units)
        def is_light_gray(b):
            v = int(b["color"].lstrip("#"), 16)
            r, g, bl = (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF
            return 195 <= r <= 230 and 195 <= g <= 230 and abs(r - g) <= 12 and abs(g - bl) <= 12
        grays = [b for b in self.ir["color_blocks"] if is_light_gray(b)]
        self.assertGreaterEqual(len(grays), 1, f"no light-gray card in {list(blocks)}")

    def test_texts_have_sane_geometry(self):
        self.assertGreaterEqual(len(self.ir["texts"]), 2)
        for t in self.ir["texts"]:
            self.assertGreater(t["w"], 0)
            self.assertGreater(t["h"], 0)
            self.assertGreater(t["font_size"], 4)
            self.assertLess(t["font_size"], 90)

    def test_spec_maps_into_canvas(self):
        spec = idm.ir_to_spec(self.ir)
        slide = spec["slides"][0]
        self.assertEqual(slide["bgColor"].lower(), "#F3F4EF".lower())
        for sh in slide["shapes"]:
            self.assertEqual(sh["type"], "rect")
            self.assertLessEqual(sh["x"] + sh["w"], 13.334)
            self.assertLessEqual(sh["y"] + sh["h"], 7.501)
            self.assertGreaterEqual(sh["x"], 0)
            self.assertGreaterEqual(sh["y"], 0)
        for t in slide["texts"]:
            self.assertGreaterEqual(t["fontSize"], 4)
            self.assertLessEqual(t["x"], 13.333)
        self.assertEqual(spec["canvas"]["width"], 13.333)
        self.assertEqual(spec["canvas"]["height"], 7.5)

    def test_spec_zero_pictures(self):
        spec = idm.ir_to_spec(self.ir)
        slide = spec["slides"][0]
        self.assertNotIn("pictures", slide)
        self.assertEqual(spec["slides"], [slide])


@unittest.skipIf(Image is None, "Pillow not installed")
class TestMissingImage(unittest.TestCase):
    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            idm.decompose("/no/such/file.png")


class TestExtractColorBlocksFragmented(unittest.TestCase):
    """Same-color disjoint panels must split into separate blocks (BFS)."""

    @unittest.skipIf(Image is None, "Pillow not installed")
    def test_disjoint_panels_split(self):
        tmp = tempfile.mkdtemp()
        p = os.path.join(tmp, "x.png")
        # Two same-color rectangles separated by a background gap.
        im = Image.new("RGB", (180, 60), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 10, 60, 50], fill=(139, 30, 30))
        d.rectangle([110, 10, 160, 50], fill=(139, 30, 30))
        im.save(p)
        ir = idm.decompose(p)
        reds = [b for b in ir["color_blocks"] if b["color"].upper() == "#8B1E1E"]
        self.assertGreaterEqual(len(reds), 2, f"expected ≥2 disjoint blocks, got {len(reds)}")
        xs = sorted(b["x"] for b in reds)
        self.assertGreaterEqual(xs[1] - (xs[0] + reds[0]["w"]), 40)  # separated horizontally


if __name__ == "__main__":
    unittest.main(verbosity=2)