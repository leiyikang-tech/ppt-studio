# 原生图表生成 (CAP-CG-006)

## 定位
创建 PowerPoint 原生图表 OOXML——标准图表类型（12 种），产物为可编辑原生图表而非图片。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `chart_type` | ✅ | string | 标准类型之一：column/bar/line/pie/doughnut/area/scatter/bubble/radar/stock/surface/combo |
| `series` | ❌ | array | 数据系列 |
| `out` | ❌ | string | 输出 chart XML 路径 |

## 执行
本工具内置图表 c:chartSpace XML 组装。

## 输出
返回 `detail.chart_type` + `detail.series_count` + `detail.out`。

## 门控规则
- **通过条件**：chart_type 属于标准 12 类。
- ChartEx（treemap/sunburst/histogram/pareto/box-whisker/waterfall/funnel）在 v1 未实现标准组装 → 拒绝。
- 未知类型 → `passed=false`。

## 复用的基础脚本
本工具内置逻辑（参考 MOD-CG-010 ChartCatalog）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/chart-create` |
| MCP | `cyberppt_create_chart` |