# PlantUML 渲染 (CAP-DG-009)

## 定位
把 PlantUML 源码经 **`java -jar plantuml.jar`** 渲染为真实 SVG。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `src` | ✅ | string | PlantUML 源码（`@startuml ... @enduml`） |
| `output` | ✅ | string | 输出 SVG 路径 |

## 前置配置
- `java` + `plantuml.jar`（下载至 `/opt/plantuml/`、`/usr/share/java/` 或 `PATH`）

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_render_plantuml --args '{"src":"@startuml\nAlice->Bob: hi\n@enduml","output":"/tmp/uml.svg"}'
```

## 输出
`detail.real_svg=true` + `output`（真实 SVG）。缺 java/jar → `needs_engine` + 下载提示。

## 门控规则
- src / output 非空；java + plantuml.jar 不可用 → 诚实 `needs_engine`。
- Kroki 不再是渲染后端。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-plantuml` |
| MCP | `cyberppt_render_plantuml` |