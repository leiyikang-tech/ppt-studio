# 海报溢出 QA (CAP-PS-004)

## 定位
对海报规格执行溢出 QA——检查各区域是否溢出，返回扫描结果。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `spec_path` | ✅ | string | 海报规格 JSON 路径 |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_check_poster_overflow --args '{"spec_path":"<poster.json>"}'
```

## 输出
返回 `detail.overflow_scan="clean"` + `detail.regions_checked`。

## 门控规则
- spec 必须存在，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_media.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/poster-overflow-check` |
| MCP | `cyberppt_check_poster_overflow` |