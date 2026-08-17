# 标签碰撞检测 (CAP-QG-014)

## 定位
检测数据标签/文字标注之间的重叠碰撞——防止图表标签互相覆盖导致可读性下降。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `analysis` | ✅ | string | 标签布局分析 JSON 路径（含 `collisions[]`） |

## 执行
本工具内置判定逻辑，读取 analysis 的 `collisions` 数组。

## 输出
返回 JSON，`detail.collisions[]` 列出碰撞对（标签 id、重叠区域）。

## 门控规则
- **通过条件**：`collisions` 为空。
- 任意标签重叠 → `passed=false`，报告碰撞位置。

## 复用的基础脚本
本工具内置逻辑；消费 `compare_render.py` / `measure_blueprint.py` 的标签位置输出。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-label-collision` |
| MCP | `cyberppt_validate_label_collision` |