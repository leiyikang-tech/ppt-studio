# 字幕嵌入 (CAP-VD-005)

## 定位
把字幕文件嵌入幻灯片为 p:audio 元素。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `subtitle` | ✅ | string | 字幕文件路径 |

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_embed_subtitle --args '{"subtitle":"out.srt"}'
```

## 输出
返回 `detail.embedded_as="p:audio"` + `detail.subtitle_path`。

## 门控规则
- subtitle 必填，否则 `passed=false`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/subtitle-embed` |
| MCP | `cyberppt_embed_subtitle` |