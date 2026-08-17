# 信息图模板检索 (CAP-IG-001)

## 定位
在 AntV 内置信息图模板库中按类别检索可用模板——8 大类别（list / sequence / compare / hierarchy / relation / chart / word-cloud / interaction）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `category` | — | string | 模板类别（不在 8 类则 `passed=false`） |
| `query` | — | string | 关键词 |
| `limit` | — | integer | 返回上限（默认 10） |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_search_infographic --args '{"category":"sequence"}'
```

## 输出
返回 `detail.total` + `detail.hits[]`。

## 门控规则
- category 必须属于内置 8 类之一，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`（TEMPLATE_CATEGORIES）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-search` |
| MCP | `cyberppt_search_infographic` |