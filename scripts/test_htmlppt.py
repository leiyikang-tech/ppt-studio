from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom
import zipfile
from contextlib import redirect_stdout
from pathlib import Path


ENGINE_PATH = Path(__file__).with_name("html_ppt_engine.py")
SERVER_PATH = Path(__file__).with_name("mcp_htmlppt.py")
THIRD_PARTY = Path(__file__).parent.parent / "third_party" / "html-ppt"


def load_engine():
    spec = importlib.util.spec_from_file_location("html_ppt_test_engine", ENGINE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_server():
    spec = importlib.util.spec_from_file_location("html_ppt_test_server", SERVER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SERVER_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


def sample_deck():
    return (THIRD_PARTY / "templates" / "full-decks" / "pitch-deck" / "index.html").read_text(encoding="utf-8")


def sample_theme():
    return (THIRD_PARTY / "assets" / "themes" / "corporate-clean.css").read_text(encoding="utf-8")


class TestThemeParsing(unittest.TestCase):
    def test_load_theme_tokens(self):
        eng = load_engine()
        tokens = eng.load_theme(sample_theme())
        self.assertEqual(tokens["bg"], "FFFFFF")
        self.assertEqual(tokens.get("text-1"), "0A2540")
        self.assertIn("accent", tokens)

    def test_load_theme_from_path(self):
        eng = load_engine()
        tokens = eng.load_theme(css_path=str(THIRD_PARTY / "assets" / "themes" / "dracula.css"))
        self.assertEqual(tokens["bg"], "282A36")
        self.assertEqual(tokens.get("text-1"), "F8F8F2")

    def test_empty_theme_uses_defaults(self):
        eng = load_engine()
        tokens = eng.load_theme("")
        self.assertIn("bg", tokens)


class TestDeckParsing(unittest.TestCase):
    def test_parses_slides(self):
        eng = load_engine()
        slides = eng.parse_deck(sample_deck())
        self.assertEqual(len(slides), 10)
        self.assertEqual(slides[1]["title"], "Problem")
        slide2 = slides[1]
        self.assertGreaterEqual(len(slide2["cards"]), 3)
        self.assertTrue(all(c["title"] and c["body"] for c in slide2["cards"]))

    def test_parses_metrics_and_pills(self):
        eng = load_engine()
        slides = eng.parse_deck(sample_deck())
        market = slides[4]
        self.assertGreaterEqual(len(market["metrics"]), 3)
        solution = slides[2]
        self.assertGreaterEqual(len(solution["pills"]), 5)

    def test_cover_slide(self):
        eng = load_engine()
        slides = eng.parse_deck(sample_deck())
        self.assertTrue(slides[0]["center"] or slides[0]["title"] == "Cover")


class TestDeckRendering(unittest.TestCase):
    def test_build_deck_produces_valid_pptx(self):
        eng = load_engine()
        out = tempfile.mktemp(suffix=".pptx")
        result = eng.build_deck(sample_deck(), sample_theme(), out)
        self.assertTrue(os.path.exists(out))
        self.assertEqual(result["slides"], 10)
        self.assertGreater(result["shapes"], 0)
        self.assertEqual(result.get("skipped", []), [])
        self._assert_wellformed_pptx(out, result["slides"])
        os.unlink(out)

    def test_build_deck_dark_theme(self):
        eng = load_engine()
        out = tempfile.mktemp(suffix=".pptx")
        dark = (THIRD_PARTY / "assets" / "themes" / "dracula.css").read_text(encoding="utf-8")
        result = eng.build_deck(sample_deck(), dark, out)
        self.assertEqual(result["slides"], 10)
        self.assertEqual(result.get("skipped", []), [])
        os.unlink(out)

    def test_build_deck_missing_slides_fails(self):
        eng = load_engine()
        with self.assertRaises(ValueError):
            eng.build_deck("<html><body>no slides</body></html>", sample_theme(), tempfile.mktemp(suffix=".pptx"))

    def _assert_wellformed_pptx(self, path, expected_slides):
        z = zipfile.ZipFile(path)
        slides = [n for n in z.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")]
        self.assertEqual(len(slides), expected_slides)
        for n in slides:
            xml.dom.minidom.parseString(z.read(n).decode("utf-8"))


class TestServerRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        srv = load_server()
        expected = {
            "cyberppt_htmlppt_list_themes", "cyberppt_htmlppt_list_decks",
            "cyberppt_htmlppt_theme_spec", "cyberppt_htmlppt_render_deck",
            "cyberppt_htmlppt_render_layout",
        }
        self.assertTrue(expected.issubset(set(srv.TOOLS)))

    def test_capability_ids(self):
        srv = load_server()
        for tool, cap in {
            "cyberppt_htmlppt_list_themes": "CAP-HT-001",
            "cyberppt_htmlppt_list_decks": "CAP-HT-002",
            "cyberppt_htmlppt_render_deck": "CAP-HT-003",
            "cyberppt_htmlppt_theme_spec": "CAP-HT-004",
            "cyberppt_htmlppt_render_layout": "CAP-HT-005",
        }.items():
            self.assertEqual(srv.TOOLS[tool]["capability"], cap)

    def test_schema(self):
        srv = load_server()
        self.assertEqual(srv.SCHEMA, "cyberppt.htmlppt.v1")


class TestServerTools(unittest.TestCase):
    def test_list_themes(self):
        srv = load_server()
        r = srv.IMPL["cyberppt_htmlppt_list_themes"]({})
        self.assertTrue(r["passed"])
        self.assertEqual(r["schema"], "cyberppt.htmlppt.v1")
        self.assertEqual(len(r["detail"]["themes"]), 36)

    def test_theme_spec(self):
        srv = load_server()
        r = srv.IMPL["cyberppt_htmlppt_theme_spec"]({"theme": "swiss-grid"})
        self.assertTrue(r["passed"])
        self.assertEqual(r["detail"]["tokens"]["bg"], "FFFFFF")

    def test_render_deck(self):
        srv = load_server()
        out = tempfile.mktemp(suffix=".pptx")
        r = srv.IMPL["cyberppt_htmlppt_render_deck"](
            {"deck": "pitch-deck", "theme": "corporate-clean", "out": out})
        self.assertTrue(r["passed"], r)
        self.assertEqual(r["detail"]["pictures"], 0)
        self.assertTrue(r["detail"]["editable"])
        self.assertTrue(os.path.exists(out))
        os.unlink(out)

    def test_render_deck_bad_theme_fails(self):
        srv = load_server()
        r = srv.IMPL["cyberppt_htmlppt_render_deck"](
            {"deck": "pitch-deck", "theme": "not-a-real-theme", "out": tempfile.mktemp(suffix=".pptx")})
        self.assertFalse(r["passed"])
        self.assertIn("unknown theme", r["detail"].get("error", ""))

    def test_render_deck_bad_deck_fails(self):
        srv = load_server()
        r = srv.IMPL["cyberppt_htmlppt_render_deck"](
            {"deck": "not-a-deck", "theme": "corporate-clean", "out": tempfile.mktemp(suffix=".pptx")})
        self.assertFalse(r["passed"])

    def test_render_layout(self):
        srv = load_server()
        out = tempfile.mktemp(suffix=".pptx")
        r = srv.IMPL["cyberppt_htmlppt_render_layout"](
            {"layout": "cover", "theme": "corporate-clean", "out": out})
        self.assertTrue(r["passed"], r)
        self.assertTrue(os.path.exists(out))
        os.unlink(out)


class TestDualFormContract(unittest.TestCase):
    def test_list_themes_bit_identical(self):
        inproc = load_server().IMPL["cyberppt_htmlppt_list_themes"]({})
        subproc = call_cli("cyberppt_htmlppt_list_themes", {})
        self.assertEqual(inproc, subproc)

    def test_theme_spec_contract(self):
        inproc = load_server().IMPL["cyberppt_htmlppt_theme_spec"]({"theme": "nord"})
        subproc = call_cli("cyberppt_htmlppt_theme_spec", {"theme": "nord"})
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["schema"], subproc["schema"])

    def test_render_deck_contract(self):
        inproc = load_server().IMPL["cyberppt_htmlppt_render_deck"](
            {"deck": "tech-sharing", "theme": "cyberpunk-neon", "out": "/tmp/contract_deck.pptx"})
        subproc = call_cli("cyberppt_htmlppt_render_deck",
                           {"deck": "tech-sharing", "theme": "cyberpunk-neon", "out": "/tmp/contract_deck2.pptx"})
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["detail"]["slides"], subproc["detail"]["slides"])
        self.assertEqual(inproc["detail"]["shapes"], subproc["detail"]["shapes"])


class TestServeSmoke(unittest.TestCase):
    def test_list_tools(self):
        srv = load_server()
        buf = io.StringIO()
        with redirect_stdout(buf):
            try:
                rc = srv.main(["list-tools"])
            except SystemExit as exc:
                rc = exc.code
        self.assertEqual(rc, 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 5)


class TestGradientFill(unittest.TestCase):
    def test_single_color_is_duplicated(self):
        eng = load_engine()
        xml = eng._gradient_fill(["#00d5ff"])
        self.assertEqual(xml.count("<a:gs "), 2)
        self.assertIn('pos="0"', xml)
        self.assertIn('pos="100000"', xml)

    def test_two_color_backward_compat(self):
        eng = load_engine()
        xml = eng._gradient_fill(["#ff8a3d", "#b74d00"])
        self.assertEqual(xml.count("<a:gs "), 2)
        self.assertIn('val="FF8A3D"', xml)
        self.assertIn('val="B74D00"', xml)

    def test_n_color_first_last_positions(self):
        eng = load_engine()
        xml = eng._gradient_fill(["#ff8a3d", "#ffc94d", "#ff3d77", "#b74d00"])
        self.assertEqual(xml.count("<a:gs "), 4)
        self.assertIn('pos="0"', xml)
        self.assertIn('pos="100000"', xml)

    def test_n_color_segments_are_monotonic(self):
        eng = load_engine()
        xml = eng._gradient_fill(["#111111", "#222222", "#333333", "#444444", "#555555"])
        pos = [int(m) for m in __import__("re").findall(r'<a:gs pos="(\d+)"', xml)]
        self.assertEqual(pos, sorted(pos))
        self.assertEqual(len(pos), 5)

    def test_empty_returns_blank(self):
        eng = load_engine()
        self.assertEqual(eng._gradient_fill([]), "")

    def test_theme_token_accepts_n_colors(self):
        eng = load_engine()
        css = "--grad: linear-gradient(#111111, #222222 30%, #333333 60%, #444444);"
        tokens = eng.load_theme(css)
        self.assertGreaterEqual(len(tokens["grad"]), 3)

    def test_gradient_colors_caps_at_max(self):
        eng = load_engine()
        value = "linear-gradient(" + ",".join(f"#{c}" for c in ["111111", "222222", "333333", "444444", "555555", "666666"]) + ")"
        self.assertEqual(len(eng._gradient_colors(value)), 6)
        self.assertEqual(len(eng._gradient_colors(value, max_colors=3)), 3)


if __name__ == "__main__":
    unittest.main()