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


SCRIPT_PATH = Path(__file__).with_name("mcp_content.py")


def load_content():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"content is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_content", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load content module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(content, tool, args):
    return content.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestContentRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        content = load_content()
        expected = {
            "cyberppt_manage_fact", "cyberppt_classify_data", "cyberppt_set_content_divergence",
            "cyberppt_lock_spec", "cyberppt_validate_content_lock", "cyberppt_validate_component_signature",
            "cyberppt_audit_anti_fabrication", "cyberppt_select_style", "cyberppt_validate_brand",
            "cyberppt_analyze_source", "cyberppt_generate_storyline",
        }
        self.assertTrue(expected.issubset(set(content.TOOLS)))
        self.assertEqual(len(content.TOOLS), 11)

    def test_list_tools_output(self):
        content = load_content()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(content.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 11)

    def test_every_tool_valid_json_report_shape(self):
        content = load_content()
        for tool in content.IMPL:
            result = call_tool(content, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)
            self.assertRegex(result["schema"], r"^cyberppt\.")

    def test_every_tool_rejects_missing_required_args(self):
        content = load_content()
        for tool in content.IMPL:
            result = call_tool(content, tool, {})
            self.assertFalse(result["passed"], f"{tool} should fail with missing args")


class TestManageFact(unittest.TestCase):
    def test_register_facts(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            facts = tmp / "facts.json"
            reg = tmp / "registry.json"
            facts.write_text(json.dumps({"facts": [
                {"fact_id": "f1", "text": "Q1 revenue", "source": "source.md"},
                {"fact_id": "f2", "text": "market size"},
            ]}), encoding="utf-8")
            result = call_tool(content, "cyberppt_manage_fact", {"registry": str(reg), "facts": str(facts)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["fact_count"], 2)
            registry = json.loads(reg.read_text(encoding="utf-8"))
            self.assertEqual(len(registry["facts"]), 2)

    def test_fact_requires_id(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            facts = tmp / "facts.json"
            facts.write_text(json.dumps({"facts": [{"text": "no id"}]}), encoding="utf-8")
            result = call_tool(content, "cyberppt_manage_fact", {"registry": str(tmp / "r.json"), "facts": str(facts)})
            self.assertFalse(result["passed"])

    def test_missing_facts_fails(self):
        content = load_content()
        result = call_tool(content, "cyberppt_manage_fact", {"registry": "/r.json", "facts": "/nonexistent/f.json"})
        self.assertFalse(result["passed"])


class TestClassifyData(unittest.TestCase):
    def test_classify_estimates(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "d.json"
            data.write_text(json.dumps({"items": [10, "approx 5M", "assume growth", "target 20%"]}), encoding="utf-8")
            result = call_tool(content, "cyberppt_classify_data", {"data": str(data)})
            self.assertTrue(result["passed"])
            classes = [c["class"] for c in result["detail"]["classified"]]
            self.assertEqual(classes[0], "fact")
            self.assertEqual(classes[1], "estimate")
            self.assertEqual(classes[2], "assumption")
            self.assertEqual(classes[3], "projection")

    def test_missing_data_fails(self):
        content = load_content()
        result = call_tool(content, "cyberppt_classify_data", {"data": "/nonexistent/d.json"})
        self.assertFalse(result["passed"])


class TestDivergence(unittest.TestCase):
    def test_valid_levels(self):
        content = load_content()
        for lvl in ["stay_close", "balanced", "free"]:
            result = call_tool(content, "cyberppt_set_content_divergence", {"level": lvl})
            self.assertTrue(result["passed"], f"{lvl} should pass")
            self.assertEqual(result["detail"]["divergence_level"], lvl)

    def test_invalid_level_fails(self):
        content = load_content()
        result = call_tool(content, "cyberppt_set_content_divergence", {"level": "wild"})
        self.assertFalse(result["passed"])


class TestSpecLock(unittest.TestCase):
    def test_lock_spec(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            spec = tmp / "spec.json"
            out = tmp / "lock.json"
            spec.write_text(json.dumps({"canvas": {"width_in": 13.333}, "style": "KPMG-01", "divergence": "balanced"}), encoding="utf-8")
            result = call_tool(content, "cyberppt_lock_spec", {"spec": str(spec), "out": str(out)})
            self.assertTrue(result["passed"])
            lock = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(lock["locked"])
            self.assertEqual(lock["style"], "KPMG-01")

    def test_missing_spec_fails(self):
        content = load_content()
        result = call_tool(content, "cyberppt_lock_spec", {"spec": "/nonexistent/s.json", "out": "/l.json"})
        self.assertFalse(result["passed"])


class TestValidateContentLock(unittest.TestCase):
    def test_valid_lock_passes(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            outline.write_text(json.dumps({"slides": []}), encoding="utf-8")
            lock = tmp / "lock.json"
            # use module A's build_content_lock to produce a real lock with sha256
            import hashlib
            lock.write_text(json.dumps({
                "schema": "cyberppt.slide_content_lock.v1",
                "slide": 1,
                "source_outline": str(outline),
                "source_outline_sha256": hashlib.sha256(outline.read_bytes()).hexdigest(),
                "locked": True,
            }), encoding="utf-8")
            result = call_tool(content, "cyberppt_validate_content_lock", {"lock": str(lock)})
            self.assertTrue(result["passed"])

    def test_tampered_lock_fails(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            out2 = tmp / "outline2.json"
            outline.write_text(json.dumps({"a": 1}), encoding="utf-8")
            out2.write_text(json.dumps({"a": 2}), encoding="utf-8")
            import hashlib
            lock = tmp / "lock.json"
            lock.write_text(json.dumps({
                "schema": "cyberppt.slide_content_lock.v1",
                "slide": 1,
                "source_outline": str(out2),
                "source_outline_sha256": hashlib.sha256(outline.read_bytes()).hexdigest(),
                "locked": True,
            }), encoding="utf-8")
            result = call_tool(content, "cyberppt_validate_content_lock", {"lock": str(lock)})
            self.assertFalse(result["passed"])


class TestValidateComponentSignature(unittest.TestCase):
    def test_locked_signature_passes(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            sig = Path(tmp) / "sig.json"
            sig.write_text(json.dumps({
                "schema": "cyberppt.blueprint_component_signature.v1",
                "slide": 1, "locked": True, "components": [{"id": "c1"}],
            }), encoding="utf-8")
            result = call_tool(content, "cyberppt_validate_component_signature", {"signature": str(sig)})
            self.assertTrue(result["passed"])

    def test_unlocked_signature_fails(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            sig = Path(tmp) / "sig.json"
            sig.write_text(json.dumps({"slide": 1, "locked": False}), encoding="utf-8")
            result = call_tool(content, "cyberppt_validate_component_signature", {"signature": str(sig)})
            self.assertFalse(result["passed"])


class TestAuditAntiFabrication(unittest.TestCase):
    def test_clean_manifest_passes(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            manifest = tmp / "m.json"
            src = tmp / "src.md"
            src.write_text("source", encoding="utf-8")
            manifest.write_text(json.dumps({"slides": []}), encoding="utf-8")
            result = call_tool(content, "cyberppt_audit_anti_fabrication", {"manifest": str(manifest), "sources": [str(src)]})
            self.assertTrue(result["passed"])

    def test_unreferenced_claim_detected(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            manifest = tmp / "m.json"
            src = tmp / "src.md"
            src.write_text("source", encoding="utf-8")
            manifest.write_text(json.dumps({"slides": [
                {"slide": 1, "claims": [{"element": "market_size_2025"}]}
            ]}), encoding="utf-8")
            result = call_tool(content, "cyberppt_audit_anti_fabrication", {"manifest": str(manifest), "sources": [str(src)]})
            self.assertFalse(result["passed"])
            self.assertEqual(result["detail"]["risk_count"], 1)

    def test_missing_sources_fails(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "m.json"
            manifest.write_text(json.dumps({"slides": []}), encoding="utf-8")
            result = call_tool(content, "cyberppt_audit_anti_fabrication", {"manifest": str(manifest), "sources": []})
            self.assertFalse(result["passed"])


class TestSelectStyle(unittest.TestCase):
    def test_all_styles(self):
        content = load_content()
        for style in ["KPMG-01", "McKinsey-02", "BCG-03", "Deloitte-04", "Accenture-05", "EY-06", "PwC-07", "Bain-08"]:
            result = call_tool(content, "cyberppt_select_style", {"style": style})
            self.assertTrue(result["passed"], f"{style} should pass")
            self.assertIn("palette", result["detail"])

    def test_unknown_style_fails(self):
        content = load_content()
        result = call_tool(content, "cyberppt_select_style", {"style": "Unknown"})
        self.assertFalse(result["passed"])

    def test_cli_consistency(self):
        inproc = call_tool(load_content(), "cyberppt_select_style", {"style": "KPMG-01"})
        subproc = call_cli("cyberppt_select_style", {"style": "KPMG-01"})
        self.assertEqual(inproc["detail"]["palette"], subproc["detail"]["palette"])


class TestValidateBrand(unittest.TestCase):
    def test_on_brand_passes(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            used = Path(tmp) / "used.json"
            used.write_text(json.dumps({"colors": ["#00338D", "#FFFFFF"]}), encoding="utf-8")
            result = call_tool(content, "cyberppt_validate_brand", {"style": "KPMG-01", "used_colors": str(used)})
            self.assertTrue(result["passed"])

    def test_off_brand_fails(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as tmp:
            used = Path(tmp) / "used.json"
            used.write_text(json.dumps({"colors": ["#FF0000"]}), encoding="utf-8")
            result = call_tool(content, "cyberppt_validate_brand", {"style": "KPMG-01", "used_colors": str(used)})
            self.assertFalse(result["passed"])
            self.assertEqual(len(result["detail"]["off_brand_colors"]), 1)

    def test_missing_colors_fails(self):
        content = load_content()
        result = call_tool(content, "cyberppt_validate_brand", {"style": "KPMG-01", "used_colors": "/nonexistent/u.json"})
        self.assertFalse(result["passed"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_style_cli_contract(self):
        inproc = call_tool(load_content(), "cyberppt_select_style", {"style": "PwC-07"})
        subproc = call_cli("cyberppt_select_style", {"style": "PwC-07"})
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["detail"]["palette"]["accent"], subproc["detail"]["palette"]["accent"])

    def test_divergence_cli_contract(self):
        inproc = call_tool(load_content(), "cyberppt_set_content_divergence", {"level": "free"})
        subproc = call_cli("cyberppt_set_content_divergence", {"level": "free"})
        self.assertEqual(inproc["detail"]["divergence_level"], subproc["detail"]["divergence_level"])


class TestSourceAnalysis(unittest.TestCase):
    def test_analyze_source_basic(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s.txt"
            src.write_text("市场在Q3增长了20%，但亚太下滑5%。\n我们的平台可处理规模化请求。\n", encoding="utf-8")
            res = call_tool(content, "cyberppt_analyze_source", {"source": str(src), "title": "Demo"})
            self.assertTrue(res["passed"])
            self.assertEqual(res["detail"]["title"], "Demo")
            self.assertGreaterEqual(res["detail"]["evidence_count"], 2)

    def test_analyze_source_missing_file(self):
        content = load_content()
        res = call_tool(content, "cyberppt_analyze_source", {"source": "/nonexistent/s.txt"})
        self.assertFalse(res["passed"])

    def test_analyze_source_evidence_classification(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s.txt"
            src.write_text("营收增长20%。\n我们是领先平台\n", encoding="utf-8")
            res = call_tool(content, "cyberppt_analyze_source", {"source": str(src)})
            types = {e["evidence_type"] for e in res["detail"]["evidence_table"]}
            self.assertIn("data", types)
            self.assertIn("fact", types)

    def test_analyze_source_cli_contract(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s.txt"
            src.write_text("市场增长20%\n", encoding="utf-8")
            inproc = call_tool(load_content(), "cyberppt_analyze_source", {"source": str(src)})
            subproc = call_cli("cyberppt_analyze_source", {"source": str(src)})
            self.assertEqual(inproc["passed"], subproc["passed"])
            self.assertEqual(inproc["detail"]["evidence_count"], subproc["detail"]["evidence_count"])


class TestStoryline(unittest.TestCase):
    def test_generate_storyline_basic(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "o.json"
            out.write_text(json.dumps({"slides": [{"title": "A"}, {"title": "B"}, {"title": "C"}]}), encoding="utf-8")
            res = call_tool(content, "cyberppt_generate_storyline", {"outline": str(out), "audience": "executive"})
            self.assertTrue(res["passed"])
            self.assertEqual(len(res["detail"]["alternatives"]), 3)
            self.assertEqual(res["detail"]["recommended"], "alt-1")

    def test_generate_storyline_two_alternatives(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "o.json"
            out.write_text(json.dumps({"slides": [{"title": "A"}, {"title": "B"}]}), encoding="utf-8")
            res = call_tool(content, "cyberppt_generate_storyline", {"outline": str(out), "alternatives": 2})
            self.assertEqual(len(res["detail"]["alternatives"]), 2)

    def test_generate_storyline_missing_outline(self):
        content = load_content()
        res = call_tool(content, "cyberppt_generate_storyline", {"outline": "/nonexistent/o.json"})
        self.assertFalse(res["passed"])

    def test_generate_storyline_audience_arc(self):
        content = load_content()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "o.json"
            out.write_text(json.dumps({"slides": [{"title": "A"}]}), encoding="utf-8")
            exec_first = call_tool(content, "cyberppt_generate_storyline", {"outline": str(out), "audience": "executive"})
            self.assertEqual(exec_first["detail"]["alternatives"][0]["narrative"], "悬念/倒置")


if __name__ == "__main__":
    unittest.main()