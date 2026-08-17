# 流程编排 (CAP-OR-006)

## 定位
产出三阶段编排计划（分析→蓝图→重建），每阶段含步骤清单 + 路由选择，是整条生产管线的执行蓝图。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `requirement` | ✅ | string | 需求描述 |
| `route` | — | string | 路由：generate-pptx（默认）/ create-template / fill-native / enhance-native |

## 执行
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_orchestrate_flow --args '{"requirement":"new deck","route":"generate-pptx"}'
```

## 输出
返回 `detail.route` + `detail.phases[]`（analysis / blueprint / rebuild，每阶段含步骤）。

## 门控规则
- requirement 必填；route 必须属于 4 种之一，否则 `passed=false`。
- phase1=analysis（源分析→storyline→fact_id→content_lock→G01）、phase2=blueprint（草图→签名→注册→style→G02）、phase3=rebuild（路由→选技能→逐页生成→双硬门→逐页审批）。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`（ROUTES）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/flow-orchestrate` |
| MCP | `cyberppt_orchestrate_flow` |