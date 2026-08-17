# 插图风格管理 (CAP-IL-002)

## 定位
设置/管理插图风格——watercolor / flat / isometric / line-art / 3d-render / pixel。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `style` | ✅ | string | 风格名（须在预设 6 种内） |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_manage_illustration_style --args '{"style":"isometric"}'
```

## 输出
返回 `detail.style` + `detail.applied`。

## 门控规则
- style 必须属于预设 6 种，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_media.py`（ILLUSTRATION_STYLES）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/illustration-style` |
| MCP | `cyberppt_manage_illustration_style` |