# 旁白同步 (CAP-VD-004)

## 定位
同步旁白音频与幻灯片。`subtitle_merge` 模式经 ffprobe 取音频时长并生成真实 SRT 字幕。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `sync_mode` | — | string | fingerprint / animation_timing / subtitle_merge（默认 fingerprint） |
| `audio` | ✅ | string | 旁白 MP3 路径 |
| `output` | ✅（subtitle_merge） | string | 输出 SRT/TXT 路径 |

## 执行
```bash
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1 /tmp/narr.mp3
python3 scripts/mcp_motion.py call --tool cyberppt_sync_narration --args '{"sync_mode":"subtitle_merge","audio":"/tmp/narr.mp3","output":"/tmp/sync.srt"}'
```

## 输出
`subtitle_merge` 模式 → 真实 SRT 文件 + `duration_s`（ffprobe）。缺 audio → `needs_audio`。

## 门控规则
- sync_mode ∈ 3 阶段；subtitle_merge 需 audio + output，否则 `passed=false`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/narration-sync` |
| MCP | `cyberppt_sync_narration` |