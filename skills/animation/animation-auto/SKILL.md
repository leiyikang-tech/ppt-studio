# 自动动画匹配 (CAP-AN-002)

## 定位
对一批元素自动应用动画，3 种模式：auto（语义匹配）/ mixed（混合）/ random（种子随机）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `mode` | ✅ | string | auto / mixed / random |
| `elements` | ✅ | array[string] | 应用动画的元素列表 |

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_auto_animate --args '{"mode":"mixed","elements":["title-1","body-1"]}'
```

## 输出
返回 `detail.mode` + `detail.elements`（数量）。

## 门控规则
- mode 必须 ∈ auto/mixed/random；elements 非空，否则 `passed=false`。
- 数据同源于 `能力全集.md` CAP-AN-002。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/animation-auto` |
| MCP | `cyberppt_auto_animate` |