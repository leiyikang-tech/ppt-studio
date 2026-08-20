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


SCRIPT_PATH = Path(__file__).with_name("mcp_media.py")


def load_media():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"media is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_media", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load media module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(media, tool, args):
    return media.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        media = load_media()
        expected = {
            "cyberppt_create_illustration", "cyberppt_manage_illustration_style", "cyberppt_list_illustration_templates",
            "cyberppt_create_brand_illustration", "cyberppt_nl2svg_illustration", "cyberppt_embed_illustration",
            "cyberppt_create_poster", "cyberppt_select_poster_layout", "cyberppt_skill_to_poster",
            "cyberppt_check_poster_overflow", "cyberppt_poster_to_slide", "cyberppt_poster_gradient_background",
        }
        self.assertTrue(expected.issubset(set(media.TOOLS)))
        self.assertEqual(len(media.TOOLS), 12)

    def test_list_tools_output(self):
        media = load_media()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(media.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 12)

    def test_every_tool_valid_report_shape(self):
        media = load_media()
        for tool in media.IMPL:
            result = call_tool(media, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)


class TestIllustration(unittest.TestCase):
    def test_create(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_illustration", {"brief": "a rocket", "style": "flat", "output": "/tmp/ill_t1.png"})
        if result["passed"]:
            self.assertEqual(result["detail"]["style"], "flat")
            self.assertTrue(Path(result["detail"]["output"]).is_file())
        else:
            self.assertTrue(result["detail"].get("needs_image_model"))

    def test_create_missing_output_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_illustration", {"brief": "x", "output": ""})
        self.assertFalse(result["passed"])

    def test_create_empty_brief_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_illustration", {"brief": ""})
        self.assertFalse(result["passed"])

    def test_manage_style(self):
        media = load_media()
        result = call_tool(media, "cyberppt_manage_illustration_style", {"style": "isometric"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["style"], "isometric")

    def test_manage_style_invalid_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_manage_illustration_style", {"style": "neon"})
        self.assertFalse(result["passed"])

    def test_template_list(self):
        media = load_media()
        result = call_tool(media, "cyberppt_list_illustration_templates", {})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["count"], 3)

    def test_brand(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_brand_illustration", {"brief": "hero banner", "palette": ["#1a1a2e", "#e94560"], "output": "/tmp/illb_t1.png"})
        if result["passed"]:
            self.assertEqual(result["detail"]["palette_size"], 2)
            self.assertTrue(Path(result["detail"]["output"]).is_file())
        else:
            self.assertTrue(result["detail"].get("needs_image_model"))

    def test_brand_missing_output_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_brand_illustration", {"brief": "x", "palette": ["#fff"], "output": ""})
        self.assertFalse(result["passed"])

    def test_brand_empty_palette_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_brand_illustration", {"brief": "x", "palette": []})
        self.assertFalse(result["passed"])

    def test_nl2svg(self):
        media = load_media()
        result = call_tool(media, "cyberppt_nl2svg_illustration", {"instruction": "draw a tree"})
        self.assertTrue(result["passed"])
        self.assertIn("svg", result["detail"])
        self.assertTrue(result["detail"]["svg"].lstrip().startswith("<svg"))

    def test_nl2svg_empty_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_nl2svg_illustration", {"instruction": ""})
        self.assertFalse(result["passed"])

    def test_embed(self):
        media = load_media()
        result = call_tool(media, "cyberppt_embed_illustration", {})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["transparent_bg"])


class TestPoster(unittest.TestCase):
    def test_create(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_poster", {"content": "hackathon", "layout": "bento"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["layout"], "bento")

    def test_create_empty_content_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_poster", {"content": ""})
        self.assertFalse(result["passed"])

    def test_create_bad_layout_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_create_poster", {"content": "x", "layout": "weird"})
        self.assertFalse(result["passed"])

    def test_select_layout(self):
        media = load_media()
        result = call_tool(media, "cyberppt_select_poster_layout", {"layout": "timeline"})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["selected"])

    def test_select_bad_layout_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_select_poster_layout", {"layout": "nope"})
        self.assertFalse(result["passed"])

    def test_skill_to_poster(self):
        media = load_media()
        result = call_tool(media, "cyberppt_skill_to_poster", {"skill_name": "pipeline-runner", "content": "test poster content"})
        if result["passed"]:
            self.assertIn("source-audit", result["detail"]["pipeline"])
            self.assertTrue(result["detail"].get("draft"))
        else:
            self.assertTrue(result["detail"].get("needs_agent"))

    def test_skill_to_poster_missing_content_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_skill_to_poster", {"skill_name": "x"})
        self.assertFalse(result["passed"])

    def test_overflow_check(self):
        media = load_media()
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "poster.json"
            spec.write_text("{}", encoding="utf-8")
            result = call_tool(media, "cyberppt_check_poster_overflow", {"spec_path": str(spec)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["overflow_scan"], "clean")

    def test_overflow_missing_fails(self):
        media = load_media()
        result = call_tool(media, "cyberppt_check_poster_overflow", {"spec_path": "/missing.json"})
        self.assertFalse(result["passed"])

    def test_poster_to_slide(self):
        media = load_media()
        result = call_tool(media, "cyberppt_poster_to_slide", {
            "title": "ROI", "subtitle": "Q3", "content": ["a", "b", "c"],
            "output": "/tmp/pts.svg",
        })
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["native_text"])
        self.assertTrue(Path("/tmp/pts.svg").is_file())

    def test_poster_to_slide_requires_title(self):
        media = load_media()
        self.assertFalse(call_tool(media, "cyberppt_poster_to_slide", {})["passed"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_poster_create_cli_contract(self):
        inproc = call_tool(load_media(), "cyberppt_create_poster", {"content": "x", "layout": "hero"})
        subproc = call_cli("cyberppt_create_poster", {"content": "x", "layout": "hero"})
        self.assertEqual(inproc["detail"]["layout"], subproc["detail"]["layout"])

    def test_illustration_cli_contract(self):
        args = {"brief": "a", "style": "flat", "output": "/tmp/ill_test.png"}
        inproc = call_tool(load_media(), "cyberppt_create_illustration", args)
        subproc = call_cli("cyberppt_create_illustration", args)
        self.assertEqual(inproc.get("passed"), subproc.get("passed"))
        if inproc["detail"].get("needs_image_model"):
            self.assertTrue(subproc["detail"].get("needs_image_model"))


class TestRealEngines(unittest.TestCase):
    """真实引擎接入: 海报产出真实 SVG, 溢出检查执行真实扫描。"""

    def test_poster_produces_svg(self):
        media = load_media()
        r = call_tool(media, "cyberppt_create_poster", {
            "content": "AI 驱动\n数据决策", "title": "峰会", "layout": "hero",
        })
        self.assertTrue(r["passed"])
        self.assertIn("svg", r["detail"])
        self.assertTrue(r["detail"]["svg"].lstrip().startswith("<svg"))
        self.assertIn('width="1080"', r["detail"]["svg"])

    def test_overflow_scans_real(self):
        media = load_media()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "long.md"
            p.write_text("超长内容" * 200, encoding="utf-8")
            r = call_tool(media, "cyberppt_check_poster_overflow", {"spec_path": str(p)})
            self.assertFalse(r["passed"])
            self.assertEqual(r["detail"]["overflow_scan"], "overflow")


class TestGradientBackground(unittest.TestCase):
    def _db(self):
        media = load_media()
        if not media._AURA_DB.is_file():
            self.skipTest("gradient DB not present")
        return media

    def test_produces_blend_svg(self):
        media = self._db()
        res = call_tool(media, "cyberppt_poster_gradient_background", {"gradient_id": "aurora-borealis"})
        self.assertTrue(res["passed"])
        svg = res["detail"]["svg"]
        self.assertTrue(svg.lstrip().startswith("<svg"))
        self.assertIn("mix-blend-mode", svg)
        self.assertIn("feGaussianBlur", svg)
        self.assertFalse(res["detail"]["editable_text"])

    def test_layer_count_and_base(self):
        media = self._db()
        res = call_tool(media, "cyberppt_poster_gradient_background", {"gradient_id": "aurora-borealis"})
        detail = res["detail"]
        self.assertEqual(detail["layers"], 6)
        self.assertIn('<rect width="1920" height="1080" fill="#020509"/>', detail["svg"])

    def test_writes_svg_file(self):
        media = self._db()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bg.svg"
            res = call_tool(media, "cyberppt_poster_gradient_background", {"gradient_id": "ember-glow", "output": str(out)})
            self.assertTrue(res["passed"])
            self.assertTrue(out.is_file())
            self.assertTrue(out.read_text(encoding="utf-8").lstrip().startswith("<svg"))

    def test_unknown_gradient_fails(self):
        media = self._db()
        res = call_tool(media, "cyberppt_poster_gradient_background", {"gradient_id": "nope"})
        self.assertFalse(res["passed"])

    def test_bad_dimensions_fail(self):
        media = self._db()
        res = call_tool(media, "cyberppt_poster_gradient_background", {"gradient_id": "ember-glow", "width": 0})
        self.assertFalse(res["passed"])

    def test_missing_gradient_id_fails(self):
        media = self._db()
        res = call_tool(media, "cyberppt_poster_gradient_background", {})
        self.assertFalse(res["passed"])

    def test_cli_matches_inproc(self):
        media = self._db()
        args = {"gradient_id": "arctic-frost"}
        inproc = call_tool(media, "cyberppt_poster_gradient_background", args)
        subproc = call_cli("cyberppt_poster_gradient_background", args)
        self.assertEqual(inproc["detail"]["svg"], subproc["detail"]["svg"])


if __name__ == "__main__":
    unittest.main()