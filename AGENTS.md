# PROJECT KNOWLEDGE BASE

**Generated:** 2026-08-17
**Commit:** a5fd7b9
**Branch:** main

## OVERVIEW
Python stdlib-only MCP tooling layer for the CyberPPT PPT ecosystem. 12 MCP servers, 150 tools, 575 unittests. No third-party deps at module top-level; Pillow/numpy are optional and subprocess-isolated. Two-layer architecture: CyberPPT (Codex Skill, `SKILL.md` specs) calls into ppt-studio (deterministic Python backend).

## STRUCTURE
```
ppt-studio/                     # PROJECT — not a skill. No SKILL.md here.
├── pyproject.toml              # setuptools build; console script ppt-studio → cli.py:main
├── README.md                   # Authoritative doc: architecture, constraints, runbook
├── ppt_studio/                 # Thin package: __init__ (version) + cli.py (health-check CLI)
├── scripts/                    # THE core — flat, stdlib-only modules. See scripts/AGENTS.md
│   ├── mcp_*.py                # 11 MCP servers (one per domain)
│   ├── engine_host.py          # Engine detection/load/run infra
│   ├── svg_*.py                # SVG→DrawingML compiler chain
│   ├── validate_pptx.py        # Base validator (116 strict QA codes)
│   ├── render_geometry_gate.py # CAP-QG-017 soffice→PNG pixel assertions
│   ├── image_decompose.py      # CAP-CG-012 image→editable PPTX (deterministic)
│   ├── extract_capability_status.py  # GENERATOR of docs/实现状态矩阵.md
│   ├── build_*.py              # Spec/signature/lock generators
│   └── test_*.py               # Co-located unittests (importlib-loaded)
├── skills/                     # 18 domains × 134 SKILL.md specs. See skills/AGENTS.md
├── docs/                       # 配置需求.md + auto-generated 实现状态矩阵.md + spec JSONs
├── assets/                     # icons/ and palette-samples/
├── agents/                     # Reserved (empty)
└── references/                 # Reserved (empty)
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Add a new MCP tool | `scripts/mcp_<domain>.py` → `TOOLS` dict + `_tool_*` function | Then `python scripts/extract_capability_status.py` to update matrix |
| Add a new skill spec | `skills/<domain>/<skill>/SKILL.md` | Follow 8-section template; register CAP code |
| Add a new external engine | `scripts/engine_host.py` → `ENGINE_SPECS` + `docs/配置需求.md` env var | Runtime detection via `shutil.which`/`import` |
| Fix a quality gate | `scripts/mcp_quality_gate.py` + `scripts/validate_pptx.py` | Read-only python-pptx validator; never generate |
| Fix SVG→PPTX rendering | `scripts/svg_pptx_editable.py` + `scripts/svg_drawingml_bridge.py` | All path commands (M/L/H/V/C/S/Q/T/A/Z) |
| Check test coverage | `python -m unittest discover -s scripts -p "test_*.py" -v` | 489 tests, all green |
| Health-check all servers | `ppt-studio` or `ppt-studio --json` | CLi entry point; exits 0 if all 11 load |
| Regenerate status matrix | `python scripts/extract_capability_status.py` | Writes `docs/实现状态矩阵.md` — never hand-edit |
| Understand a capability | `skills/<domain>/<skill>/SKILL.md` → `## 执行` section | Links to the `mcp_*.py` tool + CLI args |
| Find the exact bug location | Test file → `IMPL[tool](args)` → MCP server `_tool_*` function | In-process test path; subprocess CLI path in `call_cli` |

## CODE MAP
| Symbol | Type | Location | Role |
|--------|------|----------|------|
| `TOOLS` | dict | `scripts/mcp_*.py` (11 files) | Tool registry: `{name: {"fn": ..., "cap": "CAP-XXX-NNN", ...}}` |
| `ENGINE_SPECS` | dict | `scripts/engine_host.py` | Single source of truth for external engine detection |
| `SERVERS` | list | `ppt_studio/cli.py` | 11 MCP server module names for health-check |
| `main()` | function | `ppt_studio/cli.py` | `ppt-studio` console entry point |
| `health()` | function | `ppt_studio/cli.py` | importlib-loads all 11 servers, reports tool counts |
| `CONSTRAINTS` | dict | `scripts/mcp_orchestrate.py` | 6 anti-pattern rules (python-pptx, batch, blueprint-as-bg, icon-lib-mix, imagegen-evidence, fabricate-data) |
| `validate_pptx()` | function | `scripts/validate_pptx.py` | Base validator; 116 strict QA codes; MANIFEST_PYTHON_PPTX_FORBIDDEN enforcement |
| `_tool_*` | function | `scripts/mcp_*.py` | Per-tool implementation; dispatched via `TOOLS[tool]["fn"]` |

## CONVENTIONS
- **Import loading**: `scripts/` is a flat, non-installable module dir. MCP servers import sibling modules via plain `import` (works when `scripts/` is on `sys.path`); tests import via `importlib.util` (portable). The CLI mirrors this with a `sys.path` context manager.
- **MCP server contract**: every server has `list-tools` / `serve` / `call --tool <name> --args '<json>'` subcommands. `if __name__ == "__main__": raise SystemExit(main())`.
- **Dual-form contract**: every MCP tool's JSON output must be bit-identical to the equivalent Skill CLI. Tests verify both in-process (`IMPL[tool](args)`) and subprocess (`call_cli`).
- **Test naming**: `scripts/test_<module>.py` co-located with source. Run via `python -m unittest discover -s scripts -p "test_*.py" -v`.
- **Capability codes**: `CAP-XX-NNN` format (QG=quality gate, CG=generation, CT=content, TM=template, IF=interface, OR=orchestration, IG=infographic, SC=science, IL=illustration, PS=poster, DG=diagram, MM=mindmap, AN=animation, VD=video, MP=map, IC=icon, TB=table).
- **Stdlib-only**: `from __future__ import annotations` + PEP 585 built-ins (`list[str]`). Keyword-only args via `*, `. Module-level constants in UPPER_SNAKE.
- **Docstrings**: Chinese. Module docstrings describe architecture invariants.
- **Data sync**: `extract_capability_status.py` → `docs/实现状态矩阵.md` is the pipeline. Numbers in README are derived from here. Never hand-edit the matrix.

## ANTI-PATTERNS (THIS PROJECT)
1. **python-pptx generation**: forbidden. python-pptx is read/validate ONLY. Stage-3 PPTX output goes through `cyberppt-gen.mjs` (PptxGenJS). Enforced by `MANIFEST_PYTHON_PPTX_FORBIDDEN`.
2. **Batch one-shot generation**: forbidden. Every page must go through per-page approval. Enforced by `MANIFEST_BATCH_FINAL_DELIVERY_FORBIDDEN`.
3. **Blueprint-as-background**: forbidden. Blueprint is reference-only.
4. **Mixing icon libraries**: one deck → one icon set.
5. **ImageGen as evidence**: text/numbers from image generation never count as factual evidence. Only source materials.
6. **Fabricating data**: forbidden. Market size, growth rates, rankings, survey results must trace to source.
7. **Third-party deps at module top-level**: the stdlib-only hard line. Pillow/numpy only in local function scopes.
8. **Faking engine success**: tools that can't run locally MUST return `passed=false` + `needs_*`. Never fake success.
9. **Hand-editing the status matrix**: `docs/实现状态矩阵.md` is auto-generated. Re-run `extract_capability_status.py`.

## UNIQUE STYLES
- `noqa` comments reference ruff/flake8 codes (e.g. `# noqa: ANN201`, `# noqa: BLE001`) but no linter is configured. These are inherited convention markers.
- Skill specs are all Chinese markdown following an 8-section template (`## 定位`, `## 输入`, `## 执行`, `## 输出`, `## 门控规则`, `## 复用的基础脚本`, `## 双形态`).
- "Real engine" principle: every 134 tools produces real output. Unavailable engines → `needs_*` + install hint, never fake.
- In-memory PPTX fixtures: tests build `.pptx` via `zipfile.ZipFile` + raw OOXML XML strings. No external `.pptx` fixture files.
- Dual-form gate: `SKILL.md` spec + `mcp_*.py` tool → same JSON. `## 双形态` section in every SKILL.md maps the two.

## COMMANDS
```bash
# Install (core — zero deps)
pip install -e .

# Install with optional image/render capability
pip install -e ".[full]"

# Health check (all 11 servers)
ppt-studio
ppt-studio --json

# MCP server (per domain)
python scripts/mcp_quality_gate.py serve
python scripts/mcp_<domain>.py list-tools
python scripts/mcp_<domain>.py call --tool <name> --args '<json>'

# Render geometry gate (needs soffice + Pillow)
python scripts/render_geometry_gate.py spec.json --pptx deck.pptx --strict

# Image → editable PPTX (needs Pillow + tesseract)
python scripts/image_decompose.py in.png --out ir.json --spec spec.json

# Tests
python -m unittest discover -s scripts -p "test_*.py" -v  # full suite (489 tests)
python scripts/test_<name>.py                              # single file

# Regenerate docs
python scripts/extract_capability_status.py                # updates 实现状态矩阵.md

# Build specs
python scripts/build_ja_solar_spec.py [out.json]
python scripts/build_dense_spec.py [out.json]
```

## NOTES
- `scripts/` is NOT installed as an importable package. It's distributed as package-data. The `ppt-studio` CLI temporarily adds it to `sys.path` for health-check only.
- Cross-interpreter deps: Pillow/numpy run via `subprocess` with `IMAGE_DECOMPOSE_PYTHON` / `GATE_RENDER_PYTHON` env vars.
- Generated artifacts (`*.pptx`, `*.png`, `*.svg`, `*.pdf`) are gitignored. Reproduce via the scripts.
- No CI exists. To add one: Python 3.10+, `pip install -e ".[full]"`, `ppt-studio` + `python -m unittest discover`.
- `agents/` and `references/` are empty placeholders (`.gitkeep`).
- README numbers (134 tools, 489 tests, 0 STUB) are verified by `extract_capability_status.py`. Any drift → re-run the script.