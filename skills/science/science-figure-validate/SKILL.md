# 科学图 QA 验证 (CAP-SC-002)

## 定位
对科学图执行 Scipilot QA——检查坐标轴/单位/来源/标题/刻度标签等 6 项。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `spec_path` | ✅ | string | 科学图规格 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_validate_science_figure --args '{"spec_path":"<spec.json>"}'
```

## 输出
返回 `detail.checks{}` + `detail.passed_checks`。

## 门控规则
- spec 必须存在，否则 `passed=false`。
- QA 项：axes / units / source / caption / scale / tick-labels。

## 复用的基础脚本
`scripts/mcp_infovisual.py`（SCIENCE_QA_CHECKS）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/science-figure-validate` |
| MCP | `cyberppt_validate_science_figure` |