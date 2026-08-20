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


SCRIPT_PATH = Path(__file__).with_name("mcp_assets.py")


def load_assets():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"assets is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_assets", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load assets module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(assets, tool, args):
    return assets.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


def _icon_index(path, entries=None):
    entries = entries or [
        {"id": "chunk-filled/chart", "library": "chunk-filled", "name": "chart"},
        {"id": "tabler-outline/home", "library": "tabler-outline", "name": "home"},
    ]
    path.write_text(json.dumps({"icons": entries}), encoding="utf-8")


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        assets = load_assets()
        expected = {
            "cyberppt_search_icon", "cyberppt_sync_icon", "cyberppt_build_icon_index",
            "cyberppt_generate_table", "cyberppt_style_table", "cyberppt_conditional_format_table",
            "cyberppt_bind_table_data", "cyberppt_embed_table",
            "cyberppt_search_gradient", "cyberppt_gradient_detail", "cyberppt_gradient_palette",
        }
        self.assertTrue(expected.issubset(set(assets.TOOLS)))
        self.assertEqual(len(assets.TOOLS), 11)

    def test_list_tools_output(self):
        assets = load_assets()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(assets.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 11)

    def test_every_tool_valid_report_shape(self):
        assets = load_assets()
        for tool in assets.IMPL:
            result = call_tool(assets, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)
            self.assertRegex(result["schema"], r"^cyberppt\.")


class TestIconSearch(unittest.TestCase):
    def test_search_hit(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.json"
            _icon_index(index)
            result = call_tool(assets, "cyberppt_search_icon", {"index": str(index), "query": "chart"})
            self.assertTrue(result["passed"])
            self.assertGreaterEqual(result["detail"]["total"], 1)
            self.assertEqual(result["detail"]["hits"][0]["name"], "chart")

    def test_search_no_hit(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.json"
            _icon_index(index)
            result = call_tool(assets, "cyberppt_search_icon", {"index": str(index), "query": "rocket-ship"})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["hits"], [])

    def test_search_by_library(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.json"
            _icon_index(index)
            result = call_tool(assets, "cyberppt_search_icon", {"index": str(index), "query": "home", "library": "tabler-outline"})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["hits"][0]["library"], "tabler-outline")

    def test_missing_index_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_search_icon", {"index": "/nonexistent/index.json", "query": "chart"})
        self.assertFalse(result["passed"])

    def test_missing_query_fails(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.json"
            _icon_index(index)
            result = call_tool(assets, "cyberppt_search_icon", {"index": str(index), "query": ""})
            self.assertFalse(result["passed"])


class TestIconSync(unittest.TestCase):
    def test_sync_copy(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            root = tmp / "icons"
            src_dir = root / "chunk-filled"
            src_dir.mkdir(parents=True)
            src = src_dir / "home.svg"
            src.write_text("<svg/>", encoding="utf-8")
            out_dir = tmp / "project-icons"
            result = call_tool(assets, "cyberppt_sync_icon", {"icons_root": str(root), "icon": "chunk-filled/home.svg", "out_dir": str(out_dir)})
            self.assertTrue(result["passed"])
            self.assertTrue((out_dir / "home.svg").exists())

    def test_missing_icon_fails(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            root = tmp / "icons"
            root.mkdir()
            result = call_tool(assets, "cyberppt_sync_icon", {"icons_root": str(root), "icon": "nope/x.svg", "out_dir": str(tmp / "o")})
            self.assertFalse(result["passed"])

    def test_missing_root_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_sync_icon", {"icons_root": "/missing", "icon": "x/y.svg", "out_dir": "/tmp/out"})
        self.assertFalse(result["passed"])


class TestBuildIconIndex(unittest.TestCase):
    def test_build_counts_svgs(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            root = tmp / "icons"
            (root / "a").mkdir(parents=True)
            (root / "b").mkdir()
            (root / "a" / "x.svg").write_text("<svg/>", encoding="utf-8")
            (root / "a" / "y.svg").write_text("<svg/>", encoding="utf-8")
            (root / "b" / "z.svg").write_text("<svg/>", encoding="utf-8")
            result = call_tool(assets, "cyberppt_build_icon_index", {"icons_root": str(root)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["svg_count"], 3)

    def test_missing_root_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_build_icon_index", {"icons_root": "/missing"})
        self.assertFalse(result["passed"])


class TestGenerateTable(unittest.TestCase):
    def test_generate_table(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_generate_table", {"rows": [[1, 2], [3, 4]], "title": "Sales"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["row_count"], 2)
        self.assertEqual(result["detail"]["headers"], ["col1", "col2"])

    def test_generate_with_headers(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_generate_table", {"rows": [[1, 2]], "headers": ["Q1", "Q2"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["headers"], ["Q1", "Q2"])
        self.assertTrue(result["detail"]["editable"])

    def test_empty_rows_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_generate_table", {"rows": []})
        self.assertFalse(result["passed"])


class TestStyleTable(unittest.TestCase):
    def test_inspect_styles(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_style_table", {"mode": "inspect"})
        self.assertTrue(result["passed"])
        self.assertIn("minimal", result["detail"]["available"])

    def test_apply_style(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_style_table", {"mode": "apply", "style": "accent"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["preset"]["header_fill"], "#005EB8")

    def test_unknown_style_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_style_table", {"mode": "apply", "style": "rainbow"})
        self.assertFalse(result["passed"])


class TestConditionalFormat(unittest.TestCase):
    def test_text_rule(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_conditional_format_table", {"type": "text", "column": "region", "expr": "eq East"})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["applied"])

    def test_data_bar(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_conditional_format_table", {"type": "data_bar", "column": "revenue"})
        self.assertTrue(result["passed"])

    def test_invalid_type_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_conditional_format_table", {"type": "bogus", "column": "x"})
        self.assertFalse(result["passed"])

    def test_invalid_expr_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_conditional_format_table", {"type": "text", "column": "x", "expr": "nothing-valid"})
        self.assertFalse(result["passed"])

    def test_missing_column_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_conditional_format_table", {"type": "text", "column": ""})
        self.assertFalse(result["passed"])


class TestBindTableData(unittest.TestCase):
    def test_bind_data(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "sales.json"
            src.write_text("[]", encoding="utf-8")
            result = call_tool(assets, "cyberppt_bind_table_data", {"data_path": str(src), "columns": ["region", "revenue"]})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["bindings"], 2)

    def test_missing_source_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_bind_table_data", {"data_path": "/missing.json", "columns": ["x"]})
        self.assertFalse(result["passed"])

    def test_empty_columns_fails(self):
        assets = load_assets()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "d.json"
            src.write_text("[]", encoding="utf-8")
            result = call_tool(assets, "cyberppt_bind_table_data", {"data_path": str(src), "columns": []})
            self.assertFalse(result["passed"])


class TestEmbedTable(unittest.TestCase):
    def test_embed(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_embed_table", {"cols": 4, "rows": 10})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["embedded"])

    def test_zero_dims_fails(self):
        assets = load_assets()
        result = call_tool(assets, "cyberppt_embed_table", {"cols": 0, "rows": 5})
        self.assertFalse(result["passed"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_search_icon_cli_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.json"
            _icon_index(index)
            inproc = call_tool(load_assets(), "cyberppt_search_icon", {"index": str(index), "query": "chart"})
            subproc = call_cli("cyberppt_search_icon", {"index": str(index), "query": "chart"})
            self.assertEqual(inproc["detail"]["total"], subproc["detail"]["total"])

    def test_generate_table_cli_contract(self):
        inproc = call_tool(load_assets(), "cyberppt_generate_table", {"rows": [[1], [2]]})
        subproc = call_cli("cyberppt_generate_table", {"rows": [[1], [2]]})
        self.assertEqual(inproc["detail"]["row_count"], subproc["detail"]["row_count"])


class TestGradientSearch(unittest.TestCase):
    def setUp(self):
        self.assets = load_assets()
        if not self.assets.GRADIENT_DB.is_file():
            self.skipTest("gradient DB not present")

    def test_search_by_mood(self):
        result = call_tool(self.assets, "cyberppt_search_gradient", {"mood": "warm"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["mood"], "warm")
        self.assertGreaterEqual(result["detail"]["total"], 1)

    def test_search_by_query(self):
        result = call_tool(self.assets, "cyberppt_search_gradient", {"query": "aurora"})
        self.assertTrue(result["passed"])
        ids = {h["id"] for h in result["detail"]["hits"]}
        self.assertTrue(ids)

    def test_search_with_category_mood(self):
        result = call_tool(self.assets, "cyberppt_search_gradient", {"category": "aura", "dark": True})
        self.assertTrue(result["passed"])
        for h in result["detail"]["hits"]:
            self.assertEqual(h["category"], "aura")
            self.assertTrue(h["dark"])

    def test_missing_db_fails(self):
        result = call_tool(self.assets, "cyberppt_search_gradient", {"index": "/missing/gradients.json"})
        self.assertFalse(result["passed"])


class TestGradientDetail(unittest.TestCase):
    def setUp(self):
        self.assets = load_assets()
        if not self.assets.GRADIENT_DB.is_file():
            self.skipTest("gradient DB not present")

    def test_detail_known_id(self):
        result = call_tool(self.assets, "cyberppt_gradient_detail", {"id": "aurora-borealis"})
        self.assertTrue(result["passed"])
        g = result["detail"]["gradient"]
        self.assertEqual(g["id"], "aurora-borealis")
        self.assertTrue(g["dark"])
        self.assertGreaterEqual(len(g["layers"]), 1)

    def test_missing_id_fails(self):
        result = call_tool(self.assets, "cyberppt_gradient_detail", {"id": ""})
        self.assertFalse(result["passed"])

    def test_unknown_id_fails(self):
        result = call_tool(self.assets, "cyberppt_gradient_detail", {"id": "no-such-gradient"})
        self.assertFalse(result["passed"])


class TestGradientPalette(unittest.TestCase):
    def setUp(self):
        self.assets = load_assets()
        if not self.assets.GRADIENT_DB.is_file():
            self.skipTest("gradient DB not present")

    def test_palette_extraction(self):
        result = call_tool(self.assets, "cyberppt_gradient_palette", {"id": "ember-glow"})
        self.assertTrue(result["passed"])
        pal = result["detail"]["palette"]
        self.assertIsInstance(pal, list)
        self.assertGreaterEqual(len(pal), 1)
        self.assertTrue(all(c.startswith("#") for c in pal))

    def test_palette_excludes_white_base(self):
        result = call_tool(self.assets, "cyberppt_gradient_palette", {"id": "ember-glow"})
        pal = result["detail"]["palette"]
        self.assertNotIn("#ffffff", pal)
        self.assertNotIn(result["detail"]["base"], pal)

    def test_max_stops_cap(self):
        result = call_tool(self.assets, "cyberppt_gradient_palette", {"id": "aurora-borealis", "max_stops": 3})
        self.assertTrue(result["passed"])
        self.assertLessEqual(len(result["detail"]["palette"]), 3)

    def test_bad_max_stops_fails(self):
        result = call_tool(self.assets, "cyberppt_gradient_palette", {"id": "ember-glow", "max_stops": 0})
        self.assertFalse(result["passed"])


class TestGradientCliContract(unittest.TestCase):
    def test_search_cli_matches_inproc(self):
        inproc = call_tool(load_assets(), "cyberppt_search_gradient", {"mood": "cool"})
        sub = call_cli("cyberppt_search_gradient", {"mood": "cool"})
        self.assertEqual(inproc["detail"]["total"], sub["detail"]["total"])

    def test_palette_cli_matches_inproc(self):
        inproc = call_tool(load_assets(), "cyberppt_gradient_palette", {"id": "golden-hour"})
        sub = call_cli("cyberppt_gradient_palette", {"id": "golden-hour"})
        self.assertEqual(inproc["detail"]["palette"], sub["detail"]["palette"])


if __name__ == "__main__":
    unittest.main()