# 编辑级图表生成 (CAP-DG-001)

## 定位
从描述 + 类型生成编辑级图表（cathrynlavery/diagram-design 引擎）——12 种编辑级图表类型。

> **完整能力**：diagram-design 的完整编辑级设计系统（27 种类型 + 语义模式 + 风格门 + 无障碍契约 + 导入/导出）现已由 `skills/diagram/diagram-design/` 提供（薄封装 → `third_party/diagram-design/skills/diagram-design/SKILL.md`）。需要完整规范时走 `skills/diagram/diagram-design/`，本 skill 用于经 MCP 工具直接调用生成。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `type` | ✅ | string | architecture / flowchart / data-flow / hierarchy / comparison / timeline / chart-visual / concept / sequence / state / entity-relation / network |
| `description` | ✅ | string | 图表描述 |
| `title` | — | string | 标题 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_create_editorial_diagram --args '{"type":"architecture","description":"payment system"}'
```

## 输出
返回 `detail.type` + `detail.description` + `detail.engine="cathrynlavery/diagram-design"`。

## 门控规则
- type 必须合法；description 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`（DIAGRAM_TYPES）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-editorial` |
| MCP | `cyberppt_create_editorial_diagram` |