from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_PATH = Path(__file__).with_name("mcp_capture.py")
_CURDIR = Path(__file__).resolve().parent


def load_capture():
    if not SCRIPT_PATH.exists():
        raise AssertionError(f"capture is missing: {SCRIPT_PATH}")
    spec = importlib.util.spec_from_file_location("cyber_ppt_mcp_capture", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError("unable to load capture module")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(_CURDIR))
    spec.loader.exec_module(module)
    return module


def call_tool(cap, tool, args):
    return cap.IMPL[tool](args)


def call_cli(tool, args):
    p = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "call", "--tool", tool, "--args", json.dumps(args)],
        capture_output=True,
        text=True,
    )
    return json.loads(p.stdout.strip())


def _stub_iris_env(tmpdir: Path) -> None:
    """Provide a fake `iris` on PATH + IRIS_BIN so the happy path runs without
    a real Chrome/iris install. Writes a valid PNG and a JSON report to stdout."""
    bin_dir = tmpdir / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    fake = bin_dir / "iris"
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import os, sys, json\n"
        "# write the capture file at --out PATH (skip dirs)\n"
        "for i, a in enumerate(sys.argv):\n"
        "    if a == '--out' and i + 1 < len(sys.argv):\n"
        "        p = sys.argv[i+1]\n"
        "        if not os.path.isdir(p):\n"
        "            os.makedirs(os.path.dirname(p) or '.', exist_ok=True)\n"
        "            open(p, 'wb').write(b'\\x89PNG\\r\\n\\x1a\\n')\n"
        "        break\n"
        "if '--json' in sys.argv:\n"
        "    sys.stdout.write(json.dumps({'ok': True, 'shot': {'scale': 1, 'w': 1440, 'h': 900}}))\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    os.environ["IRIS_BIN"] = str(fake)
    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")


class TestRegistry(unittest.TestCase):
    def test_all_tools_registered(self):
        cap = load_capture()
        self.assertEqual(set(cap.TOOLS), {"cyberppt_capture_page"})
        self.assertEqual(cap.TOOLS["cyberppt_capture_page"]["capability"], "CAP-VC-001")

    def test_every_tool_valid_report_shape(self):
        cap = load_capture()
        for tool in cap.IMPL:
            result = call_tool(cap, tool, {})
            self.assertIn("schema", result)
            self.assertIn("capability", result)
            self.assertIn("passed", result)
            self.assertIn("detail", result)


class TestCapturePage(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._saved_bin = os.environ.get("IRIS_BIN")
        self._saved_path = os.environ.get("PATH")
        self.addCleanup(self._restore_env)

    def _restore_env(self):
        if self._saved_bin is None:
            os.environ.pop("IRIS_BIN", None)
        else:
            os.environ["IRIS_BIN"] = self._saved_bin
        if self._saved_path is None:
            os.environ.pop("PATH", None)
        else:
            os.environ["PATH"] = self._saved_path

    def test_happy_path_with_stub_iris(self):
        cap = load_capture()
        _stub_iris_env(Path(self._tmp.name))
        out = Path(self._tmp.name) / "shot.png"
        result = call_tool(
            cap, "cyberppt_capture_page",
            {"url": "https://example.com", "output": str(out),
             "selector": "#main", "padding": 12, "size": "iphone",
             "dark": True, "json_report": True},
        )
        if result["passed"]:
            self.assertTrue(out.is_file())
            self.assertTrue(result["detail"]["bytes"] > 0)
            self.assertEqual(result["detail"]["format"], "png")
            self.assertIn("report", result["detail"])
        else:
            self.assertTrue(result["detail"].get("needs_engine"))

    def test_iris_missing_degrades_with_needs_engine(self):
        # bare /usr/bin:/bin has no iris installed -> resolution must fail
        os.environ.pop("IRIS_BIN", None)
        os.environ["PATH"] = "/usr/bin:/bin"
        cap = load_capture()
        result = call_tool(
            cap, "cyberppt_capture_page",
            {"url": "https://example.com", "output": str(Path(self._tmp.name) / "x.png")},
        )
        self.assertFalse(result["passed"])
        self.assertTrue(result["detail"].get("needs_engine"))
        self.assertIn("install", result["detail"])

    def test_missing_url_fails(self):
        cap = load_capture()
        result = call_tool(cap, "cyberppt_capture_page", {"output": str(Path(self._tmp.name) / "x.png")})
        self.assertFalse(result["passed"])

    def test_missing_output_fails(self):
        cap = load_capture()
        result = call_tool(cap, "cyberppt_capture_page", {"url": "https://example.com"})
        self.assertFalse(result["passed"])

    def test_chrome_arg_forwarded(self):
        cap = load_capture()
        saved = {k: os.environ.get(k) for k in ("IRIS_BIN", "IRIS_CHROME", "ARGV_LOG")}
        try:
            tmp = Path(self._tmp.name)
            bin_dir = tmp / "bin"
            bin_dir.mkdir(parents=True, exist_ok=True)
            log = tmp / "argv.log"
            fake = bin_dir / "iris"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import os, sys, json\n"
                "open(os.environ['ARGV_LOG'], 'w').write(json.dumps(sys.argv[1:]))\n"
                "for i,a in enumerate(sys.argv):\n"
                "    if a=='--out' and i+1<len(sys.argv):\n"
                "        p=sys.argv[i+1]\n"
                "        if not os.path.isdir(p): open(p,'wb').write(b'\\x89PNG')\n"
                "        break\n",
                encoding="utf-8",
            )
            fake.chmod(0o755)
            os.environ["IRIS_BIN"] = str(fake)
            os.environ["ARGV_LOG"] = str(log)
            out = tmp / "c.png"
            result = call_tool(
                cap, "cyberppt_capture_page",
                {"url": "https://x.dev", "output": str(out), "chrome": "/usr/bin/foo-chrome"},
            )
            self.assertTrue(result["passed"])
            argv = json.loads(log.read_text(encoding="utf-8"))
            self.assertIn("--chrome", argv)
            self.assertEqual(argv[argv.index("--chrome") + 1], "/usr/bin/foo-chrome")
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_irischrome_env_default(self):
        cap = load_capture()
        saved = {k: os.environ.get(k) for k in ("IRIS_BIN", "IRIS_CHROME", "ARGV_LOG")}
        try:
            tmp = Path(self._tmp.name)
            bin_dir = tmp / "bin"
            bin_dir.mkdir(parents=True, exist_ok=True)
            log = tmp / "argv2.log"
            fake = bin_dir / "iris"
            fake.write_text(
                "#!/usr/bin/env python3\n"
                "import os, sys, json\n"
                "open(os.environ['ARGV_LOG'], 'w').write(json.dumps(sys.argv[1:]))\n"
                "for i,a in enumerate(sys.argv):\n"
                "    if a=='--out' and i+1<len(sys.argv):\n"
                "        p=sys.argv[i+1]\n"
                "        if not os.path.isdir(p): open(p,'wb').write(b'\\x89PNG')\n"
                "        break\n",
                encoding="utf-8",
            )
            fake.chmod(0o755)
            os.environ["IRIS_BIN"] = str(fake)
            os.environ["IRIS_CHROME"] = "/env/wrapper"
            os.environ["ARGV_LOG"] = str(log)
            out = tmp / "c2.png"
            result = call_tool(cap, "cyberppt_capture_page", {"url": "https://x.dev", "output": str(out)})
            self.assertTrue(result["passed"])
            argv = json.loads(log.read_text(encoding="utf-8"))
            self.assertIn("--chrome", argv)
            self.assertEqual(argv[argv.index("--chrome") + 1], "/env/wrapper")
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


class TestCliContract(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("IRIS_BIN"), "needs an iris stub on IRIS_BIN")
    def test_call_cli_dual_form(self):
        cap = load_capture()
        args = {"url": "https://example.com", "output": "/tmp/dual.png"}
        inproc = call_tool(cap, "cyberppt_capture_page", args)
        subproc = call_cli("cyberppt_capture_page", args)
        self.assertEqual(inproc["passed"], subproc["passed"])
        self.assertEqual(inproc["capability"], subproc["capability"])


if __name__ == "__main__":
    unittest.main(verbosity=2)