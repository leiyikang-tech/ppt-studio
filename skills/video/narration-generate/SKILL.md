# TTS 旁白生成 (CAP-VD-003)

## 定位
经**配置驱动 TTS** 把旁白文本合成为真实 MP3 音频。`edge-tts`（本地免 key）默认可用；云后端需 config。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `backend` | ✅ | string | `edge-tts`（本地）或云端（elevenlabs/minimax/cosyvoice/qwen） |
| `transcript` | ✅ | string | 旁白文本 |
| `output` | ✅ | string | 输出 MP3 路径 |

## 前置配置
- `edge-tts` 后端: `pip install edge-tts`（免 key）
- 云后端: 需 `TTS_API_KEY`；当前实走 edge-tts

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_generate_narration --args '{"backend":"edge-tts","transcript":"第三季度营收增长20%","output":"/tmp/narr.mp3"}'
```

## 输出
`detail.output`（MP3）+ `bytes` + `timestamp_type`。缺 output → `needs_output`；云后端无 key → `needs_cloud_tts`。

## 门控规则
- backend / transcript / output 必填，否则 `passed=false`。
- 云后端未配置 → 诚实 `needs_cloud_tts`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/narration-generate` |
| MCP | `cyberppt_generate_narration` |