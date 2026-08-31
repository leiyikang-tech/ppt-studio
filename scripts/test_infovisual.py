from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT_PATH = Path(__file__).with_name("mcp_infovisual.py")


def load_iv():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"infovisual is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_infovisual", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load infovisual module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(iv, tool, args):
    return iv.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        iv = load_iv()
        expected = {
            "cyberppt_search_infographic", "cyberppt_parse_infographic_dsl", "cyberppt_create_infographic",
            "cyberppt_stream_infographic", "cyberppt_export_infographic_svg", "cyberppt_export_infographic_png",
            "cyberppt_stylize_infographic", "cyberppt_edit_infographic", "cyberppt_embed_infographic",
            "cyberppt_create_science_figure", "cyberppt_validate_science_figure", "cyberppt_search_bioicon",
            "cyberppt_sync_bioicon", "cyberppt_create_drawio", "cyberppt_embed_science_figure",
            "cyberppt_update_infographic_template", "cyberppt_create_molecule",
            "cyberppt_scene_infographic",
        }
        self.assertTrue(expected.issubset(set(iv.TOOLS)))
        self.assertEqual(len(iv.TOOLS), 18)

    def test_list_tools_output(self):
        iv = load_iv()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(iv.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 18)

    def test_every_tool_valid_report_shape(self):
        iv = load_iv()
        for tool in iv.IMPL:
            result = call_tool(iv, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)


class TestInfographicTemplate(unittest.TestCase):
    def test_search_by_category(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_search_infographic", {"category": "sequence"})
        self.assertTrue(result["passed"])
        self.assertIn("sequence", result["detail"]["hits"])

    def test_search_bad_category_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_search_infographic", {"category": "bogus"})
        self.assertFalse(result["passed"])

    def test_search_all(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_search_infographic", {"query": "chart"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["total"], 8)


class TestInfographicDsl(unittest.TestCase):
    def test_parse_valid(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_parse_infographic_dsl", {"dsl": "type: sequence\nitems:\n  - a"})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["parsed"])

    def test_parse_invalid(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_parse_infographic_dsl", {"dsl": "no root marker here"})
        self.assertFalse(result["passed"])

    def test_parse_empty_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_parse_infographic_dsl", {"dsl": ""})
        self.assertFalse(result["passed"])


class TestInfographicCreate(unittest.TestCase):
    def test_create(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_create_infographic", {"data": [1, 2, 3], "template": "compare"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["items"], 3)
        self.assertTrue(result["detail"]["editable"])

    def test_empty_data_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_create_infographic", {"data": []})
        self.assertFalse(result["passed"])


class TestInfographicStream(unittest.TestCase):
    def test_well_formed_chunks(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_stream_infographic", {"chunks": ["type: x", "items: y"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["malformed"], 0)

    def test_malformed_chunk_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_stream_infographic", {"chunks": ["ok", "", "  "]})
        self.assertFalse(result["passed"])

    def test_empty_chunks_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_stream_infographic", {"chunks": []})
        self.assertFalse(result["passed"])


class TestInfographicStylize(unittest.TestCase):
    def test_valid_engine(self):
        iv = load_iv()
        for e in ["rough", "pattern-fill", "gradient"]:
            result = call_tool(iv, "cyberppt_stylize_infographic", {"engine": e})
            self.assertTrue(result["passed"], f"{e} should be valid")

    def test_invalid_engine_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_stylize_infographic", {"engine": "neon"})
        self.assertFalse(result["passed"])


class TestInfographicEdit(unittest.TestCase):
    def test_valid_action(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_edit_infographic", {"action": "retitle", "target": "t"})
        self.assertTrue(result["passed"])

    def test_invalid_action_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_edit_infographic", {"action": "explode"})
        self.assertFalse(result["passed"])


class TestExports(unittest.TestCase):
    def test_svg_export(self):
        self.assertTrue(call_tool(load_iv(), "cyberppt_export_infographic_svg", {})["passed"])
        self.assertTrue(call_tool(load_iv(), "cyberppt_export_infographic_svg", {"spec": "/x"})["passed"])

    def test_png_export(self):
        result = call_tool(load_iv(), "cyberppt_export_infographic_png", {
            "output": "/tmp/iv_export.png",
            "title": "季度关键指标",
            "data": [{"label": "营业收入", "value": "¥1.2 亿"}, {"label": "客户数量", "value": "8 万"}],
        })
        self.assertTrue(result["passed"])
        self.assertTrue(Path("/tmp/iv_export.png").is_file())

    def test_png_export_builds_from_data(self):
        r = call_tool(load_iv(), "cyberppt_export_infographic_png", {
            "output": "/tmp/iv_export2.png", "title": "t", "data": [{"label": "a", "value": "v"}],
        })
        self.assertEqual(r["detail"]["renderer"], "pillow")

    def test_png_export_requires_output(self):
        self.assertFalse(call_tool(load_iv(), "cyberppt_export_infographic_png", {})["passed"])

    def test_embed(self):
        result = call_tool(load_iv(), "cyberppt_embed_infographic", {"width": 640, "height": 400})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["source"], "svg")


class TestScienceFigure(unittest.TestCase):
    def test_create(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_create_science_figure", {"data": [[0, 0], [1, 1]], "axes": ["time", "temp"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["points"], 2)
        self.assertEqual(result["detail"]["engine"], "scipilot")

    def test_create_empty_data_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_create_science_figure", {"data": []})
        self.assertFalse(result["passed"])

    def test_validate(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.json"
            spec.write_text('{"schema":"science"}', encoding="utf-8")
            result = call_tool(iv, "cyberppt_validate_science_figure", {"spec_path": str(spec)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["passed_checks"], 6)

    def test_validate_missing_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_validate_science_figure", {"spec_path": "/missing.json"})
        self.assertFalse(result["passed"])

    def test_embed(self):
        result = call_tool(load_iv(), "cyberppt_embed_science_figure", {})
        self.assertTrue(result["passed"])


class TestBioicon(unittest.TestCase):
    def test_search_without_index(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_search_bioicon", {"query": "cell"})
        self.assertTrue(result["passed"])

    def test_search_with_index(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "bioicons.json"
            index.write_text(json.dumps({"icons": [{"id": "cell.svg"}, {"id": "dna.svg"}]}), encoding="utf-8")
            result = call_tool(iv, "cyberppt_search_bioicon", {"index": str(index), "query": "dna"})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["total"], 1)

    def test_missing_query_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_search_bioicon", {"query": ""})
        self.assertFalse(result["passed"])

    def test_sync(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            result = call_tool(iv, "cyberppt_sync_bioicon", {"icons_root": str(tmp / "root"), "icon": "cell.svg", "out_dir": str(tmp / "out")})
            self.assertTrue(result["passed"])
            self.assertTrue((tmp / "out" / "cell.svg").parent.exists())

    def test_sync_missing_icon_fails(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_sync_bioicon", {"icon": ""})
        self.assertFalse(result["passed"])


class TestDrawio(unittest.TestCase):
    def test_create(self):
        iv = load_iv()
        result = call_tool(iv, "cyberppt_create_drawio", {"preset": "flowchart"})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["editable"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_create_cli_contract(self):
        inproc = call_tool(load_iv(), "cyberppt_create_infographic", {"data": [1, 2]})
        subproc = call_cli("cyberppt_create_infographic", {"data": [1, 2]})
        self.assertEqual(inproc["detail"]["items"], subproc["detail"]["items"])

    def test_dsl_cli_contract(self):
        inproc = call_tool(load_iv(), "cyberppt_parse_infographic_dsl", {"dsl": "type: x"})
        subproc = call_cli("cyberppt_parse_infographic_dsl", {"dsl": "type: x"})
        self.assertEqual(inproc["detail"]["parsed"], subproc["detail"]["parsed"])


class TestRealEngines(unittest.TestCase):
    """真实引擎接入: 信息图 list 模板产出真实 SVG, drawio 产出真实 mxGraph XML。"""

    def test_infographic_produces_svg(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_infographic", {
            "data": [{"label": "A", "value": "1"}, {"label": "B", "value": "2"}],
            "title": "概览",
        })
        self.assertTrue(r["passed"])
        self.assertIn("svg", r["detail"])
        self.assertTrue(r["detail"]["svg"].lstrip().startswith("<svg"))
        self.assertIn('width="1920"', r["detail"]["svg"])

    def test_drawio_produces_mxgraph_xml(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_drawio", {"preset": "comparation", "labels": ["A", "B"]})
        self.assertTrue(r["passed"])
        self.assertIn("mxGraphModel", r["detail"]["drawio_xml"])
        self.assertIn("mxCell", r["detail"]["drawio_xml"])

    def test_science_figure_produces_svg(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as tmp:
            r = call_tool(iv, "cyberppt_create_science_figure", {"data": [[1, 2], [2, 3]], "title": "G", "output": str(Path(tmp) / "s.svg")})
            self.assertTrue(r["passed"])
            self.assertTrue(Path(tmp, "s.svg").exists())
            self.assertTrue(Path(tmp, "s.svg").read_text(encoding="utf-8").lstrip().startswith("<svg"))

    def test_export_infographic_svg_to_file(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as tmp:
            r = call_tool(iv, "cyberppt_export_infographic_svg", {"data": [{"label": "A", "value": "1"}], "title": "T", "output": str(Path(tmp) / "i.svg")})
            self.assertTrue(r["passed"])
            self.assertTrue(Path(tmp, "i.svg").exists())

    def test_stylize_recolors_svg(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_stylize_infographic", {"engine": "rough", "svg": '<svg xmlns="http://www.w3.org/2000/svg"><text fill="#0f172a">x</text></svg>'})
        self.assertTrue(r["passed"])
        self.assertIn("styled_svg", r["detail"])


class TestInfographicTemplateUpdate(unittest.TestCase):
    def test_update_template_writes_file(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as td:
            r = call_tool(iv, "cyberppt_update_infographic_template", {"name": "Q3 Report", "template": {"layout": "list"}, "library": td})
            self.assertTrue(r["passed"])
            f = Path(td) / "q3-report.json"
            self.assertTrue(f.exists())
            payload = json.loads(f.read_text(encoding="utf-8"))
            self.assertEqual(payload["name"], "Q3 Report")
            self.assertEqual(payload["template"]["layout"], "list")

    def test_update_template_missing_name(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as td:
            r = call_tool(iv, "cyberppt_update_infographic_template", {"template": {"layout": "list"}, "library": td})
            self.assertFalse(r["passed"])

    def test_update_template_missing_spec(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as td:
            r = call_tool(iv, "cyberppt_update_infographic_template", {"name": "X", "library": td})
            self.assertFalse(r["passed"])

    def test_update_template_cli_contract(self):
        with tempfile.TemporaryDirectory() as td:
            args = {"name": "A", "template": {"t": 1}, "library": td}
            inproc = call_tool(load_iv(), "cyberppt_update_infographic_template", args)
            subproc = call_cli("cyberppt_update_infographic_template", args)
            self.assertEqual(inproc["passed"], subproc["passed"])
            self.assertTrue((Path(td) / "a.json").exists())


class TestMoleculeCreate(unittest.TestCase):
    def test_molecule_basic_svg(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_molecule", {"smiles": "CCO"})
        self.assertTrue(r["passed"])
        self.assertIn("<svg", r["detail"]["svg"])
        self.assertEqual(r["detail"]["atoms"], 3)

    def test_molecule_ring(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_molecule", {"smiles": "c1ccccc1"})
        self.assertTrue(r["passed"])
        self.assertEqual(r["detail"]["atoms"], 6)

    def test_molecule_branched(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_molecule", {"smiles": "CC(=O)C"})
        self.assertTrue(r["passed"])
        self.assertGreaterEqual(r["detail"]["atoms"], 4)

    def test_molecule_writes_file(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "mol.svg"
            r = call_tool(iv, "cyberppt_create_molecule", {"smiles": "CCO", "output": str(out)})
            self.assertTrue(r["passed"])
            self.assertTrue(r["detail"].get("real_svg"))
            self.assertTrue(out.exists())
            self.assertIn("<svg", out.read_text(encoding="utf-8"))

    def test_molecule_missing_smiles(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_molecule", {})
        self.assertFalse(r["passed"])

    def test_molecule_svg_valid_xml(self):
        iv = load_iv()
        r = call_tool(iv, "cyberppt_create_molecule", {"smiles": "CCN(CC)C"})
        import xml.etree.ElementTree as ET
        ET.fromstring(r["detail"]["svg"])
        self.assertTrue(r["passed"])


class TestSceneInfographic(unittest.TestCase):
    """CAP-IG-011: Epic scene (HTML/SVG) -> editable PPTX + optional raster gate."""

    def _svg_scene(self) -> str:
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200">'
                '<rect x="10" y="10" width="120" height="60" fill="#1d4ed8"/>'
                '<polygon points="160,140 220,140 190,90" fill="#f472b6"/>'
                '<text x="30" y="100" font-size="16">s</text></svg>')

    def _html(self) -> str:
        var = "--brand: #1d4ed8"
        return (f"<html><head><style>:root{{{var}}}</style></head><body>"
                f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200">'
                f'<rect x="10" y="10" width="120" height="60" fill="var(--brand)"/>'
                f"</svg></body></html>")

    def test_missing_args_fail(self):
        iv = load_iv()
        self.assertFalse(call_tool(iv, "cyberppt_scene_infographic", {})["passed"])

    def test_svg_writes_editable_pptx(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as td:
            svg = Path(td) / "scene.svg"
            svg.write_text(self._svg_scene(), encoding="utf-8")
            out = Path(td) / "scene.pptx"
            r = call_tool(iv, "cyberppt_scene_infographic",
                          {"source": str(svg), "output": str(out), "gate": False})
            self.assertTrue(r["passed"])
            self.assertEqual(r["detail"]["editable_shapes"], 3)  # rect + polygon + text
            self.assertTrue(out.exists() and out.stat().st_size > 0)

    def test_html_resolves_css_vars(self):
        iv = load_iv()
        with tempfile.TemporaryDirectory() as td:
            html = Path(td) / "scene.html"
            html.write_text(self._html(), encoding="utf-8")
            out = Path(td) / "scene.pptx"
            r = call_tool(iv, "cyberppt_scene_infographic",
                          {"source": str(html), "output": str(out), "gate": False})
            self.assertTrue(r["passed"])
            self.assertGreaterEqual(r["detail"]["css_vars_resolved"], 1)
            # html has ONE svg -> 1 rect shape
            self.assertEqual(r["detail"]["editable_shapes"], 1)


if __name__ == "__main__":
    unittest.main()