# 生物医学图标检索 (CAP-SC-003)

## 定位
在 Bioicons 库（1400+ 免费 SVG 生物学/化学图标）中检索图标。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `query` | ✅ | string | 检索关键词 |
| `index` | — | string | 可选：bioicons 索引 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_search_bioicon --args '{"query":"cell"}'
```

## 输出
返回 `detail.query` + `detail.hits[]` + `detail.total`。

## 门控规则
- query 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/bioicon-search` |
| MCP | `cyberppt_search_bioicon` |