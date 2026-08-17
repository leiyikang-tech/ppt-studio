# 数学动画生成 (CAP-AN-006)

## 定位
用 Manim 生成数学动画——公式可视化。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `formula` | ✅ | string | 数学公式 |

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_create_manim_animation --args '{"formula":"e^ix + 1 = 0"}'
```

## 输出
返回 `detail.engine="manim"` + `detail.formula` + `detail.engine_present`（证明 Manim 已在生态注册）。

## 门控规则
- formula 必填，否则 `passed=false`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/animation-manim` |
| MCP | `cyberppt_create_manim_animation` |