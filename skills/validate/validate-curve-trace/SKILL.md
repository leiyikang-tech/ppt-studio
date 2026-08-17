# 曲线追踪验证 (CAP-QG-006)

## 定位
验证核心曲线的几何保真——核心曲线必须采集 ≥16 个采样点进行追踪比对，确保 SVG/蓝图曲线在 PPTX 中重建为高保真原生几何，而非截断或退化为图片/预设形状。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `trace_report` | ✅ | string | 曲线追踪分析 JSON 路径（含 `curves` 数组） |
| `min_points` | ❌ | integer | 最小采样点，默认 16 |

每个 curve 对象含 `id` 与 `sample_points`。

## 执行
本工具内置判定逻辑，读取 trace_report 的 curves，逐一比对 `sample_points` 与 `min_points`。

## 输出
返回 JSON，`detail.curves_checked` + `detail.insufficient[]` 列出采样不足的曲线。

## 门控规则
- **通过条件**：所有曲线的 `sample_points >= min_points`(默认16)。
- 任意曲线采样不足 → `passed=false`，报告具体曲线 id 与差距。
- 配套 7 步强制序列：trace crop → geometry analysis → debug artifact → render comparison。

## 复用的基础脚本
本工具内置逻辑；上报来自 `compare_render.py` / `measure_blueprint.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-curve-trace` |
| MCP | `cyberppt_validate_curve_trace` |