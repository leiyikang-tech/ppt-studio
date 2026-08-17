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


SCRIPT_PATH = Path(__file__).with_name("mcp_quality_gate.py")
VALIDATOR_PATH = Path(__file__).with_name("validate_pptx.py")


def load_gate():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"gate is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_quality_gate", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load gate module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_validator():
    spec = importlib.util.spec_from_file_location("cyber_ppt_validate_pptx", VALIDATOR_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_pptx(path, *, text="Native editable text shape"):
    presentation_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>"""
    slide_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr><p:sp><p:nvSpPr><p:cNvPr id="2" name="txt"><a:hlinkClick r:id=""/></p:cNvPr><p:cNvSpPr><a:txBox/></p:cNvSpPr><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="500000" y="500000"/><a:ext cx="3000000" cy="1000000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="2400"/><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/></Relationships>"""
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/></Types>"""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>')
        z.writestr("ppt/presentation.xml", presentation_xml)
        z.writestr("ppt/_rels/presentation.xml.rels", rels)
        z.writestr("ppt/slides/_rels/slide1.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
        z.writestr("ppt/slides/slide1.xml", slide_xml)


def call_tool(gate, tool, args):
    return gate.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestGateRegistry(unittest.TestCase):
    def test_17_tools_registered(self):
        gate = load_gate()
        expected = {
            "cyberppt_validate_dual_gate", "cyberppt_validate_strict", "cyberppt_lock_content",
            "cyberppt_sign_component", "cyberppt_register_visual_element", "cyberppt_validate_curve_trace",
            "cyberppt_validate_typography", "cyberppt_validate_visual_qa", "cyberppt_validate_anti_fabrication",
            "cyberppt_validate_page_approval", "cyberppt_validate_spatial", "cyberppt_validate_container_overflow",
            "cyberppt_validate_table_typography", "cyberppt_validate_label_collision",
            "cyberppt_validate_overlap", "cyberppt_validate_render_geometry",
            "cyberppt_generate_validation_report",
        }
        self.assertTrue(expected.issubset(set(gate.TOOLS)))
        self.assertEqual(len(gate.TOOLS), 17)

    def test_list_tools_output(self):
        gate = load_gate()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(gate.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 17)

    def test_every_tool_valid_json_report_shape(self):
        gate = load_gate()
        for tool in gate.IMPL:
            result = call_tool(gate, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)
            self.assertRegex(result["schema"], r"^cyberppt\.")

    def test_every_tool_rejects_missing_required_args(self):
        gate = load_gate()
        for tool in gate.IMPL:
            result = call_tool(gate, tool, {})
            self.assertFalse(result["passed"], f"{tool} should fail with missing args")


class TestDualGate(unittest.TestCase):
    def test_dual_gate_valid_ppt_passes(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            pptx = Path(tmp) / "deck.pptx"
            make_pptx(pptx)
            result = call_tool(gate, "cyberppt_validate_dual_gate", {"pptx": str(pptx)})
            self.assertIn("passed", result)

    def test_dual_gate_missing_file(self):
        gate = load_gate()
        result = call_tool(gate, "cyberppt_validate_dual_gate", {"pptx": "/nonexistent/x.pptx"})
        self.assertFalse(result["passed"])


class TestStrict(unittest.TestCase):
    def test_strict_valid_ppt(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            pptx = Path(tmp) / "deck.pptx"
            make_pptx(pptx)
            result = call_tool(gate, "cyberppt_validate_strict", {"pptx": str(pptx), "strict": True})
            self.assertIn("passed", result)
            self.assertIn("error_count", result["detail"])

    def test_strict_missing_file(self):
        gate = load_gate()
        result = call_tool(gate, "cyberppt_validate_strict", {"pptx": "/nonexistent/x.pptx"})
        self.assertFalse(result["passed"])


class TestVisualQA(unittest.TestCase):
    def test_visual_qa_missing_file(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            pptx = Path(tmp) / "deck.pptx"
            make_pptx(pptx)
            result = call_tool(gate, "cyberppt_validate_visual_qa", {"pptx": str(pptx), "visual_qa": "/nonexistent/qa.json"})
            self.assertFalse(result["passed"])


class TestContentLock(unittest.TestCase):
    def _valid_outline(self):
        return {
            "slides": [
                {
                    "slide": 1,
                    "title": "T", "subtitle": "S", "charts": [], "tables": [],
                    "kpis": [], "annotations": [], "so_what": [], "evidence_ids": [],
                    "required_components": [],
                }
            ]
        }

    def test_lock_content_basic(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            outline.write_text(json.dumps(self._valid_outline()), encoding="utf-8")
            out = tmp / "lock.json"
            result = call_tool(gate, "cyberppt_lock_content", {"outline": str(outline), "slide": 1, "out": str(out)})
            self.assertTrue(result["passed"])
            self.assertTrue(out.exists())
            self.assertRegex(out.read_text(encoding="utf-8"), "sha256")


class TestComponentSign(unittest.TestCase):
    def test_sign_component_basic(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            blueprint = tmp / "bp.json"
            content_lock = tmp / "lock.json"
            components = tmp / "components.json"
            out = tmp / "sig.json"
            blueprint.write_text(json.dumps({"slide": 1}), encoding="utf-8")
            content_lock.write_text(json.dumps({"hash": "abc"}), encoding="utf-8")
            components.write_text(json.dumps({"components": [
                {"id": "c1", "type": "rect", "priority": "P0", "required_subcomponents": ["s1"], "must_preserve_type": True}
            ]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_sign_component", {
                "blueprint": str(blueprint), "content_lock": str(content_lock),
                "components": str(components), "slide": 1, "out": str(out),
            })
            self.assertTrue(result["passed"])
            self.assertTrue(out.exists())


class TestVisualElementRegister(unittest.TestCase):
    def test_register_p0_p1_p2_tolerances(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            elements = tmp / "elements.json"
            reg = tmp / "registry.json"
            elements.write_text(json.dumps({"slide": 1, "elements": [
                {"id": "kpi", "role": "title", "priority": "P0", "bbox": [0, 0, 200, 100]},
                {"id": "sub", "role": "subtitle", "priority": "P1", "bbox": [10, 10, 150, 50]},
                {"id": "deco", "role": "decor", "priority": "P2", "bbox": [5, 5, 20, 20]},
            ]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_register_visual_element", {
                "registry": str(reg), "elements": str(elements),
            })
            self.assertTrue(result["passed"])
            data = json.loads(reg.read_text(encoding="utf-8"))
            self.assertEqual(len(data["elements"]), 3)
            tols = {e["id"]: e["tolerance_px"] for e in data["elements"]}
            self.assertEqual(tols, {"kpi": 3, "sub": 4, "deco": 6})


class TestCurveTrace(unittest.TestCase):
    def test_curve_trace_sufficient_points(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "trace.json"
            p.write_text(json.dumps({"curves": [{"id": "c1", "sample_points": 20}, {"id": "c2", "sample_points": 16}]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_curve_trace", {"trace_report": str(p)})
            self.assertTrue(result["passed"])

    def test_curve_trace_insufficient_points(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "trace.json"
            p.write_text(json.dumps({"curves": [{"id": "c1", "sample_points": 4}]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_curve_trace", {"trace_report": str(p)})
            self.assertFalse(result["passed"])


class TestAntiFabrication(unittest.TestCase):
    def test_all_claims_traced_pass(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            src = tmp / "source.json"
            claims = tmp / "claims.json"
            src.write_text(json.dumps({"facts": [{"fact_id": "f1"}, {"fact_id": "f2"}]}), encoding="utf-8")
            claims.write_text(json.dumps({"claims": [{"fact_id": "f1"}, {"fact_id": "f2"}]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_anti_fabrication", {"source_analysis": str(src), "deck_claims": str(claims)})
            self.assertTrue(result["passed"])

    def test_untraced_claim_fails(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            src = tmp / "source.json"
            claims = tmp / "claims.json"
            src.write_text(json.dumps({"facts": [{"fact_id": "f1"}]}), encoding="utf-8")
            claims.write_text(json.dumps({"claims": [{"fact_id": "f99"}]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_anti_fabrication", {"source_analysis": str(src), "deck_claims": str(claims)})
            self.assertFalse(result["passed"])


class TestPageApproval(unittest.TestCase):
    def test_single_page_mode_passes(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "manifest.json"
            p.write_text(json.dumps({"page_execution": {"mode": "single_page"}}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_page_approval", {"manifest": str(p)})
            self.assertTrue(result["passed"])

    def test_batch_mode_fails(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "manifest.json"
            p.write_text(json.dumps({"page_execution": {"mode": "batch"}}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_page_approval", {"manifest": str(p)})
            self.assertFalse(result["passed"])


class TestSpatial(unittest.TestCase):
    def test_within_tolerance_passes(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            reg = tmp / "reg.json"
            delta = tmp / "delta.json"
            reg.write_text(json.dumps({"elements": []}), encoding="utf-8")
            delta.write_text(json.dumps({"center_deviation_pct": 1.2, "key_node_deviation_px": 4}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_spatial", {"registry": str(reg), "bbox_delta": str(delta)})
            self.assertTrue(result["passed"])

    def test_exceeds_tolerance_fails(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            reg = tmp / "reg.json"
            delta = tmp / "delta.json"
            reg.write_text(json.dumps({"elements": []}), encoding="utf-8")
            delta.write_text(json.dumps({"center_deviation_pct": 5.0, "key_node_deviation_px": 9}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_spatial", {"registry": str(reg), "bbox_delta": str(delta)})
            self.assertFalse(result["passed"])


class TestJsonGates(unittest.TestCase):
    def _param_json_gate(self, tool):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "analysis.json"
            p.write_text(json.dumps(self._sample(tool)), encoding="utf-8")
            result = call_tool(gate, tool, {"analysis": str(p)})
            self.assertTrue(result["passed"], f"{tool} should pass for clean analysis: {result['detail']}")

    def _sample(self, tool):
        if tool == "cyberppt_validate_typography":
            return {"failures": []}
        if tool == "cyberppt_validate_container_overflow":
            return {"overflows": []}
        if tool == "cyberppt_validate_table_typography":
            return {"failures": []}
        return {"collisions": []}

    def test_typography_clean(self):
        self._param_json_gate("cyberppt_validate_typography")

    def test_typography_failure(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "analysis.json"
            p.write_text(json.dumps({"failures": [{"code": "T7"}]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_validate_typography", {"analysis": str(p)})
            self.assertFalse(result["passed"])

    def test_container_overflow_clean(self):
        self._param_json_gate("cyberppt_validate_container_overflow")

    def test_table_typography_clean(self):
        self._param_json_gate("cyberppt_validate_table_typography")

    def test_label_collision_clean(self):
        self._param_json_gate("cyberppt_validate_label_collision")


class TestGenerateReport(unittest.TestCase):
    def test_merge_reports(self):
        gate = load_gate()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            r1 = tmp / "r1.json"
            r2 = tmp / "r2.json"
            out = tmp / "merged.json"
            r1.write_text(json.dumps({"errors": [{"code": "E1"}], "warnings": []}), encoding="utf-8")
            r2.write_text(json.dumps({"errors": [], "warnings": [{"code": "W1"}]}), encoding="utf-8")
            result = call_tool(gate, "cyberppt_generate_validation_report", {"files": [str(r1), str(r2)], "out": str(out)})
            self.assertTrue(result["passed"])
            merged = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(len(merged["errors"]), 1)
            self.assertEqual(len(merged["warnings"]), 1)


class TestSkillMcpConsistency(unittest.TestCase):
    def test_cli_contract_matches_inprocess_for_dual_gate(self):
        for args in [
            {"pptx": "/nonexistent/x.pptx"},
            {"pptx": "/a/b.pptx", "manifest": "/m.json"},
        ]:
            inproc = call_tool(load_gate(), "cyberppt_validate_dual_gate", args)
            subproc = call_cli("cyberppt_validate_dual_gate", args)
            self.assertEqual(inproc["passed"], subproc["passed"])
            self.assertEqual(inproc["schema"], subproc["schema"])

    def test_cli_contract_matches_inprocess_for_lock_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "outline.json"
            outline.write_text(json.dumps({"slides": [
                {"slide": 1, "title": "T", "subtitle": "S", "charts": [], "tables": [], "kpis": [],
                 "annotations": [], "so_what": [], "evidence_ids": [], "required_components": []}
            ]}), encoding="utf-8")
            in_out = tmp / "in_lock.json"
            sub_out = tmp / "sub_lock.json"
            in_args = {"outline": str(outline), "slide": 1, "out": str(in_out)}
            sub_args = {"outline": str(outline), "slide": 1, "out": str(sub_out)}
            inproc = call_tool(load_gate(), "cyberppt_lock_content", in_args)
            subproc = call_cli("cyberppt_lock_content", sub_args)
            self.assertEqual(inproc["passed"], subproc["passed"])
            self.assertEqual(json.loads(in_out.read_text(encoding="utf-8")), json.loads(sub_out.read_text(encoding="utf-8")))


class TestOverlapGate(unittest.TestCase):
    def _spec(self, body: dict):
        return {"canvas": {"width": 13.333, "height": 7.5}, "slides": [body]}

    def _write(self, tmp: Path, body: dict):
        fp = tmp / "spec.json"
        fp.write_text(json.dumps(self._spec(body)), encoding="utf-8")
        return str(fp)

    def test_clean_layout_passes(self):
        with tempfile.TemporaryDirectory() as d:
            fp = self._write(Path(d), {"texts": [{"x": 1, "y": 1, "w": 2, "h": 0.5, "text": "A"},
                                                {"x": 4, "y": 1, "w": 2, "h": 0.5, "text": "B"}]})
            res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": fp})
            self.assertTrue(res["passed"])
            self.assertEqual(res["detail"]["defect_count"], 0)

    def test_text_under_opaque_fill_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            fp = self._write(Path(d), {"texts": [{"x": 0.5, "y": 6.4, "w": 5, "h": 0.5, "text": "结论"}],
                                       "shapes": [{"type": "rect", "x": 0, "y": 6.4, "w": 12, "h": 0.6,
                                                   "fill": "#8B1E1E"}]})
            res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": fp})
            self.assertFalse(res["passed"])
            self.assertTrue(any(d["type"] == "text-covered" for d in res["detail"]["defects"]))

    def test_text_raised_over_fill_via_z_is_legal(self):
        with tempfile.TemporaryDirectory() as d:
            fp = self._write(Path(d), {"texts": [{"x": 0.5, "y": 6.4, "w": 5, "h": 0.5, "text": "结论", "z": 15}],
                                       "shapes": [{"type": "rect", "x": 0, "y": 6.4, "w": 12, "h": 0.6,
                                                   "fill": "#8B1E1E", "z": 10}]})
            res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": fp})
            self.assertTrue(res["passed"], str(res))

    def test_text_text_collision_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            fp = self._write(Path(d), {"texts": [{"x": 1, "y": 1, "w": 2, "h": 0.5, "text": "A"},
                                                {"x": 2, "y": 1, "w": 2, "h": 0.5, "text": "B"}]})
            res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": fp})
            self.assertFalse(res["passed"])
            self.assertTrue(any(d["type"] == "text-text" for d in res["detail"]["defects"]))

    def test_thin_divider_line_not_a_cover(self):
        with tempfile.TemporaryDirectory() as d:
            fp = self._write(Path(d), {"texts": [{"x": 1, "y": 1, "w": 2, "h": 0.5, "text": "A"}],
                                       "shapes": [{"type": "rect", "x": 0, "y": 1.74, "w": 12, "h": 0.01,
                                                   "fill": "#D6D6D2"}]})
            res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": fp})
            self.assertTrue(res["passed"], str(res))

    def test_fill_over_own_track_is_legal(self):
        with tempfile.TemporaryDirectory() as d:
            fp = self._write(Path(d), {"shapes": [{"type": "rect", "x": 8, "y": 3, "w": 4, "h": 0.14,
                                                   "fill": "#E3E3DE"},
                                                  {"type": "rect", "x": 8, "y": 3, "w": 1.5, "h": 0.14,
                                                   "fill": "#8B1E1E", "z": 12}]})
            res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": fp})
            self.assertTrue(res["passed"], str(res))

    def test_missing_spec_fails(self):
        res = call_tool(load_gate(), "cyberppt_validate_overlap", {"spec": "/nonexistent/x.json"})
        self.assertFalse(res["passed"])


if __name__ == "__main__":
    unittest.main()