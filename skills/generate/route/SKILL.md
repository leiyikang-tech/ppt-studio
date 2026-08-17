# 路由决策 (CAP-CG-010)

## 定位
决定请求分发到哪个生成管线——4 路由自动分发：Generate / Create Template / Fill Native / Enhance Native。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `request` | ✅ | string | 用户请求/任务文本 |
| `has_template` | ❌ | boolean | 是否提供了已有模板/PPTX |
| `existing_pptx` | ❌ | string | 已有 PPTX 路径（若提供） |

## 执行
本工具内置路由判定：
- 已有模板/PPTX 存在时：含增强语义 → enhance_native；含回填语义 → fill_native；含模板语义 → create_template；否则 → enhance_native。
- 无已有模板：→ generate。

## 输出
返回 `detail.route`（generate / create_template / fill_native / enhance_native）+ `detail.route_name`。

## 门控规则
- **通过条件**：`request` 非空（空/缺失 → `passed=false`）。
- 支持中英文关键词（从零/生成/generate、模板/template、回填/fill、增强/enhance）。
- 路由准确率目标 100%。

## 复用的基础脚本
本工具内置逻辑。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/route` |
| MCP | `cyberppt_route_request` |