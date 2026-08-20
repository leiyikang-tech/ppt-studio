from __future__ import annotations

import importlib.util
import json
import sys
from contextlib import contextmanager
from pathlib import Path

MY_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = MY_DIR / "scripts"

SERVERS = [
    "mcp_quality_gate",
    "mcp_generation",
    "mcp_content",
    "mcp_interface",
    "mcp_orchestrate",
    "mcp_infovisual",
    "mcp_media",
    "mcp_diagram",
    "mcp_motion",
    "mcp_mapping",
    "mcp_assets",
    "mcp_htmlppt",
    "mcp_designrule",
]


@contextmanager
def _on_path(path: Path):  # noqa: ANN201 - generator context manager
    prev = [p for p in sys.path if p]
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    try:
        yield
    finally:
        sys.path[:] = prev


def health() -> dict:
    out = {"project_root": str(MY_DIR), "scripts_dir": str(SCRIPTS), "servers": {}}
    for name in SERVERS:
        path = SCRIPTS / f"{name}.py"
        status = "ok"
        detail = None
        if not path.is_file():
            status, detail = "missing", str(path)
        else:
            # Servers import flat sibling modules (svg_pptx_editable, engine_host) via plain
            # `import`, which works only when scripts/ is on sys.path (as when run directly).
            # Mirror that at load time so the health check matches real invocation.
            with _on_path(SCRIPTS):
                try:
                    spec = importlib.util.spec_from_file_location(name, path)
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    detail = len(getattr(mod, "TOOLS", {}))
                except Exception as exc:  # noqa: BLE001 - report load failure, don't crash
                    status, detail = "error", f"{type(exc).__name__}: {exc}"
        out["servers"][name] = {"file": str(path), "status": status, "detail": detail}
    out["healthy"] = all(s["status"] == "ok" for s in out["servers"].values())
    return out


def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="ppt-studio", description="ppt-studio MCP tooling layer health-check")
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = ap.parse_args(argv)

    report = health()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"project root : {report['project_root']}")
        print(f"scripts dir  : {report['scripts_dir']}")
        for name, info in report["servers"].items():
            marker = "OK " if info["status"] == "ok" else "ERR"
            extra = f" ({info['detail']} tools)" if info["status"] == "ok" and isinstance(info["detail"], int) else ""
            tail = f" -> {info['detail']}" if info["status"] != "ok" else ""
            print(f"  [{marker}] {name}{extra}{tail}")
        print(f"overall      : {'healthy' if report['healthy'] else 'DEGRADED'}")
    return 0 if report["healthy"] else 1


if __name__ == "__main__":
    sys.exit(main())