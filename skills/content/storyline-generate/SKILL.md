# Storyline 生成 (CAP-CT-006)

## 定位
从大纲生成 2-3 条**叙事主线备选**（brainstorm），并按受众收敛为推荐主线，遵循 `references/storyline.md` §SCR 备选与故事线评估。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `outline` | ✅ | string | slides outline JSON 路径（含 `slides[i].title`） |
| `audience` | — | string | general / tech / executive（缺省 general） |
| `alternatives` | — | integer | 备选数 2 或 3（缺省 3） |

## 执行
```bash
python3 scripts/mcp_content.py call --tool cyberppt_generate_storyline --args '{"outline":"/tmp/outline.json","audience":"executive"}'
```

## 输出
`detail.audience` + `alternatives`（每项含 `narrative`/`why`/`ordered_titles`）+ `recommended`（收敛推荐）。

## 门控规则
- outline 文件须存在且含非空 slides，否则 `passed=false`。
- narrative 模板按受众调整：executive 优先「悬念/倒置」，tech 优先「时间线/演化」。

## 复用的基础脚本
`references/storyline.md`（SCR 备选评估，数据同源）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/storyline-generate` |
| MCP | `cyberppt_generate_storyline` |