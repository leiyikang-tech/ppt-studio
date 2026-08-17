from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path


SCRIPT_PATH = Path(__file__).with_name("mcp_motion.py")


def load_motion():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"motion is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_motion", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load motion module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(motion, tool, args):
    return motion.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        motion = load_motion()
        expected = {
            "cyberppt_apply_animation", "cyberppt_validate_effect", "cyberppt_auto_animate",
            "cyberppt_create_motion_path", "cyberppt_apply_transition",
            "cyberppt_apply_morph_transition", "cyberppt_create_manim_animation",
            "cyberppt_embed_animation", "cyberppt_convert_pptx_to_video",
            "cyberppt_generate_video", "cyberppt_generate_narration",
            "cyberppt_sync_narration", "cyberppt_embed_subtitle",
            "cyberppt_run_presentation_agent",
        }
        self.assertTrue(expected.issubset(set(motion.TOOLS)))
        self.assertEqual(len(motion.PUBLIC_TOOLS), 14)

    def test_capability_ids(self):
        motion = load_motion()
        for tool, cap in {
            "cyberppt_apply_animation": "CAP-AN-001",
            "cyberppt_validate_effect": "CAP-AN-001",
            "cyberppt_auto_animate": "CAP-AN-002",
            "cyberppt_create_motion_path": "CAP-AN-003",
            "cyberppt_apply_transition": "CAP-AN-004",
            "cyberppt_apply_morph_transition": "CAP-AN-005",
            "cyberppt_create_manim_animation": "CAP-AN-006",
            "cyberppt_embed_animation": "CAP-AN-007",
            "cyberppt_convert_pptx_to_video": "CAP-VD-001",
            "cyberppt_generate_video": "CAP-VD-002",
            "cyberppt_generate_narration": "CAP-VD-003",
            "cyberppt_sync_narration": "CAP-VD-004",
            "cyberppt_embed_subtitle": "CAP-VD-005",
            "cyberppt_run_presentation_agent": "CAP-VD-006",
        }.items():
            self.assertEqual(motion.TOOLS[tool]["capability"], cap)

    def test_effect_catalog_shape(self):
        motion = load_motion()
        cat = motion.EFFECT_CATALOG
        self.assertEqual(cat["entrance"], 53)
        self.assertEqual(cat["emphasis"], 33)
        self.assertEqual(cat["motion_paths"], 64)
        self.assertEqual(cat["exit"], 53)
        self.assertEqual(cat["total"], 203)

    def test_every_tool_valid_report_shape(self):
        motion = load_motion()
        for tool in motion.IMPL:
            result = call_tool(motion, tool, {})
            self.assertIn("passed", result)


class TestAnimation(unittest.TestCase):
    def test_apply_animation_catalog(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_apply_animation", {})
        self.assertTrue(result["passed"])
        self.assertEqual(result["capability"], "CAP-AN-001")

    def test_validate_effect_valid(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_validate_effect", {
            "effect_id": "entrance.fade",
            "xml_template": "<p:cTn>...</p:cTn>",
        })
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["ooxml_compliant"])

    def test_validate_effect_alias(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_validate_effect", {
            "effect_id": "fade_in",
            "xml_template": "<p:cTn/>",
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["resolved"], "entrance.fade")

    def test_validate_effect_unknown_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_validate_effect", {
            "effect_id": "entrance.neon",
            "xml_template": "<p:cTn/>",
        })
        self.assertFalse(result["passed"])

    def test_validate_effect_missing_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_validate_effect", {})
        self.assertFalse(result["passed"])

    def test_auto_animate(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_auto_animate", {
            "mode": "mixed",
            "elements": ["title-1", "body-1"],
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["mode"], "mixed")

    def test_auto_animate_bad_mode_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_auto_animate", {
            "mode": "chaos",
            "elements": ["x"],
        })
        self.assertFalse(result["passed"])

    def test_auto_animate_no_elements_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_auto_animate", {"mode": "auto"})
        self.assertFalse(result["passed"])

    def test_motion_path_freeform_samples(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_create_motion_path", {
            "kind": "freeform",
            "points": list(range(20)),
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["sample_points"], 20)
        self.assertGreaterEqual(result["detail"]["sample_points"], result["detail"]["trace_gate_min"])

    def test_motion_path_line_default(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_create_motion_path", {"kind": "line"})
        self.assertTrue(result["passed"])

    def test_motion_path_missing_kind_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_create_motion_path", {})
        self.assertFalse(result["passed"])

    def test_transition_valid(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_apply_transition", {
            "transition": "morph",
            "duration_ms": 600,
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["transition"], "morph")

    def test_transition_invalid_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_apply_transition", {"transition": "tornado"})
        self.assertFalse(result["passed"])

    def test_transition_zero_duration_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_apply_transition", {"transition": "fade", "duration_ms": 0})
        self.assertFalse(result["passed"])

    def test_morph(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_apply_morph_transition", {
            "source_element": "s1",
            "target_element": "s2",
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["kind"], "morph")

    def test_morph_missing_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_apply_morph_transition", {"source_element": "s1"})
        self.assertFalse(result["passed"])

    def test_manim(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_create_manim_animation", {"formula": "e^ix + 1 = 0"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["engine"], "manim")

    def test_manim_missing_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_create_manim_animation", {})
        self.assertFalse(result["passed"])

    def test_embed_animation(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_embed_animation", {})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["native_ooxml"])
        self.assertTrue(result["detail"]["editable"])


class TestVideoNarration(unittest.TestCase):
    def test_pptx_to_video(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_convert_pptx_to_video", {
            "pptx_path": "/tmp/cyberppt_geom_test.pptx",
            "output": "/tmp/v_test1.mp4", "fps": 2,
        })
        if result["passed"]:
            self.assertTrue(Path("/tmp/v_test1.mp4").is_file())
        else:
            self.assertIn(result["detail"].get("needs_engine", False),
                          (True,), "无 LibreOffice/ffmpeg 时应报 needs_engine")
            self.assertTrue(result["detail"].get("install"))

    def test_pptx_to_video_no_path_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_convert_pptx_to_video", {})
        self.assertFalse(result["passed"])

    def test_generate_video(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_video", {
            "script": "market overview", "output": "/tmp/v_g1.mp4",
        })
        if result["passed"]:
            self.assertTrue(Path("/tmp/v_g1.mp4").is_file())
        else:
            self.assertIn(result["detail"].get("needs_engine", False), (True,))

    def test_generate_video_missing_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_video", {})
        self.assertFalse(result["passed"])

    def test_narration_generate(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_narration", {
            "backend": "minimax",
            "transcript": "第三季度营收增长 20%",
            "output": "/tmp/narr_m.mp3",
        })
        # minimize 是云 TTS; 无 TTS_API_KEY 时诚实报 needs_cloud_tts
        self.assertFalse(result["passed"])
        self.assertTrue(result["detail"].get("needs_cloud_tts"))

    def test_narration_generate_edge_tts_free(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_narration", {
            "backend": "edge-tts",
            "transcript": "hello world",
            "output": "/tmp/narr_e.mp3",
        })
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["timestamp_type"], "SRT")
        self.assertTrue(Path(result["detail"]["output"]).is_file())

    def test_narration_generate_missing_output_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_narration", {
            "backend": "edge-tts", "transcript": "x",
        })
        self.assertFalse(result["passed"])
        self.assertTrue(result["detail"].get("needs_output"))

    def test_narration_bad_backend_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_narration", {
            "backend": "siri",
            "transcript": "x",
        })
        self.assertFalse(result["passed"])

    def test_narration_missing_transcript_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_generate_narration", {"backend": "edge-tts", "output": "/tmp/n.mp3"})
        self.assertFalse(result["passed"])

    def test_sync_narration(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_sync_narration", {
            "sync_mode": "subtitle_merge",
            "audio": "/tmp/narr_e.mp3",
            "output": "/tmp/sync_e.srt",
        })
        self.assertTrue(result["passed"])
        self.assertTrue(Path("/tmp/sync_e.srt").is_file())

    def test_sync_missing_audio_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_sync_narration", {"sync_mode": "animation_timing"})
        self.assertFalse(result["passed"])
        self.assertTrue(result["detail"].get("needs_audio"))

    def test_sync_bad_mode_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_sync_narration", {"sync_mode": "magic"})
        self.assertFalse(result["passed"])

    def test_embed_subtitle(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_embed_subtitle", {
            "subtitle": "/tmp/test.srt", "video": "/tmp/input_video.mp4", "output": "/tmp/out_sub2.mp4",
        })
        self.assertTrue(result["passed"])
        self.assertIn("burned-in", result["detail"]["embedded_as"])
        self.assertTrue(Path("/tmp/out_sub2.mp4").is_file())

    def test_embed_subtitle_missing_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_embed_subtitle", {})
        self.assertFalse(result["passed"])

    def test_presentation_agent(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_run_presentation_agent", {"mode": "coach", "topic": "年终总结开场"})
        if result["passed"]:
            self.assertTrue(result["detail"].get("output"))
        else:
            self.assertTrue(result["detail"].get("needs_agent"))

    def test_presentation_agent_missing_topic_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_run_presentation_agent", {"mode": "coach"})
        self.assertFalse(result["passed"])

    def test_presentation_agent_bad_mode_fails(self):
        motion = load_motion()
        result = call_tool(motion, "cyberppt_run_presentation_agent", {"mode": "teleport"})
        self.assertFalse(result["passed"])


class TestServeSmoke(unittest.TestCase):
    def test_list_tools_output(self):
        motion = load_motion()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(motion.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 14)


class TestSkillMcpConsistency(unittest.TestCase):
    def test_validate_effect_cli_contract(self):
        inproc = call_tool(load_motion(), "cyberppt_validate_effect", {
            "effect_id": "entrance.fade", "xml_template": "<p:cTn/>",
        })
        subproc = call_cli("cyberppt_validate_effect", {
            "effect_id": "entrance.fade", "xml_template": "<p:cTn/>",
        })
        self.assertEqual(inproc["passed"], subproc["passed"])

    def test_narration_cli_contract(self):
        inproc = call_tool(load_motion(), "cyberppt_generate_narration", {
            "backend": "minimax", "transcript": "t",
        })
        subproc = call_cli("cyberppt_generate_narration", {
            "backend": "minimax", "transcript": "t",
        })
        self.assertEqual(inproc["passed"], subproc["passed"])


class TestRealEngine(unittest.TestCase):
    """真实引擎接入验证: OOXML 产物必须可独立解析 + manim 存在时需真实产出。"""

    def test_transition_ooxml_is_valid_xml(self):
        motion = load_motion()
        for t in ("fade", "morph", "shred", "dissolve"):
            r = call_tool(motion, "cyberppt_apply_transition", {"transition": t, "duration_ms": 700})
            self.assertTrue(r["passed"], r)
            import xml.etree.ElementTree as ET
            ET.fromstring(r["detail"]["ooxml"])

    def test_animation_ooxml_is_valid_xml(self):
        motion = load_motion()
        r = call_tool(motion, "cyberppt_apply_animation", {"effect_id": "entrance.fade", "duration_ms": 500})
        self.assertTrue(r["passed"], r)
        import xml.etree.ElementTree as ET
        ET.fromstring(r["detail"]["ooxml"])

    def test_motion_path_ooxml_present_for_pairs(self):
        motion = load_motion()
        r = call_tool(motion, "cyberppt_create_motion_path", {
            "kind": "freeform",
            "points": [[0, 0], [10, 5], [20, 0]],
        })
        self.assertTrue(r["passed"], r)
        self.assertIn("ooxml", r["detail"])
        self.assertIn("<a:custGeom>", r["detail"]["ooxml"])


if __name__ == "__main__":
    unittest.main()