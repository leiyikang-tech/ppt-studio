from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

SERVER_PATH = Path(__file__).with_name("mcp_designrule.py")


def load_server():
    spec = importlib.util.spec_from_file_location("design_rule_test_server", SERVER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_cli(tool, args):
    """Dual-form: invoke the exact CLI path the Skill spec maps to."""
    p = subprocess.run(
        [sys.executable, str(SERVER_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


def list_tools_cli():
    """Run `list-tools` via the CLI; returns the parsed tool-name list."""
    p = subprocess.run(
        [sys.executable, str(SERVER_PATH), "list-tools"],
        capture_output=True,
        text=True,
    )
    return [t["name"] for t in json.loads(p.stdout or "[]")]


CLEAN_SPEC = {
    "slides": [
        {
            "id": 1,
            "designrule": {
                "font": "Geist Mono",
                "font_size_px": [16, 48],
                "font_weight": "600",
                "spacing": {"gap": 24},
                "corner_radius_px": 8,
                "dark_background": "#181818",
                "single_sided_border": False,
                "background_gradient": False,
                "heading_overflow": False,
                "icon_set": "Phosphor",
            },
        }
    ]
}

BAD_SPEC = {
    "slides": [
        {
            "id": 1,
            "designrule": {
                "font": "Inter",
                "font_size_px": [17],
                "italic": True,
                "font_weight": "900",
                "spacing": {"gap": 27},
                "corner_radius_px": 9,
                "dark_background": "#222222",
                "single_sided_border": True,
                "background_gradient": True,
                "heading_overflow": True,
                "icon_set": "Material Icons",
            },
        }
    ]
}


class TestRegistry(unittest.TestCase):
    def test_five_capabilities_registered(self):
        mod = load_server()
        self.assertEqual(len(mod.TOOLS), 5)
        caps = {m["capability"] for m in mod.TOOLS.values()}
        self.assertEqual(caps, {"CAP-DR-001", "CAP-DR-002", "CAP-DR-003", "CAP-DR-004", "CAP-DR-005"})

    def test_list_tools_has_five(self):
        tools = list_tools_cli()
        self.assertEqual(len(tools), 5)
        expected = {
            "cyberppt_design_rule_pick_layout",
            "cyberppt_design_rule_check_visual",
            "cyberppt_design_rule_check_content",
            "cyberppt_design_rule_dump_rulebank",
            "cyberppt_design_rule_hero_text_gradient",
        }
        self.assertEqual(set(tools), expected)


class TestPickLayout(unittest.TestCase):
    def test_comparison_signals(self):
        res = call_cli("cyberppt_design_rule_pick_layout", {
            "intent": "comparison page for accounting software",
            "signals": ["vs", "alternative", "best for"],
            "traffic": "search",
        })
        self.assertTrue(res["passed"])
        self.assertEqual(res["detail"]["selected"], "comparison")
        self.assertIn("reason", res["detail"])

    def test_minimal_waitlist(self):
        res = call_cli("cyberppt_design_rule_pick_layout", {
            "intent": "collect emails for our waitlist",
            "traffic": "email",
        })
        self.assertEqual(res["detail"]["selected"], "minimal")

    def test_fallback_classic_on_no_signals(self):
        res = call_cli("cyberppt_design_rule_pick_layout", {"intent": "a new landing page"})
        self.assertEqual(res["detail"]["selected"], "classic")
        self.assertGreaterEqual(res["detail"]["intent_score"], 1)


class TestCheckVisual(unittest.TestCase):
    def _tmp(self, data):
        from tempfile import NamedTemporaryFile
        f = NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(data, f)
        f.close()
        self.addCleanup(Path(f.name).unlink, missing_ok=True)
        return f.name

    def test_clean_spec_passes(self):
        path = self._tmp(CLEAN_SPEC)
        res = call_cli("cyberppt_design_rule_check_visual", {"spec": path})
        self.assertTrue(res["passed"], res["detail"])
        self.assertEqual(res["detail"]["violation_count"], 0)

    def test_bad_spec_flags_violations(self):
        path = self._tmp(BAD_SPEC)
        res = call_cli("cyberppt_design_rule_check_visual", {"spec": path})
        self.assertFalse(res["passed"])
        codes = {v["code"] for v in res["detail"]["violations"]}
        self.assertIn("B1_FORBIDDEN_FONT", codes)
        self.assertIn("B1_ITALIC", codes)
        self.assertIn("B1_OFF_SCALE", codes)
        self.assertIn("B2_OFF_TOKEN", codes)
        self.assertIn("B3_RADIUS", codes)
        self.assertIn("B4_SINGLE_BORDER", codes)
        self.assertIn("B4_BG_GRADIENT", codes)
        self.assertIn("B4_DARK_BG", codes)
        self.assertIn("B6_FORBIDDEN_ICON", codes)

    def test_font_snap_helper(self):
        mod = load_server()
        self.assertEqual(mod._font_snap_issues(16.0), [])
        self.assertEqual(len(mod._font_snap_issues(17.0)), 1)


class TestCheckContent(unittest.TestCase):
    def test_organic_numbers_pass(self):
        res = call_cli("cyberppt_design_rule_check_content", {
            "copy": ["Organic data like 47.2% and $99.00 margin"],
        })
        self.assertTrue(res["passed"], res["detail"])

    def test_cliches_and_placeholders_flagged(self):
        res = call_cli("cyberppt_design_rule_check_content", {
            "copy": ["Elevate your seamless workflow into 100% efficiency!"],
        })
        self.assertFalse(res["passed"])
        codes = {v["code"] for v in res["detail"]["violations"]}
        self.assertIn("B8_CLICHE", codes)
        self.assertIn("B8_EXCLAMATION", codes)
        self.assertIn("B8_ROUND_NUMBER", codes)

    def test_placeholder_brand_detected(self):
        res = call_cli("cyberppt_design_rule_check_content", {
            "items": [{"text": "Learn more about Acme Corp", "cta": "Learn more", "id": "nav"}],
        })
        self.assertFalse(res["passed"])
        codes = {v["code"] for v in res["detail"]["violations"]}
        self.assertIn("A5_CTA", codes)
        self.assertIn("B8_PLACEHOLDER_BRAND", codes)


class TestDumpRulebank(unittest.TestCase):
    def test_rulebank_domains(self):
        res = call_cli("cyberppt_design_rule_dump_rulebank", {})
        self.assertTrue(res["passed"])
        bank = res["detail"]
        for key in ("typography", "spacing", "corner_radius_px", "dark_background_whitelist", "hero", "icons", "content"):
            self.assertIn(key, bank)
        self.assertIn("Geist", bank["typography"]["allowed_fonts"])
        self.assertIn("Inter", bank["typography"]["forbidden_fonts"])
        self.assertEqual(bank["hero"]["max_width_px"], 680)
        self.assertIn("181818", {c.lower() for c in bank["dark_background_whitelist"]})


class TestHeroTextGradient(unittest.TestCase):
    def _db(self):
        mod = load_server()
        if not mod._AURA_DB.is_file():
            self.skipTest("gradient DB not present")
        return mod

    def test_dark_returns_two_compliant_endpoints(self):
        mod = self._db()
        res = call_cli("cyberppt_design_rule_hero_text_gradient", {"gradient_id": "aurora-borealis", "background_mode": "dark"})
        self.assertTrue(res["passed"])
        det = res["detail"]
        self.assertEqual(len(det["endpoints"]), 2)
        self.assertTrue(det["compliant"])
        self.assertTrue(all(c.startswith("#") for c in det["endpoints"]))

    def test_light_keeps_readable_dark_endpoints(self):
        mod = self._db()
        res = call_cli("cyberppt_design_rule_hero_text_gradient", {"gradient_id": "ember-glow", "background_mode": "light"})
        self.assertTrue(res["passed"])
        ratios = res["detail"]["contrast_ratios"]
        self.assertTrue(all(r >= res["detail"]["min_contrast"] for r in ratios))

    def test_dark_gradient_falls_back_to_neutral(self):
        mod = self._db()
        res = call_cli("cyberppt_design_rule_hero_text_gradient", {"gradient_id": "midnight-sapphire", "background_mode": "dark"})
        self.assertTrue(res["passed"])
        self.assertIn("#e8e8e8", res["detail"]["endpoints"])

    def test_unknown_gradient_fails(self):
        mod = self._db()
        res = call_cli("cyberppt_design_rule_hero_text_gradient", {"gradient_id": "nope"})
        self.assertFalse(res["passed"])

    def test_bad_mode_fails(self):
        mod = self._db()
        res = call_cli("cyberppt_design_rule_hero_text_gradient", {"gradient_id": "ember-glow", "background_mode": "blue"})
        self.assertFalse(res["passed"])

    def test_relative_luminance_known(self):
        mod = self._db()
        white = mod._relative_luminance("#ffffff")
        black = mod._relative_luminance("#000000")
        self.assertGreater(white, black)
        self.assertAlmostEqual(mod._contrast_ratio("#ffffff", "#000000"), 21.0, places=1)

    def test_inproc_matches_cli(self):
        mod = self._db()
        res = call_cli("cyberppt_design_rule_hero_text_gradient", {"gradient_id": "arctic-frost", "background_mode": "dark"})
        inproc = mod.IMPL["cyberppt_design_rule_hero_text_gradient"]({"gradient_id": "arctic-frost", "background_mode": "dark"})
        self.assertEqual(res["detail"]["endpoints"], inproc["detail"]["endpoints"])


if __name__ == "__main__":
    unittest.main(verbosity=2)