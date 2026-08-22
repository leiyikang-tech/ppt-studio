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


SCRIPT_PATH = Path(__file__).with_name("mcp_orchestrate.py")


def load_orch():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"orchestrate is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_orchestrate", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load orchestrate module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(orch, tool, args):
    return orch.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestOrchRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        orch = load_orch()
        expected = {
            "cyberppt_select_skill", "cyberppt_select_engine", "cyberppt_select_template",
            "cyberppt_resolve_conflict", "cyberppt_apply_constraints", "cyberppt_orchestrate_flow",
            "cyberppt_record_decision",
        }
        self.assertTrue(expected.issubset(set(orch.TOOLS)))
        self.assertEqual(len(orch.TOOLS), 7)

    def test_list_tools_output(self):
        orch = load_orch()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(orch.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 7)

    def test_every_tool_valid_json_report_shape(self):
        orch = load_orch()
        for tool in orch.IMPL:
            result = call_tool(orch, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)
            self.assertRegex(result["schema"], r"^cyberppt\.")


class TestSelectSkill(unittest.TestCase):
    def test_infographic_intent(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "帮我做一份新能源汽车行业信息图"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["best_capability"], "CAP-IG-003")
        self.assertEqual(result["detail"]["primary"]["source"], "AntV")

    def test_scientific_intent(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "画一个生物实验的 scientific chart"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["best_capability"], "CAP-SC-001")

    def test_flowchart_intent(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "画一个支付系统流程图"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["best_capability"], "CAP-DG-001")

    def test_poster_intent(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "做一张招聘海报"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["best_capability"], "CAP-PS-001")

    def test_mermaid_intent(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "把这段 mermaid 转成图"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["best_capability"], "CAP-DG-008")

    def test_mindmap_intent(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "把这段文字做成思维导图"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["best_capability"], "CAP-MM-001")

    def test_chart_with_asset_type(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "做一个销售图表", "asset_type": "chart"})
        self.assertTrue(result["passed"])
        self.assertIn("engine", result["detail"]["primary"])

    def test_no_match_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": "zzzq 无法识别的无意义描述 123"})
        self.assertFalse(result["passed"])

    def test_empty_requirement_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_skill", {"requirement": ""})
        self.assertFalse(result["passed"])


class TestSelectEngine(unittest.TestCase):
    def test_routes(self):
        orch = load_orch()
        cases = {"infographic": "AntV", "diagram": "DD", "science": "Scipilot", "animation": "PPTM", "video": "Remotion", "table": "GT", "map": "Folium"}
        for asset, expected in cases.items():
            result = call_tool(orch, "cyberppt_select_engine", {"asset_type": asset})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["engine"], expected)

    def test_pptx_suffix(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_engine", {"asset_type": "slide.pptx"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["engine"], "CyberPPT")

    def test_unknown_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_engine", {"asset_type": "hologram"})
        self.assertFalse(result["passed"])

    def test_missing_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_engine", {})
        self.assertFalse(result["passed"])


class TestSelectTemplate(unittest.TestCase):
    def test_explicit_style(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_template", {"style": "KPMG-01"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["family"], "kpmg")

    def test_auto_finance(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_template", {"content_type": "financial results", "audience": "bank investors"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["style"], "KPMG-01")

    def test_auto_strategy(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_template", {"content_type": "market strategy", "audience": "consulting exec"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["style"], "McKinsey-02")

    def test_unknown_style_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_select_template", {"style": "NOT-A-STYLE"})
        self.assertFalse(result["passed"])

    def test_all_styles_known(self):
        orch = load_orch()
        for style in orch.CONSULTING_STYLES:
            result = call_tool(orch, "cyberppt_select_template", {"style": style})
            self.assertTrue(result["passed"], f"{style} should be selectable")


class TestResolveConflict(unittest.TestCase):
    def test_diagram_engines(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_resolve_conflict", {"candidates": ["CAP-DG-001", "CAP-DG-007", "CAP-DG-012"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["primary"], "CAP-DG-001")
        self.assertEqual(result["detail"]["primary_source"], "DD")
        ranked = [r["capability"] for r in result["detail"]["ranked"]]
        self.assertEqual(ranked[0], "CAP-DG-001")

    def test_priority_order(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_resolve_conflict", {"candidates": ["CAP-SC-001", "CAP-TB-001"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["primary_source"], "Scipilot")

    def test_empty_candidates_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_resolve_conflict", {"candidates": []})
        self.assertFalse(result["passed"])

    def test_unknown_candidates_skipped(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_resolve_conflict", {"candidates": ["CAP-XX-999", "CAP-DG-001"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["primary"], "CAP-DG-001")


class TestApplyConstraints(unittest.TestCase):
    def test_clean_plan_passes(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_apply_constraints", {"plan": ["generate with pptxgenjs", "page by page approval"]})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["violations"], [])

    def test_python_pptx_forbidden(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_apply_constraints", {"plan": ["use python-pptx to build the deck"]})
        self.assertFalse(result["passed"])
        self.assertEqual(result["detail"]["violations"][0]["constraint"], "python-pptx")

    def test_batch_generate_forbidden(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_apply_constraints", {"plan": ["generate_all with final_deck=True"]})
        self.assertFalse(result["passed"])
        self.assertEqual(result["detail"]["violations"][0]["constraint"], "batch-generate")

    def test_imagegen_evidence_forbidden(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_apply_constraints", {"plan": ["source='imagegen' market size"]})
        self.assertFalse(result["passed"])
        self.assertEqual(result["detail"]["violations"][0]["constraint"], "imagegen-evidence")

    def test_target_file_scan(self):
        orch = load_orch()
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "plan.txt"
            f.write_text("python-pptx used here", encoding="utf-8")
            result = call_tool(orch, "cyberppt_apply_constraints", {"target": str(f)})
            self.assertFalse(result["passed"])

    def test_dials_mismatch_forbidden(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_apply_constraints", {"plan": ["uniform deck but claim RHYTHM=3 movement"]})
        self.assertFalse(result["passed"])
        names = {v["constraint"] for v in result["detail"]["violations"]}
        self.assertIn("dials-mismatch", names)

    def test_dials_absent_forbidden(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_apply_constraints", {"plan": ["generate the whole deck without setting dials"]})
        self.assertFalse(result["passed"])
        names = {v["constraint"] for v in result["detail"]["violations"]}
        self.assertIn("dials-absent", names)


class TestOrchestrateFlow(unittest.TestCase):
    def test_generate_flow(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_orchestrate_flow", {"requirement": "new deck", "route": "generate-pptx"})
        self.assertTrue(result["passed"])
        phases = [p["phase"] for p in result["detail"]["phases"]]
        self.assertEqual(phases, ["analysis", "blueprint", "rebuild"])

    def test_bad_route_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_orchestrate_flow", {"requirement": "x", "route": "nonsense"})
        self.assertFalse(result["passed"])

    def test_missing_requirement_fails(self):
        orch = load_orch()
        result = call_tool(orch, "cyberppt_orchestrate_flow", {"requirement": ""})
        self.assertFalse(result["passed"])


class TestRecordDecision(unittest.TestCase):
    def test_record_decision(self):
        orch = load_orch()
        with tempfile.TemporaryDirectory() as tmp:
            log = str(Path(tmp) / "decisions.jsonl")
            result = call_tool(orch, "cyberppt_record_decision", {"log": log, "decision": "route=generate-pptx"})
            self.assertTrue(result["passed"])
            self.assertTrue(Path(log).exists())
            self.assertTrue(result["detail"]["digest"])
            self.assertEqual(len(Path(log).read_text(encoding="utf-8").splitlines()), 1)

    def test_missing_decision_fails(self):
        orch = load_orch()
        with tempfile.TemporaryDirectory() as tmp:
            log = str(Path(tmp) / "decisions.jsonl")
            result = call_tool(orch, "cyberppt_record_decision", {"log": log, "decision": ""})
            self.assertFalse(result["passed"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_select_skill_cli_contract(self):
        inproc = call_tool(load_orch(), "cyberppt_select_skill", {"requirement": "海报"})
        subproc = call_cli("cyberppt_select_skill", {"requirement": "海报"})
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["detail"]["best_capability"], subproc["detail"]["best_capability"])

    def test_resolve_conflict_cli_contract(self):
        inproc = call_tool(load_orch(), "cyberppt_resolve_conflict", {"candidates": ["CAP-DG-001", "CAP-DG-012"]})
        subproc = call_cli("cyberppt_resolve_conflict", {"candidates": ["CAP-DG-001", "CAP-DG-012"]})
        self.assertEqual(inproc["detail"]["primary"], subproc["detail"]["primary"])


if __name__ == "__main__":
    unittest.main()