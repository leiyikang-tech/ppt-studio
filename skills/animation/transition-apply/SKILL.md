# 转场效果 (CAP-AN-004)

## 定位
应用幻灯片转场效果——fade/push/wipe/split/cover/uncover/shred/morph/dissolve/curtain/door/fracture。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `transition` | ✅ | string | fade / push / wipe / split / cover / uncover / shred / morph / dissolve / curtain / door / fracture |
| `duration_ms` | — | integer | 时长（默认 500） |

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_apply_transition --args '{"transition":"morph","duration_ms":600}'
```

## 输出
返回 `detail.transition` + `detail.duration_ms` + `detail.is_morph`。

## 门控规则
- transition 必填且 ∈ 允许集合；duration_ms > 0，否则 `passed=false`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/transition-apply` |
| MCP | `cyberppt_apply_transition` |