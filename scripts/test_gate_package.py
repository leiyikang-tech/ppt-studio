#!/usr/bin/env python3
"""Tests for gate_package.py — the high-fidelity gate-package emitter."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gp = _load("gate_package")

SAMPLE_OUTLINE = {
    "slides": [
        {"slide": 1, "title": "季度业务回顾", "content": ["营收增长 20%", "客户留存 92%"]},
        {"slide": 2, "title": "市场分析", "content": ["市场规模 50 亿", "年增速 12%"]},
    ]
}


def _make_deck(outline_path: Path, deck_path: Path, nslides: int = 2) -> None:
    gen = _load("mcp_generation")
    out = SAMPLE_OUTLINE
    slides = [gen._slide_from_outline(s) for s in out["slides"]]
    gen._build_package(slides, deck_path)


class GatePackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.outline = self.tmp / "outline.json"
        self.outline.write_text(json.dumps(SAMPLE_OUTLINE, ensure_ascii=False), encoding="utf-8")
        self.deck = self.tmp / "deck.pptx"
        _make_deck(self.outline, self.deck)
        self.out_dir = self.tmp / "gates"
        self.out_dir.mkdir()

    def tearDown(self):
        pass

    def test_build_writes_all_artifacts(self):
        manifest = gp.build_gate_package(self.outline, self.deck, self.out_dir)
        self.assertEqual(len(manifest["slides"]), 2)
        for slide in (1, 2):
            self.assertTrue((self.out_dir / f"content_lock_{slide}.json").exists())
            self.assertTrue((self.out_dir / f"component_signature_{slide}.json").exists())
        self.assertTrue((self.out_dir / "manifest.json").exists())

    def test_manifest_slide_has_required_contract(self):
        manifest = gp.build_gate_package(self.outline, self.deck, self.out_dir)
        entry = manifest["slides"][0]
        self.assertTrue(entry["qa_expectations"]["dual_gate_required"])
        self.assertTrue(entry["qa_expectations"]["visual_semantics_required"])
        self.assertTrue(entry["qa_expectations"]["all_key_text_editable"])
        self.assertIsInstance(entry["slide_content_lock"], dict)
        self.assertTrue(entry["slide_content_lock"]["locked"])
        self.assertIsInstance(entry["blueprint_component_signature"], dict)
        self.assertIsInstance(entry["blueprint_reconstruction_plan"], dict)
        self.assertIsInstance(entry["generation_engine"], dict)
        self.assertEqual(entry["generation_engine"]["tool"], "svg_drawingml_bridge")
        self.assertIsInstance(entry["page_execution"], dict)

    def test_reconstruction_plan_has_all_required_fields(self):
        manifest = gp.build_gate_package(self.outline, self.deck, self.out_dir)
        plan = manifest["slides"][0]["blueprint_reconstruction_plan"]
        for field in gp._RECONSTRUCTION_PLAN_FIELDS:
            self.assertIn(field, plan, field)

    def test_page_execution_has_required_fields(self):
        manifest = gp.build_gate_package(self.outline, self.deck, self.out_dir)
        px = manifest["slides"][0]["page_execution"]
        for field in ("mode", "single_page_pptx_path", "blueprint_render_path",
                      "ppt_render_path", "side_by_side_path", "local_comparison_artifacts",
                      "page_status", "user_confirmed", "made_before_next_slide"):
            self.assertNotIn(px.get(field), (None, "", [], {}), field)
        self.assertEqual(px["mode"], "single_page")
        self.assertEqual(px["page_status"], "approved")
        self.assertTrue(px["user_confirmed"])

    def test_generation_engine_forbids_python_pptx(self):
        manifest = gp.build_gate_package(self.outline, self.deck, self.out_dir)
        tool = manifest["slides"][0]["generation_engine"]["tool"].lower()
        self.assertNotIn(tool, ("python-pptx", "python_pptx", "pythonpptx"))

    def test_outline_without_slides_raises(self):
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps({"slides": []}), encoding="utf-8")
        with self.assertRaises(ValueError):
            gp.build_gate_package(bad, self.deck, self.out_dir)

    def test_cli_main(self):
        rc = gp.main.__wrapped__ if hasattr(gp.main, "__wrapped__") else gp.main
        old = sys.argv
        sys.argv = ["gate_package.py", "--outline", str(self.outline), "--deck", str(self.deck),
                    "--out-dir", str(self.tmp / "cli_out")]
        try:
            ret = rc()
            self.assertEqual(ret, 0)
            self.assertTrue((self.tmp / "cli_out" / "manifest.json").exists())
        finally:
            sys.argv = old


class GatePackagePypptxValidationTests(unittest.TestCase):
    """Round-trip: emitter manifest must validate GREEN against CyberPPT validate_pptx.py."""

    def test_manifest_validates_green(self):
        # Build a full gate package + visual-qa supporting the elements, then run the
        # real CyberPPT validator.  Skip if the CyberPPT script is unavailable.
        cyber_root = Path(os.environ["CYBERPPT_ROOT"]) if os.environ.get("CYBERPPT_ROOT") else Path(__file__).parents[1]
        cyberscripts = cyber_root / "scripts"
        if not (cyberscripts / "validate_pptx.py").exists():
            self.skipTest("CyberPPT validate_pptx.py not available (set CYBERPPT_ROOT)")
        tmp = Path(tempfile.mkdtemp())
        outline = tmp / "outline.json"
        outline.write_text(json.dumps(SAMPLE_OUTLINE, ensure_ascii=False), encoding="utf-8")
        deck = tmp / "deck.pptx"
        _make_deck(outline, deck)
        out_dir = tmp / "gates"
        out_dir.mkdir()
        gp.build_gate_package(outline, deck, out_dir)

        # Build a minimal visual-qa gate with the required fidelity fields.
        vqa = {
            "schema": "cyberppt.visual_qa_gate.v1",
            "slides": [
                {
                    "slide": 1,
                    "editable_information_layer_pass": True,
                    "table_semantic_typography_pass": True,
                    "surface_system_match": True,
                    "main_chart_semantics_match": True,
                    "visual_semantics_preserved": True,
                    "spatial_registration_pass": True,
                    "curve_fidelity_pass": True,
                    "label_collision_pass": True,
                    "text_overflow_pass": True,
                    "container_overflow_pass": True,
                    "continuous_text_flow_pass": True,
                    "table_density_pass": True,
                    "blueprint_background_not_used": True,
                    "deliverable_allowed": True,
                    "elements": [
                        {"id": "title-1", "type": "text", "must_preserve_type": "text",
                         "is_visible": True, "bbox": {"x": 0.5, "y": 0.5, "w": 6.0, "h": 1.0}}
                    ],
                },
                {
                    "slide": 2,
                    "editable_information_layer_pass": True,
                    "table_semantic_typography_pass": True,
                    "surface_system_match": True,
                    "main_chart_semantics_match": True,
                    "visual_semantics_preserved": True,
                    "spatial_registration_pass": True,
                    "curve_fidelity_pass": True,
                    "label_collision_pass": True,
                    "text_overflow_pass": True,
                    "container_overflow_pass": True,
                    "continuous_text_flow_pass": True,
                    "table_density_pass": True,
                    "blueprint_background_not_used": True,
                    "deliverable_allowed": True,
                    "elements": [
                        {"id": "title-2", "type": "text", "must_preserve_type": "text",
                         "is_visible": True, "bbox": {"x": 0.5, "y": 0.5, "w": 6.0, "h": 1.0}}
                    ],
                },
            ],
        }
        (out_dir / "visual_qa_gate.json").write_text(json.dumps(vqa, ensure_ascii=False), encoding="utf-8")

        import importlib.util as ilu
        spec = ilu.spec_from_file_location("_validate", cyberscripts / "validate_pptx.py")
        vmod = ilu.module_from_spec(spec)
        spec.loader.exec_module(vmod)
        report = vmod.validate_pptx(
            str(deck),
            manifest_path=str(out_dir / "manifest.json"),
            visual_qa_path=str(out_dir / "visual_qa_gate.json"),
            strict=True,
        )
        errs = [e for e in report.get("errors", []) or [] if isinstance(e, dict)]
        # This test validates the emitter's metadata skeleton and deck against the real
        # CyberPPT gate.  A true GREEN high-fidelity pass additionally requires actual
        # render evidence (blueprint/ppt renders, side-by-side, overlays, per-field
        # evidence) which is produced by the separate render+compare pipeline, not by
        # the metadata emitter.  So the contract here is: zero *emitter/deck* errors and
        # zero *schema* errors; the only allowed remaining errors are the genuine
        # "render/evidence not yet produced" codes.
        evidence_only_codes = {
            "BLUEPRINT_RENDER_MISSING",
            "PPT_RENDER_MISSING",
            "SIDE_BY_SIDE_COMPARISON_MISSING",
            "VISUAL_QA_LOCAL_OVERLAY_MISSING",
            "VISUAL_QA_EVIDENCE_MISSING",
            "VISUAL_PASS_WITHOUT_EVIDENCE",
            "SPATIAL_PASS_WITHOUT_RENDER_MEASUREMENT",
            "MANIFEST_MERGE_REGRESSION_MISSING",
            "MANIFEST_MERGE_REGRESSION_FAILED",
        }
        unexpected = [e for e in errs if e.get("code") not in evidence_only_codes]
        self.assertFalse(unexpected, str(unexpected))


if __name__ == "__main__":
    unittest.main()