"""端到端集成测试：质量门控 → 编排决策 → 真实生成 → 门控包校验 → 专精域。

这条链路证明 ppt-studio 的"真实引擎"管线作为一个整体可运行，而非孤立技能串。
每个环节都用它与真实输出/真实校验脚本交互的姿势路由，而不是 mock 掉对端。
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def call(mod, tool: str, args: dict):
    return mod.IMPL[tool](args)


class TestEndToEnd(unittest.TestCase):

    def test_full_generation_chain(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            # --- 1. 编排：给定 request 选择技能/引擎 ---
            orch = load("mcp_orchestrate")
            sel = call(orch, "cyberppt_select_skill", {"requirement": "做一份带架构图的公司介绍 PPT"})
            self.assertTrue(sel["passed"], sel)

            # --- 2. 质量门控：先确认 validate 工具可用（空参数是失败的，但不是崩溃） ---
            gate = load("mcp_quality_gate")
            bad = call(gate, "cyberppt_validate_dual_gate", {})
            self.assertFalse(bad["passed"])
            self.assertIn("error", bad["detail"])

            # --- 3. 真实生成：outline → 可打开的 PPTX deck ---
            gen = load("mcp_generation")
            outline = td / "outline.json"
            deck = td / "deck.pptx"
            gates = td / "gates"
            outline.write_text(
                '{"slides":[{"slide":1,"title":"Demo","bullets":["真实生成","可打开","原生可编辑"]},'
                '{"slide":2,"title":"架构","bullets":["流程图","架构图"]}]}',
                encoding="utf-8",
            )
            res = call(
                gen,
                "cyberppt_generate_pptx",
                {"outline": str(outline), "out": str(deck), "mode": "generate", "gate_out_dir": str(gates)},
            )
            self.assertTrue(res["passed"], res)
            self.assertEqual(res["detail"]["slide_count"], 2)
            self.assertTrue(deck.exists())

            # --- 4. 产物必须是合法 PPTX（可独立 open，且是原生可编辑形状而非图片） ---
            try:
                from pptx import Presentation  # validation oracle only（非生成）
                pres = Presentation(str(deck))
                self.assertEqual(len(pres.slides), 2)
                self.assertGreaterEqual(len(pres.slides[0].shapes), 2)
            except ImportError:
                self.skipTest("python-pptx unavailable (validation oracle)")

            # --- 5. 高保真门控包已发射（content_lock + component_signature + manifest 内嵌 reconstruction plan） ---
            self.assertTrue(gates.exists())
            files = {p.name for p in gates.iterdir()}
            self.assertTrue(any("content_lock" in n for n in files), files)
            self.assertTrue(any("component_signature" in n for n in files), files)
            self.assertTrue("manifest.json" in files, files)

    def test_specialist_domain_and_gate_shared_engine(self):
        """专精域与质量门控复用 CyberPPT 底座的真实交互（图标检索→门控不崩溃）。"""
        with tempfile.TemporaryDirectory() as td:
            assets = load("mcp_assets")
            icon = call(assets, "cyberppt_search_icon", {"query": "chart", "library": "chunk-filled"})
            # 图标检索要么命中要么优雅失败——但不能崩溃出 traceback
            self.assertIn("passed", icon)
            gate = load("mcp_quality_gate")
            bad = call(gate, "cyberppt_validate_visual_qa", {})
            self.assertFalse(bad["passed"])

    def test_routing_decision_reaches_real_generation(self):
        """编排的路由 request 能落到真实生成，而非停留在路由元数据。"""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            orch = load("mcp_orchestrate")
            sel = call(orch, "cyberppt_select_engine", {"asset_type": "chart"})
            self.assertTrue(sel["passed"], sel)

            gen = load("mcp_generation")
            outline = td / "o.json"
            deck = td / "d.pptx"
            outline.write_text('{"slides":[{"slide":1,"title":"T","bullets":["b"]}]}', encoding="utf-8")
            res = call(gen, "cyberppt_route_request", {"request": "生成一套融资路演 PPT"})
            self.assertTrue(res["passed"], res)
            self.assertEqual(res["detail"]["route"], "generate")
            out = call(gen, "cyberppt_generate_pptx", {"outline": str(outline), "out": str(deck)})
            self.assertTrue(out["passed"], out)
            self.assertTrue(deck.exists())


if __name__ == "__main__":
    unittest.main()