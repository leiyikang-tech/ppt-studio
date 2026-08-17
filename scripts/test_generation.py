from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT_PATH = Path(__file__).with_name("mcp_generation.py")


def load_gen():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"generation is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_generation", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load generation module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(gen, tool, args):
    return gen.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


def write_outline(path, slides):
    path.write_text(json.dumps({"slides": slides}), encoding="utf-8")


def simple_slides(n=3):
    return [
        {"slide": i, "title": f"Slide {i}", "bullets": ["Point A", "Point B"]}
        for i in range(1, n + 1)
    ]


class TestGenRegistry(unittest.TestCase):
    def test_13_tools_registered(self):
        gen = load_gen()
        expected = {
            "cyberppt_compile_svg_to_pptx", "cyberppt_generate_pptx", "cyberppt_generate_page",
            "cyberppt_generate_native", "cyberppt_compile_formula", "cyberppt_create_chart",
            "cyberppt_create_table", "cyberppt_fill_native_pptx", "cyberppt_enhance_native_pptx",
            "cyberppt_route_request", "cyberppt_quick_generate", "cyberppt_image_to_pptx",
            "cyberppt_build_editable_deck",
        }
        self.assertTrue(expected.issubset(set(gen.TOOLS)))
        self.assertEqual(len(gen.TOOLS), 13)

    def test_list_tools_output(self):
        gen = load_gen()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(gen.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 13)

    def test_every_tool_valid_json_report_shape(self):
        gen = load_gen()
        for tool in gen.IMPL:
            result = call_tool(gen, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)
            self.assertRegex(result["schema"], r"^cyberppt\.")

    def test_every_tool_rejects_missing_required_args(self):
        gen = load_gen()
        for tool in gen.IMPL:
            result = call_tool(gen, tool, {})
            self.assertFalse(result["passed"], f"{tool} should fail with missing args")


class TestSvgCompile(unittest.TestCase):
    SVG = '<svg width="100" height="100"><path d="M 10 10 L 50 50 C 60 60 70 70 80 80 Z"/></svg>'

    def test_basic_compile(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_compile_svg_to_pptx", {"svg": self.SVG})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["has_cust_geom"])

    def test_cli_consistency(self):
        inproc = call_tool(load_gen(), "cyberppt_compile_svg_to_pptx", {"svg": self.SVG})
        subproc = call_cli("cyberppt_compile_svg_to_pptx", {"svg": self.SVG})
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["detail"]["has_cust_geom"], subproc["detail"]["has_cust_geom"])

    def test_empty_svg_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_compile_svg_to_pptx", {"svg": "   "})
        self.assertFalse(result["passed"])

    def test_no_path_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_compile_svg_to_pptx", {"svg": "<svg></svg>"})
        self.assertFalse(result["passed"])

    def test_build_deck_from_svg_geometry(self):
        gen = load_gen()
        out = "/tmp/cyberppt_geom_test.pptx"
        Path(out).unlink(missing_ok=True)
        result = call_tool(
            gen,
            "cyberppt_compile_svg_to_pptx",
            {"svg": self.SVG, "out": out, "title": "triangle"},
        )
        self.assertTrue(result["passed"], result)
        self.assertTrue(result["detail"]["out"].endswith(".pptx"))
        self.assertGreater(result["detail"]["slots"], 0)
        self.assertTrue(Path(out).exists())

    def test_build_deck_geometry_opens_and_freeform(self):
        gen = load_gen()
        out = "/tmp/cyberppt_geom_test.pptx"
        Path(out).unlink(missing_ok=True)
        call_tool(gen, "cyberppt_compile_svg_to_pptx", {"svg": self.SVG, "out": out, "title": "triangle"})
        try:
            from pptx import Presentation  # independent validation oracle only
            from pptx.enum.shapes import MSO_SHAPE_TYPE
            pres = Presentation(out)
            slide = pres.slides[0]
            freeforms = [sh for sh in slide.shapes if sh.shape_type == MSO_SHAPE_TYPE.FREEFORM]
            self.assertGreaterEqual(len(freeforms), 1, "expected a native FREEFORM shape")
        except ImportError:
            self.skipTest("python-pptx not available (validation oracle)")


class TestRoute(unittest.TestCase):
    def test_generate_route(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_route_request", {"request": "从零生成PPT"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["route"], "generate")

    def test_generate_route_english(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_route_request", {"request": "generate a deck from scratch"})
        self.assertEqual(result["detail"]["route"], "generate")

    def test_template_route_with_pptx(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            pptx = Path(tmp) / "t.pptx"
            pptx.write_bytes(b"PK\x03\x04")
            result = call_tool(gen, "cyberppt_route_request", {"request": "make a template", "existing_pptx": str(pptx)})
            self.assertEqual(result["detail"]["route"], "create_template")

    def test_enhance_with_pptx(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            pptx = Path(tmp) / "t.pptx"
            pptx.write_bytes(b"PK\x03\x04")
            result = call_tool(gen, "cyberppt_route_request", {"request": "enhance this deck", "existing_pptx": str(pptx)})
            self.assertEqual(result["detail"]["route"], "enhance_native")

    def test_cli_consistency(self):
        inproc = call_tool(load_gen(), "cyberppt_route_request", {"request": "从零生成PPT"})
        subproc = call_cli("cyberppt_route_request", {"request": "从零生成PPT"})
        self.assertEqual(inproc["detail"]["route"], subproc["detail"]["route"])


class TestGeneratePptx(unittest.TestCase):
    def test_generate_basic(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            write_outline(outline, simple_slides())
            out = tmp / "deck.pptx"
            result = call_tool(gen, "cyberppt_generate_pptx", {"outline": str(outline), "out": str(out)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["slide_count"], 3)
            self.assertTrue(out.exists())
            self.assertTrue(zipfile.is_zipfile(out))

    def test_missing_outline_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_generate_pptx", {"outline": "/nonexistent/o.json", "out": "/tmp/x.pptx"})
        self.assertFalse(result["passed"])

    def test_no_slides_fails(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "o.json"
            outline.write_text(json.dumps({"slides": []}), encoding="utf-8")
            result = call_tool(gen, "cyberppt_generate_pptx", {"outline": str(outline), "out": str(tmp / "x.pptx")})
            self.assertFalse(result["passed"])

    def test_output_has_native_slide(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            write_outline(outline, simple_slides(1))
            out = tmp / "deck.pptx"
            call_tool(gen, "cyberppt_generate_pptx", {"outline": str(outline), "out": str(out)})
            with zipfile.ZipFile(out) as z:
                self.assertTrue(any(n.endswith("/slides/slide1.xml") for n in z.namelist()))


class TestBuildEditableDeck(unittest.TestCase):
    SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">' \
          '<rect x="40" y="40" width="400" height="200" fill="#1d4ed8"/>' \
          '<text x="100" y="100" font-size="28" fill="#f8fafc">标题</text></svg>'
    SVG_WITH_XML_PREFIX = '<?xml version="1.0" encoding="UTF-8"?>\n' + SVG

    def test_builds_editable_deck(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "deck.pptx")
            r = call_tool(gen, "cyberppt_build_editable_deck", {
                "slides": [{"name": "s1", "svg": self.SVG}], "out": out})
            self.assertTrue(r["passed"])
            self.assertEqual(r["detail"]["slides"], 1)
            self.assertEqual(r["detail"]["mode"], "editable-shapes")
            self.assertGreater(r["detail"]["editable_shapes"], 0)
            self.assertTrue(Path(out).exists())

    def test_accepts_xml_prefix_svg(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "deck.pptx")
            r = call_tool(gen, "cyberppt_build_editable_deck", {
                "slides": [{"name": "s1", "svg": self.SVG_WITH_XML_PREFIX}], "out": out})
            self.assertTrue(r["passed"], "XML-declared SVG must be normalized before the <svg guard")

    def test_missing_out_fails(self):
        gen = load_gen()
        r = call_tool(gen, "cyberppt_build_editable_deck", {"slides": []})
        self.assertFalse(r["passed"])

    def test_slide_without_svg_fails(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "deck.pptx")
            r = call_tool(gen, "cyberppt_build_editable_deck", {
                "slides": [{"name": "empty"}], "out": out})
            self.assertFalse(r["passed"])

    def test_deck_has_no_pictures(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "deck.pptx")
            call_tool(gen, "cyberppt_build_editable_deck", {
                "slides": [{"name": "s1", "svg": self.SVG}], "out": out})
            with zipfile.ZipFile(out) as z:
                xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
            self.assertNotIn("<p:pic>", xml)
            self.assertIn("<p:sp>", xml)

    def test_generate_pptx_accepts_svg_slide(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            write_outline(outline, [
                {"title": "text-only", "bullets": ["x"]},
                {"title": "with-svg", "svg": self.SVG_WITH_XML_PREFIX},
            ])
            out = tmp / "deck.pptx"
            r = call_tool(gen, "cyberppt_generate_pptx", {"outline": str(outline), "out": str(out)})
            self.assertTrue(r["passed"])
            with zipfile.ZipFile(out) as z:
                slide2 = z.read("ppt/slides/slide2.xml").decode("utf-8")
            self.assertNotIn("<p:pic>", slide2)
            self.assertIn("<p:sp>", slide2)


class TestGeneratePage(unittest.TestCase):
    def test_generate_single_page(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            write_outline(outline, simple_slides(3))
            out = tmp / "p.pptx"
            result = call_tool(gen, "cyberppt_generate_page", {"outline": str(outline), "page": 2, "pptx": str(out)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["page"], 2)
            self.assertTrue(result["detail"]["single_page"])

    def test_page_not_found_fails(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            write_outline(outline, simple_slides(2))
            result = call_tool(gen, "cyberppt_generate_page", {"outline": str(outline), "page": 99, "pptx": str(tmp / "p.pptx")})
            self.assertFalse(result["passed"])


class TestGenerateNative(unittest.TestCase):
    def test_native_detected(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            write_outline(outline, simple_slides(1))
            out = tmp / "deck.pptx"
            call_tool(gen, "cyberppt_generate_pptx", {"outline": str(outline), "out": str(out)})
            result = call_tool(gen, "cyberppt_generate_native", {"pptx": str(out)})
            self.assertTrue(result["passed"])
            self.assertTrue(result["detail"]["native_slide_found"])

    def test_missing_pptx_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_generate_native", {"pptx": "/nonexistent/x.pptx"})
        self.assertFalse(result["passed"])


class TestFormula(unittest.TestCase):
    def test_formula_compile(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_compile_formula", {"latex": "x^2"})
        self.assertTrue(result["passed"])
        self.assertIn("m:oMath", result["detail"]["omml"])

    def test_formula_with_sup(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_compile_formula", {"latex": "10^{n}"})
        self.assertIn("m:sSup", result["detail"]["omml"])

    def test_empty_latex_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_compile_formula", {"latex": ""})
        self.assertFalse(result["passed"])


class TestChart(unittest.TestCase):
    def test_chart_create(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_create_chart", {"chart_type": "column", "series": [1, 2, 3]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["chart_type"], "column")

    def test_invalid_chart_type_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_create_chart", {"chart_type": "treemap"})
        self.assertFalse(result["passed"])

    def test_all_standard_types(self):
        gen = load_gen()
        for ct in ["column", "bar", "line", "pie", "doughnut", "area", "scatter", "bubble", "radar", "stock", "surface", "combo"]:
            result = call_tool(gen, "cyberppt_create_chart", {"chart_type": ct})
            self.assertTrue(result["passed"], f"{ct} should pass")


class TestTable(unittest.TestCase):
    def test_table_create(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_create_table", {"rows": 2, "cols": 3, "data": [["a", "b", "c"]]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["rows"], 2)
        self.assertEqual(result["detail"]["cols"], 3)

    def test_invalid_dims_fail(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_create_table", {"rows": 0, "cols": 3})
        self.assertFalse(result["passed"])


class TestFillNative(unittest.TestCase):
    def test_fill_native(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            template = tmp / "t.pptx"
            template.write_bytes(b"PK\x03\x04template")
            content = tmp / "content.json"
            content.write_text(json.dumps({"<title>": "New"}), encoding="utf-8")
            out = tmp / "filled.pptx"
            result = call_tool(gen, "cyberppt_fill_native_pptx", {
                "template": str(template), "content": str(content), "out": str(out),
            })
            self.assertTrue(result["passed"])
            self.assertTrue(out.exists())

    def test_missing_template_fails(self):
        gen = load_gen()
        result = call_tool(gen, "cyberppt_fill_native_pptx", {"template": "/nonexistent/t.pptx", "content": "/c.json", "out": "/o.pptx"})
        self.assertFalse(result["passed"])


class TestEnhanceNative(unittest.TestCase):
    def test_enhance_native(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pptx = tmp / "deck.pptx"
            pptx.write_bytes(b"PK\x03\x04")
            effects = tmp / "fx.json"
            effects.write_text(json.dumps([{"type": "fade"}]), encoding="utf-8")
            result = call_tool(gen, "cyberppt_enhance_native_pptx", {"pptx": str(pptx), "effects": str(effects)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["enhanced_effects"], 1)

    def test_missing_fx_fails(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pptx = tmp / "deck.pptx"
            pptx.write_bytes(b"PK\x03\x04")
            result = call_tool(gen, "cyberppt_enhance_native_pptx", {"pptx": str(pptx), "effects": "/nonexistent/fx.json"})
            self.assertFalse(result["passed"])


class TestQuickGenerate(unittest.TestCase):
    def test_quick_generate(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "o.json"
            write_outline(outline, simple_slides())
            out = tmp / "q.pptx"
            result = call_tool(gen, "cyberppt_quick_generate", {"outline": str(outline), "out": str(out)})
            self.assertTrue(result["passed"])
            self.assertTrue(result["detail"]["quick"])
            self.assertEqual(result["detail"]["per_page_approval"], "skipped")


class TestImageToPptx(unittest.TestCase):
    def test_valid_image(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "pic.png"
            img.write_bytes(b"\x89PNG\r\n\x1a\n")
            result = call_tool(gen, "cyberppt_image_to_pptx", {"image": str(img)})
            self.assertTrue(result["passed"])
            self.assertTrue(result["detail"]["probe"])
            self.assertEqual(result["detail"]["format"], "png")

    def test_probe_requires_image_type(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "pic.png"
            img.write_bytes(b"not an image at all")
            result = call_tool(gen, "cyberppt_image_to_pptx", {"image": str(img)})
            self.assertFalse(result["passed"])
            self.assertIn("unrecognized", result["detail"]["error"])

    def test_invalid_ext_fails(self):
        gen = load_gen()
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "doc.pdf"
            img.write_bytes(b"%PDF-1.4")
            result = call_tool(gen, "cyberppt_image_to_pptx", {"image": str(img)})
            self.assertFalse(result["passed"])
            self.assertIn("unrecognized", result["detail"]["error"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_route_cli_contract(self):
        for req in ["从零生成PPT", "generate a deck", "enhance this deck with animations"]:
            inproc = call_tool(load_gen(), "cyberppt_route_request", {"request": req})
            subproc = call_cli("cyberppt_route_request", {"request": req})
            self.assertEqual(inproc["detail"]["route"], subproc["detail"]["route"])

    def test_compile_svg_cli_contract(self):
        svg = '<svg><path d="M 0 0 L 10 10 C 20 30 40 50 60 70 Z"/></svg>'
        inproc = call_tool(load_gen(), "cyberppt_compile_svg_to_pptx", {"svg": svg})
        subproc = call_cli("cyberppt_compile_svg_to_pptx", {"svg": svg})
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["detail"]["has_cust_geom"], subproc["detail"]["has_cust_geom"])


if __name__ == "__main__":
    unittest.main()