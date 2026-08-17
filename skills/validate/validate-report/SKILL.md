# 验证报告生成 (CAP-QG-015)

## 定位
将多份验证/改动报告合并为一份统一 JSON 报告——汇总来自各门控、各页的 errors 与 warnings，供终态交付审计。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `files` | ❌ | array[string] | 待合并的报告 JSON 路径列表 |
| `out` | ✅ | string | 输出合并报告 JSON 路径 |

## 执行
本工具内置合并逻辑：逐一读取 files 中的 JSON 报告，合并其 `errors` 与 `warnings`；缺失/不可解析的报告记录为 error（不影响整体合并文件的生成）。

## 输出
生成合并 JSON（`cyberppt.quality_gate.v1`），含 `sources[]` + `errors[]` + `warnings[]`。返回 `detail.out` + `detail.source_count` + `detail.error_count`。

## 门控规则
- **通过条件**：合并报告文件成功生成（内容中的 errors 是数据，不因内容含错而阻断报告生成本身）。
- 报告生成成功即 `passed=true`。

## 复用的基础脚本
本工具内置逻辑；消费 `build_rework_report.py` 及各门控 report 输出。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-report` |
| MCP | `cyberppt_generate_validation_report` |