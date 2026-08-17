from __future__ import annotations

import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

import engine_host as eh

SCRIPTS_DIR = Path(__file__).parent


class TestEngineHost(unittest.TestCase):

    def test_engines_available(self):
        for engine in ("folium", "plotly", "manim", "PIL", "node"):
            self.assertTrue(eh.detect(engine)["available"], engine)

    def test_detect_many(self):
        res = eh.detect_many(["folium", "plotly"])
        self.assertIn("folium", res)
        self.assertIn("plotly", res)
        self.assertTrue(all(r["available"] for r in res.values()))

    def test_require_available(self):
        r = eh.require("folium", purpose="choropleth")
        self.assertTrue(r["available"])
        self.assertEqual(r["purpose"], "choropleth")

    def test_require_missing_reports_install(self):
        r = eh.require("definitely_not_a_real_engine", purpose="x")
        self.assertFalse(r["available"])
        self.assertIn("install", r)

    def test_pip_install_rejects_non_python(self):
        r = eh.pip_install("node")
        self.assertFalse(r["ok"])

    def test_embed_pic_ooxml_valid_xml(self):
        xml = eh.embed_pic_ooxml(media_desc="diagram", x_in=1, y_in=1, w_in=6, h_in=4)
        ET.fromstring(xml)
        self.assertIn("<p:pic", xml)
        self.assertIn('cx="5486400"', xml)

    def test_embed_pic_ooxml_emu_coords(self):
        xml = eh.embed_pic_ooxml(media_desc="m", x_in=0.5, y_in=0.5, w_in=3.0, h_in=2.5)
        self.assertIn('x="457200" y="457200"', xml)
        self.assertIn('cx="2743200" cy="2286000"', xml)


if __name__ == "__main__":
    unittest.main()