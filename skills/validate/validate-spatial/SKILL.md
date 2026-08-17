# 空间注册验证 (CAP-QG-011)

## 定位
验证成品与蓝图的元素在空间上精确对齐——中心偏差 ≤2%、关键节点偏差 ≤6px，确保 P0/P1/P2 元素落位准确。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `registry` | ✅ | string | visual_element_registry.json 路径 |
| `bbox_delta` | ✅ | string | bbox 差异报告 JSON 路径（含 `center_deviation_pct` + `key_node_deviation_px`） |

## 执行
本工具内置判定逻辑，读取 registry + bbox_delta 的偏差值。

## 输出
返回 JSON，`detail.center_deviation_pct` + `detail.key_node_deviation_px`。

## 门控规则
- **通过条件**：`center_deviation_pct <= 2.0` AND `key_node_deviation_px <= 6.0`。
- 任一超差 → `passed=false`，报告具体偏差值。

## 复用的基础脚本
本工具内置逻辑；消费 `measure_blueprint.py` / `compare_render.py` 的差异输出。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-spatial` |
| MCP | `cyberppt_validate_spatial` |