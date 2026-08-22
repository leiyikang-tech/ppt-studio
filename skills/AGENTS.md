# SKILLS LAYER

## OVERVIEW
140 AI-agent-interpretable Skill specs across 19 domains. Each skill = one directory containing exactly one SKILL.md. No code — only declarative specifications that call into scripts/mcp_*.py tools.

## STRUCTURE
```
skills/                         # spec layer; no .py files
├── validate/        (15, CAP-QG) — quality gates and validation
├── generate/        (13, CAP-CG) — deck assembly and generation
├── diagram/         (15, CAP-DG) — diagram generation
├── infographic/     (10, CAP-IG) — infographic visual generation
├── content/          (9, CAP-CT) — content and copy
├── science/          (7, CAP-SC) — science visualization
├── interface/        (8, CAP-IF) — interface mocks
├── template/         (9, CAP-TM) — template handling incl. apply
├── mindmap/          (4, CAP-MM) — mindmap generation
├── animation/        (7, CAP-AN) — motion/animation
├── illustration/     (6, CAP-IL) — illustration / media
├── video/            (6, CAP-VD) — video
├── poster/           (6, CAP-PS) — poster / media
├── table/            (5, CAP-TB) — table / assets
├── orchestration/    (7, CAP-OR) — orchestration
├── map/              (4, CAP-MP) — map generation
├── icon/             (6, CAP-IC + CAP-GR) — icon & gradient / assets
└── htmlppt/          (1, CAP-HT) — html-ppt design-system render
    └── design/       (3, CAP-DR) — design-rule apply + hero text gradient + antislop P-XX spec gate
```

## SKILL.md TEMPLATE
Every SKILL.md is one file with 8 sections:
1. `# 名称` (CAP-XXX-NNN) — skill name + capability code
2. `## 定位` — positioning/purpose
3. `## 输入` — inputs
4. `## 执行` — execution steps, links to the backing MCP tool
5. `## 输出` — outputs
6. `## 门控规则` — gate rules
7. `## 复用的基础脚本` — reused base scripts
8. `## 双形态` — maps the Skill name to its MCP tool name (`cyberppt_*`)

## WHERE TO LOOK
| Task | Location |
|------|----------|
| Understand a capability | `skills/<domain>/<skill>/SKILL.md` → `## 执行` section |
| Add a new skill | create `skills/<domain>/<new-skill>/SKILL.md` + register in `scripts/mcp_<domain>.py` `TOOLS` |
| Find the MCP tool for a skill | `## 双形态` section |

## CONVENTIONS
- All SKILL.md are in Chinese.
- Capability codes map to domain prefixes: QG=quality_gate, CG=generation, CT=content, TM=template, IF=interface, OR=orchestrate, IG=infovisual, SC=infovisual, IL=media, PS=media, DG=diagram, MM=diagram, AN=motion, VD=motion, MP=mapping, IC=assets, TB=assets, HT=htmlppt, DR=design.
- Dual-form: every MCP tool's JSON output must be bit-identical to the Skill CLI equivalent.

## NOTES
- No `.py` files in `skills/` — all logic lives in `scripts/mcp_*.py`.
- The skill is the spec; the MCP server is the implementation.
- Creating a skill requires both: a SKILL.md here AND a `_tool_*` function in the matching `mcp_*.py`.