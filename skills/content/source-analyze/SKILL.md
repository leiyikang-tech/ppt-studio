# 源材料分析 (CAP-CT-005)

## 定位
读取源材料（txt/md），按 `references/source-analysis.md` 证据表规则逐行判定 **fact / claim / data** 分类，输出结构化证据表，并标记潜在冲突与过宽断言。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `source` | ✅ | string | 源材料路径（txt/md，须存在） |
| `title` | — | string | 材料标题（缺省取文件名） |

## 执行
```bash
python3 scripts/mcp_content.py call --tool cyberppt_analyze_source --args '{"source":"/tmp/source.txt","title":"新材料分析"}'
```

## 输出
`detail.title` + `evidence_table`（每行含 `statement` + `evidence_type`）+ `evidence_count` + `flags`（possible_conflict / unsupported_broad_claim）。

## 门控规则
- source 文件须存在，否则 `passed=false`。
- evidence_type 判定：含数字→`data`；以句号结尾→`claim`；其余→`fact`。
- 含冲突连接词（但/然而/不过/却）→ 标 `possible_conflict`。

## 复用的基础脚本
`references/source-analysis.md`（证据表规则，数据同源）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/source-analyze` |
| MCP | `cyberppt_analyze_source` |