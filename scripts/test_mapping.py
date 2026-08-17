from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT_PATH = Path(__file__).with_name("mcp_mapping.py")


def load_mapping():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"mapping is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_mapping", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load mapping module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(mapping, tool, args):
    return mapping.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        mapping = load_mapping()
        expected = {
            "cyberppt_create_choropleth", "cyberppt_create_scatter_map",
            "cyberppt_create_heatmap", "cyberppt_embed_map",
        }
        self.assertTrue(expected.issubset(set(mapping.TOOLS)))
        self.assertEqual(len(mapping.PUBLIC_TOOLS), 4)

    def test_capability_ids(self):
        mapping = load_mapping()
        for tool, cap in {
            "cyberppt_create_choropleth": "CAP-MP-001",
            "cyberppt_create_scatter_map": "CAP-MP-002",
            "cyberppt_create_heatmap": "CAP-MP-003",
            "cyberppt_embed_map": "CAP-MP-004",
        }.items():
            self.assertEqual(mapping.TOOLS[tool]["capability"], cap)

    def test_engine_mapping(self):
        mapping = load_mapping()
        self.assertEqual(mapping.MAP_ENGINES["choropleth"], "folium")
        self.assertEqual(mapping.MAP_ENGINES["scatter"], "folium")
        self.assertEqual(mapping.MAP_ENGINES["heatmap"], "plotly")


class TestChoropleth(unittest.TestCase):
    def test_create_valid(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_choropleth", {
            "data": {"北京": 100, "上海": 200},
        })
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["choropleth"])
        self.assertEqual(result["detail"]["engine"], "folium")

    def test_create_missing_data_fails(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_choropleth", {})
        self.assertFalse(result["passed"])

    def test_create_empty_data_fails(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_choropleth", {"data": {}})
        self.assertFalse(result["passed"])

    def test_custom_geo_column(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_choropleth", {
            "data": {"province": 1}, "geo_column": "province",
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["geo_column"], "province")


class TestScatterMap(unittest.TestCase):
    def test_create_valid(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_scatter_map", {
            "points": [[39.9, 116.4], [31.2, 121.5]],
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["scatter_points"], 2)

    def test_create_missing_points_fails(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_scatter_map", {})
        self.assertFalse(result["passed"])

    def test_create_bad_point_fails(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_scatter_map", {"points": [[39.9]]})
        self.assertFalse(result["passed"])


class TestHeatmap(unittest.TestCase):
    def test_create_valid(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_heatmap", {
            "points": [[39.9, 116.4, 10], [31.2, 121.5, 20]],
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["engine"], "plotly")
        self.assertEqual(result["detail"]["heatmap_points"], 2)

    def test_create_missing_fails(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_create_heatmap", {"points": []})
        self.assertFalse(result["passed"])


class TestEmbed(unittest.TestCase):
    def test_embed(self):
        mapping = load_mapping()
        result = call_tool(mapping, "cyberppt_embed_map", {})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["mode"], "html_screenshot")
        self.assertFalse(result["detail"]["vector"])


class TestServeSmoke(unittest.TestCase):
    def test_list_tools(self):
        mapping = load_mapping()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(mapping.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 4)


class TestSkillMcpConsistency(unittest.TestCase):
    def test_choropleth_cli_contract(self):
        inproc = call_tool(load_mapping(), "cyberppt_create_choropleth", {"data": {"a": 1}})
        subproc = call_cli("cyberppt_create_choropleth", {"data": {"a": 1}})
        self.assertEqual(inproc["passed"], subproc["passed"])

    def test_scatter_cli_contract(self):
        inproc = call_tool(load_mapping(), "cyberppt_create_scatter_map", {"points": [[1.0, 2.0]]})
        subproc = call_cli("cyberppt_create_scatter_map", {"points": [[1.0, 2.0]]})
        self.assertEqual(inproc["detail"]["scatter_points"], subproc["detail"]["scatter_points"])


class TestRealEngine(unittest.TestCase):
    """真实引擎接入: folium/plotly 已装时须产出真实 HTML 产物。"""

    def test_choropleth_produces_output_file(self):
        mapping = load_mapping()
        out = Path("/tmp/cp_map_test.html")
        out.unlink(missing_ok=True)
        result = call_tool(mapping, "cyberppt_create_choropleth", {"data": {"浙江": 12}, "output": str(out)})
        self.assertTrue(out.exists(), result)
        self.assertIn("<html", out.read_text(encoding="utf-8", errors="ignore"))

    def test_heatmap_produces_output_file(self):
        mapping = load_mapping()
        out = Path("/tmp/cp_heat_test.html")
        out.unlink(missing_ok=True)
        result = call_tool(mapping, "cyberppt_create_heatmap", {"points": [[30.0, 120.0], [31.0, 121.0]], "output": str(out)})
        self.assertTrue(result["passed"], result)
        self.assertTrue(out.exists())
        self.assertIn("<html", out.read_text(encoding="utf-8", errors="ignore"))


if __name__ == "__main__":
    unittest.main()