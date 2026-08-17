# 海报布局选择 (CAP-PS-002)

## 定位
按名称选择海报布局——hero / grid / split / bento / timeline / centerpiece。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `layout` | ✅ | string | 布局名（须在预设 6 种内） |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_select_poster_layout --args '{"layout":"timeline"}'
```

## 输出
返回 `detail.layout` + `detail.selected`。

## 门控规则
- layout 必须合法，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_media.py`（POSTER_LAYOUTS）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/poster-layout` |
| MCP | `cyberppt_select_poster_layout` |