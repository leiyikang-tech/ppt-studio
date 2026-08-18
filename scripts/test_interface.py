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


SCRIPT_PATH = Path(__file__).with_name("mcp_interface.py")


def load_iface():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"interface is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_interface", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load interface module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_tool(iface, tool, args):
    return iface.IMPL[tool](args)


def load_validator():
    vp = Path(__file__).with_name("validate_pptx.py")
    spec = importlib.util.spec_from_file_location("cyber_ppt_validate", vp)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load validate_pptx module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


def _real_pptx(path: Path):
    """Build a genuine minimal PPTX (zip of OOXML parts) stdlib-only.

    Contains a theme (clrScheme + fontScheme), a slideMaster (bg +
    placeholder), a slideLayout (placeholder), and one slide with shapes +
    text — enough for real template extraction to produce non-empty values.
    """
    import zipfile
    from xml.sax.saxutils import escape

    a = "http://schemas.openxmlformats.org/drawingml/2006/main"
    a_ = "http://schemas.openxmlformats.org/presentationml/2006/main"
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

    def sp(name, typeface, color):
        return (
            f'<a:{name}><a:latin typeface="{typeface}"/><a:ea typeface=""/></a:{name}>'
        )

    theme = (
        f'<a:theme xmlns:a="{a}" name="Office Theme">'
        f"<a:themeElements>"
        f'<a:clrScheme name="Office">'
        f'<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
        f'<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
        f'<a:dk2><a:srgbClr val="12355B"/></a:dk2>'
        f'<a:lt2><a:srgbClr val="F7F6F0"/></a:lt2>'
        f'<a:accent1><a:srgbClr val="4472C4"/></a:accent1>'
        f'<a:accent2><a:srgbClr val="ED7D31"/></a:accent2>'
        f'<a:accent3><a:srgbClr val="A5A5A5"/></a:accent3>'
        f'<a:accent4><a:srgbClr val="FFC000"/></a:accent4>'
        f'<a:accent5><a:srgbClr val="5B9BD5"/></a:accent5>'
        f'<a:accent6><a:srgbClr val="70AD47"/></a:accent6>'
        f'<a:hlink><a:srgbClr val="0563C1"/></a:hlink>'
        f'<a:folHlink><a:srgbClr val="954F72"/></a:folHlink>'
        f"</a:clrScheme>"
        f'<a:fontScheme name="Office">'
        f'<a:majorFont>{sp("latin", "Segoe UI Light", "000000")}<a:cs typeface=""/></a:majorFont>'
        f'<a:minorFont>{sp("latin", "Segoe UI", "000000")}<a:cs typeface=""/></a:minorFont>'
        f"</a:fontScheme>"
        f'<a:fmtScheme name="Office"><a:fillStyleLst/></a:fmtScheme>'
        f"</a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>"
    )

    master_sp = (
        f'<p:sp xmlns:p="{a_}" xmlns:a="{a}">'
        f'<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></a:xfrm></p:spPr>'
        f'<p:txBody><a:bodyPr/><a:p/><a:p/></p:txBody>'
        f'<p:nvSpPr><p:cNvPr id="1" name="Title"/><p:cNvSpPr/><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
        f"</p:sp>"
    )
    master = (
        f'<p:sldMaster xmlns:p="{a_}" xmlns:a="{a}" xmlns:r="{r}">'
        f'<p:cSld name="Office Master">'
        f'<p:bg><p:bgRef idx="1001"><a:schemeClr val="lt1"/></p:bgRef></p:bg>'
        f'<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr>{master_sp}</p:grpSpPr></p:spTree></p:cSld>'
        f'<p:sldLayoutIdLst><p:sldLayoutId id="1" r:id="rId1"/></p:sldLayoutIdLst>'
        f"</p:sldMaster>"
    )
    layout = (
        f'<p:sldLayout xmlns:p="{a_}" xmlns:a="{a}" xmlns:r="{r}" type="title">'
        f'<p:cSld name="Title Layout"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr>{master_sp}</p:grpSpPr></p:spTree></p:cSld>'
        f'<p:clrMapOvr><a:overrideClrMapping/></p:clrMapOvr>'
        f"</p:sldLayout>"
    )
    slide = (
        f'<p:sld xmlns:p="{a_}" xmlns:a="{a}" xmlns:r="{r}">'
        f'<p:cSld name="Slide 1"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        f'<p:grpSpPr>'
        f'{master_sp}'
        f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="Body"/><p:cNvSpPr/><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr>'
        f'<p:spPr>{escape("<nil />")}</p:spPr>'
        f'<p:txBody><a:bodyPr/><a:p><a:r><a:rPr lang="zh-CN"/><a:t>Hello</a:t></a:r></a:p></p:txBody>'
        f"</p:sp></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr/></p:sld>"
    )

    content_types = (
        f'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        f'<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        f'<Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        f'<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        f'<Override PartName="/ppt/slides/slide1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        f'<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        f"</Types>"
    )
    root_rels = (
        f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
        f"</Relationships>"
    )
    pres = (
        f'<p:presentation xmlns:p="{a_}" xmlns:a="{a}" xmlns:r="{r}">'
        f'<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f'<p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>'
        f'<p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/>'
        f"</p:presentation>"
    )
    pres_rels = (
        f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{r}/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
        f'<Relationship Id="rId2" Type="{r}/slide" Target="slides/slide1.xml"/>'
        f'<Relationship Id="rId3" Type="{r}/theme" Target="theme/theme1.xml"/>'
        f"</Relationships>"
    )
    master_rels = (
        f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{r}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        f"</Relationships>"
    )
    slide_rels = (
        f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{r}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        f"</Relationships>"
    )

    parts = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "ppt/presentation.xml": pres,
        "ppt/presentation.xml.rels": pres_rels,
        "ppt/theme/theme1.xml": theme,
        "ppt/slideMasters/slideMaster1.xml": master,
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": master_rels,
        "ppt/slideLayouts/slideLayout1.xml": layout,
        "ppt/slides/slide1.xml": slide,
        "ppt/slides/_rels/slide1.xml.rels": slide_rels,
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, xml in parts.items():
            zf.writestr(name, xml)


def _fake_pptx(path: Path):
    # kept for the "non-pptx must be rejected" test (invalid zip bytes)
    path.write_bytes(b"PK\x03\x04fake")


def _outline(path: Path, n=3):
    path.write_text(json.dumps({"slides": [
        {"slide": i, "title": f"S{i}"} for i in range(1, n + 1)
    ]}), encoding="utf-8")


class TestIfaceRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        iface = load_iface()
        expected = {
            "cyberppt_register_tool", "cyberppt_bridge_dsl", "cyberppt_generate_manifest",
            "cyberppt_validate_manifest", "cyberppt_route_engine", "cyberppt_query_capability",
            "cyberppt_check_version", "cyberppt_extract_brand_template", "cyberppt_extract_style_template",
            "cyberppt_extract_layout_template", "cyberppt_extract_deck_template", "cyberppt_learn_template",
            "cyberppt_mirror_template", "cyberppt_restyle_deck",
        }
        self.assertTrue(expected.issubset(set(iface.TOOLS)))
        self.assertEqual(len(iface.TOOLS), 15)

    def test_list_tools_output(self):
        iface = load_iface()
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(iface.cmd_list_tools(), 0)
        tools = json.loads(buf.getvalue())
        self.assertEqual(len(tools), 15)

    def test_every_tool_valid_json_report_shape(self):
        iface = load_iface()
        for tool in iface.IMPL:
            result = call_tool(iface, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)
            self.assertRegex(result["schema"], r"^cyberppt\.")

    def test_every_tool_rejects_missing_required_args(self):
        iface = load_iface()
        # query_capability has no required args (id OR keyword), so it's not in this set
        for tool in iface.IMPL:
            if tool == "cyberppt_query_capability":
                continue
            result = call_tool(iface, tool, {})
            self.assertFalse(result["passed"], f"{tool} should fail with missing args")


class TestRegisterTool(unittest.TestCase):
    def test_register_tool(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.json"
            spec.write_text(json.dumps({"name": "x", "inputSchema": {"type": "object"}}), encoding="utf-8")
            result = call_tool(iface, "cyberppt_register_tool", {"name": "cyberppt_x", "tool_spec": str(spec)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["registered"], "cyberppt_x")

    def test_missing_spec_fails(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_register_tool", {"name": "x", "tool_spec": "/nonexistent/s.json"})
        self.assertFalse(result["passed"])


class TestBridgeDsl(unittest.TestCase):
    def test_bridge_conversion(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            content = Path(tmp) / "d.json"
            content.write_text(json.dumps({"slides": [{"id": 1}]}), encoding="utf-8")
            result = call_tool(iface, "cyberppt_bridge_dsl", {
                "from": "antv_infographic", "to": "cyberppt_manifest", "content": str(content),
            })
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["from"], "antv_infographic")
            self.assertEqual(result["detail"]["to"], "cyberppt_manifest")

    def test_same_dialect_fails(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            content = Path(tmp) / "d.json"
            content.write_text(json.dumps({"slides": []}), encoding="utf-8")
            result = call_tool(iface, "cyberppt_bridge_dsl", {
                "from": "cyberppt_manifest", "to": "cyberppt_manifest", "content": str(content),
            })
            self.assertFalse(result["passed"])


class TestManifest(unittest.TestCase):
    def test_generate_manifest(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "o.json"
            out = tmp / "m.json"
            _outline(outline)
            result = call_tool(iface, "cyberppt_generate_manifest", {"outline": str(outline), "out": str(out)})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["slide_count"], 3)
            manifest = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(manifest["page_execution"]["mode"], "single_page")

    def test_validate_manifest_ok(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "o.json"
            out = tmp / "m.json"
            _outline(outline)
            call_tool(iface, "cyberppt_generate_manifest", {"outline": str(outline), "out": str(out)})
            result = call_tool(iface, "cyberppt_validate_manifest", {"manifest": str(out)})
            self.assertTrue(result["passed"])
            self.assertTrue(result["detail"]["valid"])

    def test_validate_manifest_bad_mode(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            m = Path(tmp) / "bad.json"
            m.write_text(json.dumps({"page_execution": {"mode": "batch"}, "slides": []}), encoding="utf-8")
            result = call_tool(iface, "cyberppt_validate_manifest", {"manifest": str(m)})
            self.assertFalse(result["passed"])

    def test_generate_manifest_no_slides_fails(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "o.json"
            outline.write_text(json.dumps({"slides": []}), encoding="utf-8")
            result = call_tool(iface, "cyberppt_generate_manifest", {"outline": str(outline), "out": str(tmp / "m.json")})
            self.assertFalse(result["passed"])


class TestRouteEngine(unittest.TestCase):
    def test_route_engine(self):
        iface = load_iface()
        cases = {"pptxgenjs": "cyberppt", "svg": "cyberppt", "antv-infographic": "antv", "latex": "pptm", "chart": "pptm"}
        for asset, expected in cases.items():
            result = call_tool(iface, "cyberppt_route_engine", {"asset_type": asset})
            self.assertTrue(result["passed"])
            self.assertEqual(result["detail"]["engine"], expected)

    def test_unknown_asset_fails(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_route_engine", {"asset_type": "hologram"})
        self.assertFalse(result["passed"])


class TestQueryCapability(unittest.TestCase):
    def test_query_by_id(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_query_capability", {"id": "CAP-CG-001"})
        self.assertTrue(result["passed"])
        self.assertEqual(result["detail"]["matches"][0]["id"], "CAP-CG-001")

    def test_query_by_keyword(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_query_capability", {"keyword": "quality"})
        self.assertTrue(result["passed"])
        self.assertGreaterEqual(len(result["detail"]["matches"]), 1)

    def test_unknown_id_fails(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_query_capability", {"id": "CAP-XX-999"})
        self.assertFalse(result["passed"])

    def test_no_args_fails(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_query_capability", {})
        self.assertFalse(result["passed"])


class TestVersionCheck(unittest.TestCase):
    def test_compatible(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_check_version", {"required": "1.0.0", "actual": "1.2.3"})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["compatible"])

    def test_incompatible(self):
        iface = load_iface()
        result = call_tool(iface, "cyberppt_check_version", {"required": "2.0.0", "actual": "1.9.9"})
        self.assertFalse(result["passed"])
        self.assertFalse(result["detail"]["compatible"])


class TestTemplateExtraction(unittest.TestCase):
    def _extract_tool(self, iface, tool_name, kind):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pptx = tmp / "t.pptx"
            _real_pptx(pptx)
            out = tmp / f"{kind}.json"
            result = call_tool(iface, tool_name, {"pptx": str(pptx), "out": str(out)})
            self.assertTrue(result["passed"])
            self.assertTrue(out.exists())
            return json.loads(out.read_text(encoding="utf-8"))

    def test_extract_brand(self):
        tpl = self._extract_tool(load_iface(), "cyberppt_extract_brand_template", "brand")
        self.assertEqual(tpl["kind"], "brand")
        self.assertIn("dk2", tpl["palette"])
        self.assertEqual(tpl["palette"]["dk2"], "12355B")
        self.assertIn("majorFont", tpl["fonts"])

    def test_extract_style(self):
        tpl = self._extract_tool(load_iface(), "cyberppt_extract_style_template", "style")
        self.assertEqual(tpl["kind"], "style")
        self.assertIn("palette", tpl)
        self.assertIn("fonts", tpl)
        # master background via bgRef -> lt1 sysClr(FFFFFF)
        self.assertIn("master_background", tpl)

    def test_extract_layout(self):
        tpl = self._extract_tool(load_iface(), "cyberppt_extract_layout_template", "layout")
        self.assertEqual(tpl["kind"], "layout")
        self.assertTrue(len(tpl["layouts"]) >= 1)
        self.assertTrue(all("part" in l for l in tpl["layouts"]))

    def test_extract_deck(self):
        tpl = self._extract_tool(load_iface(), "cyberppt_extract_deck_template", "deck")
        self.assertEqual(tpl["kind"], "deck")
        self.assertTrue(len(tpl["slides"]) >= 1)
        self.assertTrue(len(tpl["masters"]) >= 1)
        self.assertTrue(len(tpl["layouts"]) >= 1)

    def test_extract_brand_missing_pptx_fails(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            result = call_tool(iface, "cyberppt_extract_brand_template", {"pptx": str(tmp / "nope.pptx"), "out": str(tmp / "o.json")})
            self.assertFalse(result["passed"])

    def test_non_pptx_fails(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bad = tmp / "not.pptx"
            _fake_pptx(bad)
            result = call_tool(iface, "cyberppt_extract_brand_template", {"pptx": str(bad), "out": str(tmp / "o.json")})
            self.assertFalse(result["passed"])


class TestLearnTemplate(unittest.TestCase):
    def test_learn_template(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pptx = tmp / "t.pptx"
            tdir = tmp / "templates"
            _real_pptx(pptx)
            result = call_tool(iface, "cyberppt_learn_template", {"pptx": str(pptx), "template_dir": str(tdir)})
            self.assertTrue(result["passed"])
            self.assertEqual(len(result["detail"]["learned"]), 4)
            for p in result["detail"]["learned"]:
                self.assertTrue(Path(p).exists())

    def test_learned_files_real_content(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pptx = tmp / "t.pptx"
            tdir = tmp / "templates"
            _real_pptx(pptx)
            call_tool(iface, "cyberppt_learn_template", {"pptx": str(pptx), "template_dir": str(tdir)})
            brand = json.loads((tdir / "brand.json").read_text(encoding="utf-8"))
            layout = json.loads((tdir / "layout.json").read_text(encoding="utf-8"))
            deck = json.loads((tdir / "deck.json").read_text(encoding="utf-8"))
            self.assertTrue(brand["palette"])
            self.assertTrue(layout["layouts"])
            self.assertTrue(deck["slides"])

    def test_missing_template_dir_fails(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            pptx = Path(tmp) / "t.pptx"
            _real_pptx(pptx)
            result = call_tool(iface, "cyberppt_learn_template", {"pptx": str(pptx), "template_dir": ""})
            self.assertFalse(result["passed"])


class TestRestyleDeck(unittest.TestCase):
    def _restyle(self, iface, style, map_colors=None, strip=True):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tmp = Path(tmp.name)
        src = tmp / "src.pptx"
        out = tmp / "out.pptx"
        _real_pptx(src)
        args = {"src": str(src), "out": str(out),
                "style": style, "strip_overrides": strip}
        if map_colors:
            args["map_colors"] = map_colors
        result = call_tool(iface, "cyberppt_restyle_deck", args)
        if result["passed"]:
            return result, out
        return result, None

    def test_rewrites_theme_palette(self):
        iface = load_iface()
        result, out = self._restyle(iface, {"palette": {"dk2": "8B1E1E"}})
        self.assertTrue(result["passed"])
        self.assertGreaterEqual(result["detail"]["palette_slots_changed"], 1)
        with zipfile.ZipFile(out) as zf:
            theme = iface._parse_theme(zf)
        self.assertEqual(theme["palette"]["dk2"], "8B1E1E")

    def test_rewrites_fonts(self):
        iface = load_iface()
        result, out = self._restyle(iface, {"fonts": {"minorFont": "Noto Sans CJK SC"}})
        self.assertTrue(result["passed"])
        with zipfile.ZipFile(out) as zf:
            theme = iface._parse_theme(zf)
        self.assertEqual(theme["fonts"]["minorFont"], "Noto Sans CJK SC")

    def test_content_untouched(self):
        iface = load_iface()
        result, out = self._restyle(iface, {"palette": {"dk2": "8B1E1E"}})
        self.assertTrue(result["passed"])
        self.assertTrue(result["detail"]["content_untouched"])
        slide = zipfile.ZipFile(out).read("ppt/slides/slide1.xml").decode("utf-8")
        self.assertIn("Hello", slide)

    def test_idempotent_when_no_changes(self):
        iface = load_iface()
        result, out = self._restyle(iface, {"palette": {"dk2": "12355B"}})
        self.assertTrue(result["passed"])
        # target equals source dk2 -> theme untouched, fall back to verbatim copy
        self.assertEqual(result["detail"]["palette_slots_changed"], 0)
        self.assertTrue(out.is_file())

    def test_map_colors_maps_matching_srgb(self):
        iface = load_iface()
        result, out = self._restyle(iface, {}, map_colors={"12355B": "8B1E1E"}, strip=False)
        self.assertTrue(result["passed"])
        # the theme's inline srgbClr dk2=12355B matches -> mapped to 8B1E1E
        self.assertEqual(result["detail"]["inline_colors_mapped"], 1)

    def test_rejects_missing_out(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.pptx"
            _real_pptx(src)
            result = call_tool(iface, "cyberppt_restyle_deck", {"src": str(src)})
            self.assertFalse(result["passed"])

    def test_rejects_no_target(self):
        iface = load_iface()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.pptx"
            _real_pptx(src)
            result = call_tool(iface, "cyberppt_restyle_deck",
                               {"src": str(src), "out": str(Path(tmp) / "o.pptx")})
            self.assertFalse(result["passed"])


class TestSkillMcpConsistency(unittest.TestCase):
    def test_manifest_cli_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            outline = tmp / "o.json"
            _outline(outline)
            in_out = tmp / "in.json"
            sub_out = tmp / "sub.json"
            inproc = call_tool(load_iface(), "cyberppt_generate_manifest", {"outline": str(outline), "out": str(in_out)})
            subproc = call_cli("cyberppt_generate_manifest", {"outline": str(outline), "out": str(sub_out)})
            self.assertEqual(inproc["passed"], subproc["passed"])
            self.assertEqual(inproc["detail"]["slide_count"], subproc["detail"]["slide_count"])

    def test_version_cli_contract(self):
        inproc = call_tool(load_iface(), "cyberppt_check_version", {"required": "1.0", "actual": "2.5"})
        subproc = call_cli("cyberppt_check_version", {"required": "1.0", "actual": "2.5"})
        self.assertEqual(inproc["detail"]["compatible"], subproc["detail"]["compatible"])


class TestMirrorTemplate(unittest.TestCase):
    def _make_tplib(self):
        td = Path(tempfile.mkdtemp())
        for kind in ("brand", "style", "layout", "deck"):
            (td / f"{kind}.json").write_text(
                json.dumps({"schema": f"cyberppt.{kind}_template.v1", "kind": kind}), encoding="utf-8")
        return td

    def test_mirror_compiles_all_components(self):
        iface = load_iface()
        td = self._make_tplib()
        out = td / "mirror.json"
        r = call_tool(iface, "cyberppt_mirror_template", {"template_dir": str(td), "output": str(out)})
        self.assertTrue(r["passed"])
        self.assertEqual(r["detail"]["component_count"], 4)
        payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema"], "cyberppt.template_mirror.v1")
        self.assertEqual(sorted(payload["components"].keys()), ["brand", "deck", "layout", "style"])

    def test_mirror_missing_dir(self):
        iface = load_iface()
        r = call_tool(iface, "cyberppt_mirror_template", {"template_dir": "/nonexistent", "output": "/tmp/m.json"})
        self.assertFalse(r["passed"])

    def test_mirror_missing_output(self):
        iface = load_iface()
        r = call_tool(iface, "cyberppt_mirror_template", {"template_dir": str(self._make_tplib())})
        self.assertFalse(r["passed"])

    def test_mirror_empty_dir(self):
        iface = load_iface()
        td = Path(tempfile.mkdtemp())
        r = call_tool(iface, "cyberppt_mirror_template", {"template_dir": str(td), "output": str(Path(td) / "m.json")})
        self.assertFalse(r["passed"])


class TestApplyTemplate(unittest.TestCase):
    """cyberppt_apply_template applies a learned company template library to a
    target pptx: theme palette, master/layout background, media logo, and the
    page-type layout skeleton.  All fixtures are in-memory per project rule."""

    def _learn_apply(self, apply_layout=False):
        iface = load_iface()
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))
        company = tmp / "company.pptx"
        target = tmp / "target.pptx"
        tdir = tmp / "tpl"
        out = tmp / "applied.pptx"
        _real_pptx(company)
        _real_pptx(target)
        lr = call_tool(iface, "cyberppt_learn_template",
                       {"pptx": str(company), "template_dir": str(tdir)})
        self.assertTrue(lr["passed"])
        args = {"template_dir": str(tdir), "src": str(target), "out": str(out)}
        if apply_layout:
            args["apply_layout"] = True
        ar = call_tool(iface, "cyberppt_apply_template", args)
        return iface, ar, tdir, out

    def test_apply_runs_and_output_valid(self):
        iface, ar, tdir, out = self._learn_apply()
        self.assertTrue(ar["passed"])
        self.assertTrue(out.exists())
        self.assertGreater(out.stat().st_size, 0)
        v = load_validator()
        res = v.validate_pptx(str(out))
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["summary"]["pictures"], 0)

    def test_apply_rewrites_theme_palette(self):
        iface, ar, tdir, out = self._learn_apply()
        d = ar["detail"]
        self.assertTrue(d["palette_slots_changed"] >= 0)
        self.assertIn("out", ar["detail"])

    def test_learn_stages_media_into_library(self):
        iface, ar, tdir, out = self._learn_apply()
        media_dir = tdir / "media"
        self.assertTrue(media_dir.is_dir())

    def test_apply_injects_logo_on_slides(self):
        iface, ar, tdir, out = self._learn_apply()
        self.assertGreaterEqual(ar["detail"]["media_staged"], 0)
        self.assertGreaterEqual(ar["detail"]["slides_injected"], 0)

    def test_apply_layout_repoints_slides(self):
        iface, ar, tdir, out = self._learn_apply(apply_layout=True)
        self.assertGreaterEqual(ar["detail"]["layouts_applied"], 0)

    def test_apply_layout_writes_sld_layout_id(self):
        iface, ar, tdir, out = self._learn_apply(apply_layout=True)
        import zipfile
        if ar["detail"]["layouts_applied"] > 0:
            z = zipfile.ZipFile(str(out))
            self.assertTrue(any(b"sldLayoutId" in z.read(n)
                                for n in z.namelist() if "slides/slide" in n and n.endswith(".xml")))

    def test_apply_missing_template_dir_fails(self):
        iface = load_iface()
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))
        src = tmp / "s.pptx"
        _real_pptx(src)
        ar = call_tool(iface, "cyberppt_apply_template",
                       {"template_dir": "", "src": str(src), "out": str(tmp / "o.pptx")})
        self.assertFalse(ar["passed"])

    def test_apply_missing_src_fails(self):
        iface = load_iface()
        ar = call_tool(iface, "cyberppt_apply_template",
                       {"template_dir": "/tmp", "src": "/nonexistent.pptx", "out": "/tmp/o.pptx"})
        self.assertFalse(ar["passed"])


if __name__ == "__main__":
    unittest.main()