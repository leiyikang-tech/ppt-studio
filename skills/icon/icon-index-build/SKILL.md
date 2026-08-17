# 图标库索引构建 (CAP-IC-003)

## 定位
（重新）构建/验证图标库索引——统计 SVG 数量，确认索引构建入口可用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `icons_root` | — | string | 图标库根目录 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_build_icon_index --args '{"icons_root":"<icons/"}'
```

## 输出
返回 `detail.icons_root` + `detail.svg_count`。

## 门控规则
- icons_root 必须存在，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_assets.py`（对应 select_icon.py build-index）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/icon-index-build` |
| MCP | `cyberppt_build_icon_index` |