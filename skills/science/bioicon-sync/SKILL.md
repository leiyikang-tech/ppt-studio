# 生物医学图标同步 (CAP-SC-004)

## 定位
把选定的 Bioicon 复制进项目资源目录，供 PPTX 重建引用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `icon` | ✅ | string | 图标相对路径或文件名 |
| `icons_root` | — | string | bioicons 库根目录 |
| `out_dir` | — | string | 目标目录 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_sync_bioicon --args '{"icons_root":"<bioicons/","icon":"cell.svg","out_dir":"./assets"}'
```

## 输出
返回 `detail.icon` + `detail.copied_to`。

## 门控规则
- icon 必填，icons_root/out_dir 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/bioicon-sync` |
| MCP | `cyberppt_sync_bioicon` |