# 决策日志 (CAP-OR-007)

## 定位
把每次路由/选择决策追加到可追溯的决策日志（JSONL），提供决策摘要哈希，供审计与测试。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `log` | ✅ | string | 决策日志 JSONL 路径 |
| `decision` | ✅ | string | 决策内容，如 "route=generate-pptx; skill=poster-create" |

## 执行
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_record_decision --args '{"log":"<decisions.jsonl>","decision":"route=generate-pptx"}'
```

## 输出
返回 `detail.logged_to` + `detail.digest`（SHA256 前 10 位）+ `detail.decision`，追加一行到日志。

## 门控规则
- log 与 decision 必填，否则 `passed=false`。
- 每条决策可据此哈希追踪来源。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/decision-log` |
| MCP | `cyberppt_record_decision` |