# 渐变主导色板 (CAP-GR-003)

## 定位
从 Aura 渐变中推导一组"展平"的主导色标（去透明、去纯白叠底、跨层按序去重），作为 PPT gradFill / 图表配色 / 文字渐变的可编辑色板。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `id` | ✅ | string | 渐变 id |
| `max_stops` | — | integer | 返回色标上限（默认 5，1–10） |
| `index` | — | string | 可选渐变库 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_gradient_palette --args '{"id":"ember-glow","max_stops":4}'
```

## 输出
返回 `detail.palette[]`（#hex 有序色标）+ `detail.base` + `detail.dark` + `detail.text`。

## 门控规则
- id 必填；max_stops 越界时报错。
- 纯白（#ffffff 叠底）与 base 底色被排除；低 alpha（<0.55）色标被跳过，避免把 blend 叠晕误当主色。
- 该色板是"可编辑渐变"的近似（丢失多层 blend+blur 雾感）——忠实还原请用 CAP-PS-006 渲染背景图。

## 复用的基础脚本
`scripts/mcp_assets.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/gradient-palette` |
| MCP | `cyberppt_gradient_palette` |