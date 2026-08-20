# 渐变详情 (CAP-GR-002)

## 定位
按 id 返回 Aura 渐变库中单个渐变的完整层数据（color stops、blend mode、blur、opacity、grain），供其它工具消费或人工检视。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `id` | ✅ | string | 渐变 id |
| `index` | — | string | 可选渐变库 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_gradient_detail --args '{"id":"aurora-borealis"}'
```

## 输出
返回 `detail.gradient`：id/name/category/mood/desc/dark/text/base/grain/layers（每层含 blendMode/blur/opacity/stops[]）。

## 门控规则
- id 必填，找不到时报 `gradient not found`（passed=false）。
- layers[].stops 提供 rgba 与 hex + pos 百分比，可直接重建可编辑渐变（PPT gradFill / CSS）。

## 复用的基础脚本
`scripts/mcp_assets.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/gradient-detail` |
| MCP | `cyberppt_gradient_detail` |