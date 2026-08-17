# 图标同步 (CAP-IC-002)

## 定位
把选定的图标从图标库复制（同步）进项目的 icons 目录，供 PPTX 重建引用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `icons_root` | ✅ | string | 图标库根目录 |
| `icon` | ✅ | string | 图标相对路径，如 chunk-filled/home.svg |
| `out_dir` | ✅ | string | 目标项目 icons 目录 |

## 执行
```bash
python3 scripts/mcp_assets.py call --tool cyberppt_sync_icon --args '{"icons_root":"<icons/","icon":"chunk-filled/home.svg","out_dir":"./icons"}'
```

## 输出
返回 `detail.icon` + `detail.copied_to`。

## 门控规则
- icons_root 必须存在，icon 必须存在，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_assets.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/icon-sync` |
| MCP | `cyberppt_sync_icon` |