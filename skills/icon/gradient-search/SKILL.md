# 渐变库检索 (CAP-GR-001)

## 定位
在 Aura 渐变库（206 个分层 CSS 渐变）中按 mood / category / 关键词 / 深浅主题检索，返回渐变元数据列表。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `query` | — | string | 关键词（匹配 id/name/desc） |
| `mood` | — | string | warm / cool / vivid / dark |
| `category` | — | string | aura / mesh / nebula / prism / lattice / grain / glass / flux |
| `dark` | — | boolean | 是否深色系 |
| `limit` | — | integer | 返回上限（默认 12） |
| `index` | — | string | 可选渐变库 JSON 路径（默认 assets/gradients/gradients.json） |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_search_gradient --args '{"mood":"warm","limit":5}'
```

## 输出
返回 `detail.hits[]`（id/name/category/mood/dark/desc）+ `detail.total` + 各过滤条件。

## 门控规则
- mood 或 category 非法值按无过滤处理（仅对 mood 枚举校验）。
- 渐变库 JSON 不存在时报 `gradient index not found`（passed=false）。
- 数据源为 Aura（open-source）的语义化快照，颜色以 `#hex` + rgba alpha 形式给出，供下游可编辑渐变使用。

## 复用的基础脚本
`scripts/mcp_assets.py`（assets 域；渐变库数据由 Aura 仓库导出，见 assets/gradients/gradients.json）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/gradient-search` |
| MCP | `cyberppt_search_gradient` |