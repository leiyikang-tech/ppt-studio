# 海报生成 (CAP-PS-001)

## 定位
从内容 + 布局构建海报规格（posterskill 引擎）——hero / grid / split / bento / timeline / centerpiece。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `content` | ✅ | string | 海报内容 |
| `layout` | — | string | 布局（默认 hero，须在预设 6 种内） |
| `title` | — | string | 标题 |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_create_poster --args '{"content":"hackathon","layout":"bento"}'
```

## 输出
返回 `detail.content` + `detail.layout` + `detail.engine="posterskill"`。

## 门控规则
- content 必填；layout 必须合法，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_media.py`（POSTER_LAYOUTS）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/poster-create` |
| MCP | `cyberppt_create_poster` |