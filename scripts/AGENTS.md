# AGENTS.md — scripts/

## OVERVIEW
The core codebase — 11 MCP servers, shared engine infra, SVG→DrawingML compiler, validators, and co-located tests. All stdlib-only at module top-level.

## STRUCTURE
```
scripts/
├── mcp_*.py                    # 11 MCP servers (one per domain: quality_gate, generation,
│                               #   content, interface, orchestrate, infovisual, media,
│                               #   diagram, motion, mapping, assets)
├── engine_host.py              # Shared engine infra: detect/require/run + embed_pic_ooxml
├── svg_pptx_editable.py        # SVG→PPTX editable path
├── svg_drawingml_bridge.py     # SVG→DrawingML compiler (M/L/H/V/C/S/Q/T/A/Z)
├── validate_pptx.py            # Base validator (116 strict QA codes)
├── render_geometry_gate.py     # CAP-QG-017 soffice→PNG pixel assertions
├── image_decompose.py          # CAP-CG-012 image→editable PPTX (deterministic)
├── extract_capability_status.py# GENERATOR of docs/实现状态矩阵.md
├── build_*.py                  # Spec/signature/lock generators
├── gate_package.py, measure_blueprint.py, select_icon.py
├── dense_infographic.py, pptx_media.py
└── test_*.py                   # Co-located unittests (importlib-loaded)
```

## WHERE TO LOOK
| Task | File |
|------|------|
| Add a tool | `mcp_<domain>.py` → `TOOLS` dict + `_tool_*` fn; rerun `extract_capability_status.py` |
| Add an engine | `engine_host.py` → `ENGINE_SPECS` |
| Fix validator | `validate_pptx.py` |
| Fix SVG→PPTX | `svg_pptx_editable.py` + `svg_drawingml_bridge.py` |
| Regenerate matrix | `extract_capability_status.py` (never hand-edit `docs/实现状态矩阵.md`) |
| Image→PPTX | `image_decompose.py` (needs Pillow + tesseract, subprocess-isolated) |
| Render geometry QA | `render_geometry_gate.py` (needs soffice + Pillow) |

## CORE PATTERNS
1. **MCP server contract**: `TOOLS` dict `{name: {fn, cap, ...}}` + `_tool_*` functions + `list-tools`/`serve`/`call --tool` subcommands. `if __name__ == "__main__": raise SystemExit(main())`.
2. **Test loading**: `importlib.util` dynamic load, NOT package imports (scripts/ is flat/uninstallable).
3. **Dual-form**: both `IMPL[tool](args)` (in-process) and `call_cli` (subprocess) tested — JSON must be bit-identical.
4. **In-memory PPTX fixtures**: build via `zipfile.ZipFile` + raw OOXML strings. No external `.pptx` fixture files.

## ANTI-PATTERNS
1. Never add third-party imports at module top-level (stdlib-only hard line).
2. Never use python-pptx for generation — read/validate only.
3. Never fake engine success — return `passed=false` + `needs_*` + install hint.

## NOTES
1. `scripts/` is flat — no subpackages, no `__init__.py`.
2. Sibling imports via plain `import` work when `scripts/` is on `sys.path`.
3. Cross-interpreter (Pillow/numpy) tools run via `subprocess` with `IMAGE_DECOMPOSE_PYTHON` / `GATE_RENDER_PYTHON` env vars.
4. Tests are co-located: `test_<module>.py` for each source module.