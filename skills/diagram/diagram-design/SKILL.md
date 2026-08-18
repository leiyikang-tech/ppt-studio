# Diagram-Design 编辑级图表生成 (CAP-DG-015)

## 定位
**薄封装** — 指向第三方 submodule `third_party/diagram-design/skills/diagram-design/SKILL.md` 的完整图表设计系统（cathrynlavery/diagram-design）。

本 SKILL.md 只是入口；**完整的图表生成规范**（editorial 编辑级设计系统、27 种类型、语义模式、风格门、无障碍 SVG 契约、尺寸/细节档位、导出流程）都定义在 submodule 的 SKILL.md 中，AI 智能体须按其完整执行。此处不复制、不重复其规范，只做双层路径引用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `type` | ✅ | string | 27 种编辑级图表类型之一（architecture / flowchart / sequence / state / er / data-flow / timeline / swimlane / quadrant / radar / loop / nested / tree / org-chart / layers / venn / pyramid / bar / line / gantt / scatter / high-level / process / medallion / dp-integration / dp-security-matrix / it-state） |
| `description` | ✅ | string | 图表内容描述（节点/关系/行为语义） |
| `title` | — | string | 图表标题 |
| `size` | — | string | doc-inline / doc-wide / slide-16x9 / slide-4x3 / social-og / social-square / print 等（决定 viewBox 与排版档位） |
| `detail` | — | string | faithful / balanced / simplified（复杂度预算） |
| `audience` | — | string | engineer / mixed / executive（用词而非数量） |
| `style` | — | string | 品牌标记 / 客户端 profile 选择 |

## 执行
```
用户描述图表 → AI 智能体读取本 SKILL.md 所指完整规范 → 产出符合 diagram-design 规范的 HTML/SVG → ppt-studio 的 mcp_diagram.py 转为 PPTX
```

具体执行流程（双层）：

1. **读完整规范**：打开 [`SKILL.md`](../../../third_party/diagram-design/skills/diagram-design/SKILL.md)（submodule 权威副本）。首次在项目内生成前执行其「§0 风格门」，确认品牌样式被定制或显式选择默认。
2. **按需加载 references**（经符号链接 `references/` → submodule 同目录）：
   - 语义模式：`references/semantic-patterns.md`（行为/状态/强制/风险优先选模式，再选类型）
   - 类型布局：`references/type-*.md`（选中的类型的布局语法，仅加载所选类型的引用）
   - 品牌：`references/style-guide.md` / `references/onboarding.md` / `references/profiles.md`
   - 导入/导出：`references/import-drawio.md` / `references/import-mermaid.md` / `references/export.md` / `references/animation.md` / `references/output-spec.md`
3. **生成 HTML/SVG**：按 submodule 规范产出**单文件自包含 HTML**（内嵌 CSS + inline SVG，默认静态，运动版须在 `prefers-reduced-motion: reduce` 下完整呈现语义），并遵守其「无障碍 SVG 契约」。
4. **转 PPTX**：把生成的 HTML/SVG 交给 ppt-studio 的 `scripts/mcp_diagram.py`（`cyberppt_embed_*` / `cyberppt_diagram_*` 工具），转成 PPTX 原生形状（见 `diagram-embed` / `diagram-render` 的 `## 双形态`）。

```bash
# 将 diagram-design 的 SVG 嵌入 PPTX（示意，走 mcp_diagram.py 工具）
python3 scripts/mcp_diagram.py call --tool cyberppt_embed_svg --args '{"svg":"out.svg","output":"deck.pptx"}'
```

## 输出
- 自包含 HTML/SVG 图文件（符合 diagram-design 编辑级规范，含无障碍 `role="img"` / `<title>` / `<desc>`）。
- 可选转换为 PPTX（经 mcp_diagram.py 嵌入，产出原生可编辑形状）。
- 引擎标识 `engine="cathrynlavery/diagram-design"`（`## 复用` 的 mcp_diagram.py）。

## 门控规则
- **完整规范以 submodule SKILL.md 为准**：本文件是入口，不承载生成逻辑；AI 智能体须读取远端 SKILL.md + 对应类型引用后才能生成，禁止凭记忆臆造 layout。
- 首次项目生成必须通过「风格门」（品牌定制或显式默认）。
- 复杂度预算：>9 节点须分区（zoned），>24 节点须拆 overview + detail；链接规则不随档位放松。
- 无障碍契约必须满足（`<svg>` 携带 `role="img"` + `aria-labelledby`，`<title>` 为 `<svg>` 首子元素且 ID 前缀唯一）。
- 导出 PNG/SVG 须**用户显式要求**才执行，禁止未提醒产出。
- 不复制 submodule、不修改 submodule 文件；本目录仅符号链接引用。

## 复用的基础脚本
- `third_party/diagram-design/skills/diagram-design/SKILL.md` + `references/`（编辑级设计系统规范，符号链接引用，非复制）。
- `scripts/mcp_diagram.py`（DIAGRAM_TYPES / 图表→PPTX 转换、嵌入）。
- `scripts/engine_host.py`（若涉及 PNG 渲染导出，engine 检测/运行基建）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-design` |
| MCP | `cyberppt_create_editorial_diagram` / `cyberppt_embed_*` / `cyberppt_diagram_*`（mcp_diagram.py 中的图表工具） |

> **路径索引**：完整规范 → `third_party/diagram-design/skills/diagram-design/SKILL.md`；
> 类型/样式引用 → `skills/diagram/diagram-design/references/`（符号链接 → `../../../third_party/diagram-design/skills/diagram-design/references/`）。