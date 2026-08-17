# 视觉元素注册 (CAP-QG-005)

## 定位
为每一页 PPTX 生成视觉元素注册表——声明所有可见元素的 P0/P1/P2 优先级、bbox 坐标与容差，供视觉保真门按元素精确比对蓝图与成品。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `registry` | ✅ | string | 输出 visual_element_registry.json 路径 |
| `elements` | ✅ | string | 元素标注 JSON 路径（含 `slide` 编号 + `elements` 数组） |

每个元素标注对象：`id`、`role`、`priority`(P0/P1/P2)、`bbox`([x,y,w,h])。

## 执行
本工具内置注册逻辑（无需外部脚本），读取 elements JSON，为每个元素计算容差：
- P0 → 3px
- P1 → 4px
- P2 → 6px

## 输出
生成 `cyberppt.visual_element_registry.v1` JSON，含 `slide/elements[]`，每个元素带 `tolerance_px`。

## 门控规则
- 优先级必须是 P0/P1/P2，未知优先级降级为 P2。
- 容差由优先级派生：P0=3px / P1=4px / P2=6px。
- 注册表供 CAP-QG-011（空间注册验证）与其他视觉门控消费。

## 复用的基础脚本
本工具内置逻辑；消费方为 CAP-QG-008（视觉 QA 门控）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/register-visual-element` |
| MCP | `cyberppt_register_visual_element` |