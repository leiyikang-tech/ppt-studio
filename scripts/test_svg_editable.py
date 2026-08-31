#!/usr/bin/env python3
"""Tests for svg_pptx_editable.py — SVG→editable native PPTX shapes.

Verifies that a diagram/infographic SVG compiles into native editable
`p:sp` shapes (freeform/rect + text runs) rather than rasterized pictures,
and that the assembled deck is a structurally valid, openable PPTX.
"""

from __future__ import annotations

import importlib.util
import os
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent

_spec = importlib.util.spec_from_file_location("svg_pptx_editable", _SCRIPTS / "svg_pptx_editable.py")
svgpptx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(svgpptx)

# formidable: import pptx_media which the module depends on
_mp = importlib.util.spec_from_file_location("pptx_media", _SCRIPTS / "pptx_media.py")
_mpmod = importlib.util.module_from_spec(_mp)
_mp.loader.exec_module(_mpmod)
svgpptx.EMU = _mpmod.EMU
svgpptx._MASTER = _mpmod._MASTER
svgpptx._LAYOUT = _mpmod._LAYOUT
svgpptx._THEME = _mpmod._THEME

SAMPLE = """<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">
<rect x="40" y="40" width="400" height="200" rx="12" fill="#1d4ed8"/>
<circle cx="700" cy="140" r="60" fill="#f472b6"/>
<line x1="900" y1="80" x2="1100" y2="80" stroke="#38bdf8" stroke-width="3"/>
<path d="M 1200 100 L 1300 180 Z" fill="#a78bfa"/>
<text x="100" y="100" font-size="28" fill="#f8fafc" font-weight="bold">标题</text>
</svg>"""


class TestCompileShapes(unittest.TestCase):
    def test_all_element_types_compiled(self):
        shapes = svgpptx.compile_svg_to_shapes(SAMPLE)
        self.assertGreaterEqual(len(shapes), 5)  # rect + ellipse + line + path + text

    def test_rect_becomes_editable_prstGeom(self):
        shapes = svgpptx.compile_svg_to_shapes(SAMPLE)
        rect_sp = next(s for s in shapes if 'roundRect' in s)
        self.assertIn('<a:prstGeom prst="roundRect"', rect_sp)
        self.assertIn('val="1D4ED8"', rect_sp)  # fill preserved (OOXML, no #)

    def test_circle_becomes_ellipse(self):
        shapes = svgpptx.compile_svg_to_shapes(SAMPLE)
        self.assertTrue(any('<a:prstGeom prst="ellipse"' in s for s in shapes))

    def test_line_becomes_freeform(self):
        shapes = svgpptx.compile_svg_to_shapes(SAMPLE)
        line_sp = next(s for s in shapes if '<a:custGeom' in s)
        self.assertIn('<a:lnTo>', line_sp)

    def test_text_becomes_editable_text_run(self):
        shapes = svgpptx.compile_svg_to_shapes(SAMPLE)
        text_sps = [s for s in shapes if '<a:t>' in s]
        self.assertTrue(text_sps)
        self.assertIn("标题", text_sps[0])

    def test_self_closed_and_closed_elements_both_parsed(self):
        svg = '<svg width="100" height="100"><rect x="0" y="0" width="10" height="10" fill="#000"/><text x="5" y="5" font-size="8" fill="#fff">hi</text></svg>'
        shapes = svgpptx.compile_svg_to_shapes(svg)
        kinds = []
        for s in shapes:
            if '<a:t>' in s:
                kinds.append("text")
            else:
                kinds.append("shape")
        self.assertIn("text", kinds)
        self.assertGreaterEqual(len([k for k in kinds if k == "shape"]), 1)

    def test_scale_applies_to_coordinates(self):
        shapes_1x = svgpptx.compile_svg_to_shapes(SAMPLE, scale=1)
        shapes_10x = svgpptx.compile_svg_to_shapes(SAMPLE, scale=10)
        # first rect off-x at 1x should be 40, at 10x 400
        x1 = re.search(r'<a:off x="(\d+)"', shapes_1x[0]).group(1)
        x10 = re.search(r'<a:off x="(\d+)"', shapes_10x[0]).group(1)
        self.assertEqual(int(x1) * 10, int(x10))


def _have_pptx() -> bool:
    try:
        import pptx  # noqa: F401
        return True
    except Exception:
        return False


class TestBuildEditableDeck(unittest.TestCase):
    def _build(self, n=1):
        shapes = svgpptx.compile_svg_to_shapes(SAMPLE)
        tmp = tempfile.mkdtemp()
        out = str(Path(tmp) / "deck.pptx")
        result = svgpptx.build_editable_deck([{"shapes": shapes}] * n, out)
        return out, result

    def test_build_creates_file_with_slides(self):
        out, r = self._build(2)
        self.assertTrue(os.path.exists(out))
        self.assertEqual(r["slides"], 2)
        self.assertGreater(r["shapes"], 0)

    def test_zip_contains_ooxml_skeleton(self):
        out, _ = self._build()
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
        for part in ["[Content_Types].xml", "ppt/presentation.xml", "ppt/slides/slide1.xml",
                     "ppt/slideMasters/slideMaster1.xml", "ppt/slideLayouts/slideLayout1.xml",
                     "ppt/theme/theme1.xml"]:
            self.assertIn(part, names, f"missing {part}")

    def test_no_media_pictures(self):
        out, _ = self._build()
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
        self.assertFalse(any("ppt/media/" in n for n in names))
        xml = ""
        with zipfile.ZipFile(out) as z:
            xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
        self.assertNotIn("<p:pic>", xml)

    @unittest.skipUnless(_have_pptx(), "python-pptx oracle not installed")
    def test_python_pptx_reads_native_shapes_not_pictures(self):
        from pptx import Presentation  # noqa: PLC0415
        out, _ = self._build()
        p = Presentation(out)
        slide = p.slides[0]
        pictures = [s for s in slide.shapes if s.shape_type == 13]
        self.assertEqual(pictures, [])
        self.assertGreater(len(slide.shapes), 0)

    @unittest.skipUnless(_have_pptx(), "python-pptx oracle not installed")
    def test_text_is_editable_run(self):
        from pptx import Presentation  # noqa: PLC0415
        out, _ = self._build()
        p = Presentation(out)
        slide = p.slides[0]
        texts = [s.text_frame.text for s in slide.shapes if s.has_text_frame]
        self.assertTrue(any("标题" in t for t in texts))


class TestBuildFromSvgFiles(unittest.TestCase):
    def test_build_from_svg_string(self):
        tmp = tempfile.mkdtemp()
        out = str(Path(tmp) / "deck.pptx")
        r = svgpptx.build_editable_from_svg_files([{"svg": SAMPLE}], out)
        self.assertTrue(os.path.exists(out))
        self.assertEqual(r["slides"], 1)
        self.assertGreater(r["shapes"], 0)


class TestFusionEnhancements(unittest.TestCase):
    """Polygon/polyline + CSS-var color + opacity (M0 bridge enhancements)."""

    def test_polygon_compiled_to_custGeom(self):
        svg = ('<svg width="200" height="200">'
               '<polygon points="10,10 190,10 100,180" fill="#f472b6"/></svg>')
        shapes = svgpptx.compile_svg_to_shapes(svg)
        poly = next(s for s in shapes if 'name="polygon' in s)
        self.assertIn("<a:custGeom", poly)
        self.assertIn("<a:pt x=", poly)

    def test_css_var_resolved_when_table_provided(self):
        svg = ('<svg width="100" height="100">'
               '<rect x="0" y="0" width="50" height="50" fill="var(--brand)"/></svg>')
        # without table, var() is unresolved -> fallback fill (94A3B8)
        bare = svgpptx.compile_svg_to_shapes(svg)
        self.assertTrue(any('val="94A3B8"' in sh for sh in bare))
        # with table, resolves to the real hex (keys carry the `--` prefix)
        shaped = svgpptx.compile_svg_to_shapes(svg, css_vars={"--brand": "#1d4ed8"})
        self.assertTrue(any('val="1D4ED8"' in sh for sh in shaped))

    def test_opacity_emits_alpha(self):
        svg = ('<svg width="100" height="100">'
               '<rect x="0" y="0" width="50" height="50" fill="#1d4ed8" opacity="0.5"/></svg>')
        shapes = svgpptx.compile_svg_to_shapes(svg)
        self.assertIn("<a:alpha val=", "".join(shapes))

    def test_extract_css_vars_from_html(self):
        css = svgpptx.extract_css_vars("<style>:root{--a:#2B8CC4; --b:#f00}</style>")
        self.assertEqual(css.get("--a"), "#2B8CC4")
        self.assertEqual(css.get("--b"), "#f00")


if __name__ == "__main__":
    unittest.main()