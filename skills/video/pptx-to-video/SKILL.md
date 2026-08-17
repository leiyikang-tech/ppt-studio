# PPT→视频转换 (CAP-VD-001)

## 定位
把真实的 `.pptx` 文件经 **LibreOffice 渲染帧 + ffmpeg 合成** 为真实 MP4 视频。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx_path` | ✅ | string | 输入 .pptx 路径（须存在） |
| `output` | ✅ | string | 输出 MP4 路径 |
| `fps` | — | integer | 每秒帧数（默认 2） |

## 前置配置
- `soffice` / `libreoffice`（渲染 PPT 帧）
- `ffmpeg`（合成视频）

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_convert_pptx_to_video --args '{"pptx_path":"/tmp/deck.pptx","output":"/tmp/deck.mp4","fps":2}'
```

## 输出
`detail.output`（MP4）+ `slides` + `bytes`。缺引擎 → `needs_engine` + 安装提示。

## 门控规则
- pptx_path 须为存在的文件；output 必填，否则 `passed=false`。
- 缺 soffice/ffmpeg → 诚实 `needs_engine`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/pptx-to-video` |
| MCP | `cyberppt_convert_pptx_to_video` |