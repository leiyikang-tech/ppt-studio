# Morph 转场 (CAP-AN-005)

## 定位
应用 Morph 平滑转场——源元素平滑过渡到目标元素。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `source_element` | ✅ | string | 源元素 |
| `target_element` | ✅ | string | 目标元素 |

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_apply_morph_transition --args '{"source_element":"s1","target_element":"s2"}'
```

## 输出
返回 `detail.kind="morph"` + `detail.source_element` + `detail.target_element`。

## 门控规则
- source_element 与 target_element 均必填，否则 `passed=false`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/transition-morph` |
| MCP | `cyberppt_apply_morph_transition` |