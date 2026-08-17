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


SCRIPT_PATH = Path(__file__).with_name("mcp_diagram.py")


def load_diag():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"diagram is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_diagram", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load diagram module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(diag, tool, args):
    return diag.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        diag = load_diag()
        expected = {
            "cyberppt_create_editorial_diagram", "cyberppt_brand_diagram",
            "cyberppt_import_drawio_diagram", "cyberppt_import_mermaid_diagram",
            "cyberppt_export_diagram_svg", "cyberppt_export_diagram_png",
            "cyberppt_render_diagram", "cyberppt_render_mermaid", "cyberppt_render_plantuml",
            "cyberppt_render_graphviz", "cyberppt_render_d2", "cyberppt_create_drawio_diagram",
            "cyberppt_create_cloud_diagram", "cyberppt_embed_diagram",
            "cyberppt_create_mindmap", "cyberppt_edit_mindmap", "cyberppt_export_mindmap_svg",
            "cyberppt_embed_mindmap",
        }
        self.assertTrue(expected.issubset(set(diag.TOOLS)))
        self.assertEqual(len(diag.TOOLS), 18)

    def test_capability_ids(self):
        diag = load_diag()
        expected_caps = {
            "cyberppt_create_drawio_diagram": "CAP-DG-012",
            "cyberppt_create_cloud_diagram": "CAP-DG-013",
            "cyberppt_embed_diagram": "CAP-DG-014",
        }
        for tool, cap in expected_caps.items():
            self.assertEqual(diag.TOOLS[tool]["capability"], cap)

    def test_list_tools_output(self):
        diag = load_diag()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(diag.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 18)

    def test_every_tool_valid_report_shape(self):
        diag = load_diag()
        for tool in diag.IMPL:
            result = call_tool(diag, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)


class TestEditorialDiagram(unittest.TestCase):
    def test_create(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_editorial_diagram", {"type": "architecture", "description": "payment system"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["engine"], "cathrynlavery/diagram-design")

    def test_bad_type_fails(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_editorial_diagram", {"type": "sketch", "description": "x"})
        self.assertFalse(result["passed"])

    def test_empty_desc_fails(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_editorial_diagram", {"type": "flowchart", "description": ""})
        self.assertFalse(result["passed"])


class TestBrandDiagram(unittest.TestCase):
    def test_brand(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_brand_diagram", {"palette": ["#111", "#222"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["palette_size"], 2)

    def test_empty_palette_fails(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_brand_diagram", {"palette": []})
        self.assertFalse(result["passed"])


class TestImport(unittest.TestCase):
    def test_import_drawio(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_import_drawio_diagram", {"upload": "diag.drawio"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["mode"], "redraw-not-convert")

    def test_import_mermaid(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_import_mermaid_diagram", {"mermaid": "graph TD; A-->B"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["mode"], "redraw-not-convert")


class TestExports(unittest.TestCase):
    def test_svg_export_16x9(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_export_diagram_svg", {"slide_16x9": True})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["slide_16x9"])

    def test_png_export(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_export_diagram_png", {
            "output": "/tmp/dg_export.png",
            "svg": '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><rect x="10" y="10" width="100" height="50" rx="10" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/></svg>',
        })
        self.assertTrue(result["passed"])
        self.assertTrue(Path("/tmp/dg_export.png").is_file())

    def test_png_export_requires_output(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_export_diagram_png", {})
        self.assertFalse(result["passed"])

    def test_embed(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_embed_diagram", {})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["native_geom"])


class TestRender(unittest.TestCase):
    def test_render_diagram(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_render_diagram", {"engine": "plantuml", "src": "@startuml"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["renderer"], "kroki")

    def test_render_bad_engine_fails(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_render_diagram", {"engine": "neon", "src": "x"})
        self.assertFalse(result["passed"])

    def test_render_mermaid(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_render_mermaid", {"src": "graph TD;A"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["engine"], "mermaid")

    def test_render_specialized(self):
        diag = load_diag()
        for tool in ["cyberppt_render_plantuml", "cyberppt_render_graphviz", "cyberppt_render_d2"]:
            result = call_tool(diag, tool, {"src": "x"})
            self.assertTrue(result["passed"], f"{tool} should pass")


class TestDrawioCloud(unittest.TestCase):
    def test_drawio(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_drawio_diagram", {})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["editable"])

    def test_cloud(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_cloud_diagram", {"provider": "gcp"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["provider"], "gcp")


class TestMindmap(unittest.TestCase):
    def test_create(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_mindmap", {"markdown": "# Root\n## A\n## B"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["nodes"], 3)
        self.assertEqual(result["detail"]["engine"], "markmap")

    def test_create_no_headings(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_mindmap", {"markdown": "plain text no heading"})
        self.assertFalse(result["passed"])  # 无标题层次无树结构可言 → 非法 mindmap

    def test_create_empty_fails(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_create_mindmap", {"markdown": ""})
        self.assertFalse(result["passed"])

    def test_edit(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_edit_mindmap", {"action": "add-node", "node": "X"})
        self.assertTrue(result["passed"])

    def test_edit_invalid_fails(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_edit_mindmap", {"action": "teleport"})
        self.assertFalse(result["passed"])

    def test_export_svg(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_export_mindmap_svg", {})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["interactive"])

    def test_embed(self):
        diag = load_diag()
        result = call_tool(diag, "cyberppt_embed_mindmap", {})
        self.assertTrue(result["passed"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_editorial_cli_contract(self):
        inproc = call_tool(load_diag(), "cyberppt_create_editorial_diagram", {"type": "flowchart", "description": "a"})
        subproc = call_cli("cyberppt_create_editorial_diagram", {"type": "flowchart", "description": "a"})
        self.assertEqual(inproc["passed"], subproc["passed"])

    def test_mindmap_cli_contract(self):
        inproc = call_tool(load_diag(), "cyberppt_create_mindmap", {"markdown": "# Root\n## A"})
        subproc = call_cli("cyberppt_create_mindmap", {"markdown": "# Root\n## A"})
        self.assertEqual(inproc["detail"]["nodes"], subproc["detail"]["nodes"])


class TestRealEngines(unittest.TestCase):
    """真实引擎接入: editorial/drawio/mindmap 产出真实矢量产物, cloud 产出真实 PNG。"""

    def test_editorial_produces_svg(self):
        diag = load_diag()
        r = call_tool(diag, "cyberppt_create_editorial_diagram", {"type": "flowchart", "description": "- A\n- B"})
        self.assertTrue(r["passed"])
        self.assertIn("svg", r["detail"])
        self.assertTrue(r["detail"]["svg"].lstrip().startswith("<svg"))

    def test_drawio_produces_mxgraph_xml(self):
        diag = load_diag()
        r = call_tool(diag, "cyberppt_create_drawio_diagram", {"labels": ["A", "B"]})
        self.assertTrue(r["passed"])
        self.assertIn("mxGraphModel", r["detail"]["drawio_xml"])
        self.assertIn("mxCell", r["detail"]["drawio_xml"])

    def test_mindmap_produces_svg_tree(self):
        diag = load_diag()
        r = call_tool(diag, "cyberppt_create_mindmap", {"markdown": "# 根\n## A\n### A1\n## B"})
        self.assertTrue(r["passed"])
        self.assertEqual(r["detail"]["nodes"], 4)
        self.assertIn("<svg", r["detail"]["svg"])

    def test_cloud_produces_png_when_engine(self):
        diag = load_diag()
        with tempfile.TemporaryDirectory() as tmp:
            r = call_tool(diag, "cyberppt_create_cloud_diagram", {"output": str(Path(tmp) / "topo.png")})
            self.assertTrue(r["passed"])
            detail = r["detail"]
            if detail.get("needs_engine"):
                self.skipTest("diagrams/graphviz 未安装")
            self.assertTrue(detail.get("real_png"), detail)
            self.assertGreater(detail.get("bytes", 0), 0)

    def test_graphviz_renders_real_svg(self):
        diag = load_diag()
        with tempfile.TemporaryDirectory() as tmp:
            r = call_tool(diag, "cyberppt_render_graphviz", {"src": "digraph{ a->b; b->c; }", "output": str(Path(tmp) / "g.svg")})
            self.assertTrue(r["passed"], r)
            if r["detail"].get("needs_engine"):
                self.skipTest("graphviz 未安装")
            self.assertTrue(r["detail"].get("real_svg"), r)

    def test_import_drawio_parses_cells(self):
        diag = load_diag()
        mx = '<mxfile><mxGraphModel><root><mxCell id="0"/><mxCell id="1" value="A" style="s" vertex="1" parent="1"/><mxCell id="2" value="B" style="s" vertex="1" parent="1"/></root></mxGraphModel></mxfile>'
        r = call_tool(diag, "cyberppt_import_drawio_diagram", {"upload": mx})
        self.assertTrue(r["passed"])
        self.assertEqual(r["detail"]["parsed_cells"], 2)
        self.assertIn("discovered_labels", r["detail"])

    def test_brand_recolors_svg(self):
        diag = load_diag()
        r = call_tool(diag, "cyberppt_brand_diagram", {"palette": ["#111"], "source_svg": '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="#0f172a"/></svg>'})
        self.assertTrue(r["passed"])
        self.assertIn("recolored_svg", r["detail"])


if __name__ == "__main__":
    unittest.main()