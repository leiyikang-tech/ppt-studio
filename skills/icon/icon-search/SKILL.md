# 图标检索 (CAP-IC-001)

## 定位
在图标库索引中按关键词/子串检索可用图标，返回命中结果（含库归属）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `index` | ✅ | string | 图标索引 JSON 路径（如 assets/icons/index.json） |
| `query` | ✅ | string | 检索关键词 |
| `library` | — | string | 按风格库过滤（chunk-filled / tabler-outline 等） |
| `limit` | — | integer | 返回上限（默认 10） |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_search_icon --args '{"index":"<index.json>","query":"chart","library":"chunk-filled"}'
```

## 输出
返回 `detail.hits[]` + `detail.total` + `detail.library`。

## 门控规则
- index 必须存在，query 必填，否则 `passed=false`。
- 单张 deck 只用一种风格库（配合 CAP-OR-005 约束门 icon-lib-mix）。

## 复用的基础脚本
`scripts/mcp_assets.py`（替代 select_icon.py search）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/icon-search` |
| MCP | `cyberppt_search_icon` |