# 程序化视频生成 (CAP-VD-002)

## 定位
把多行脚本经 **SVG 帧 → PNG → ffmpeg 合成** 生成为真实 MP4 视频。每行一个镜头，停留 2 秒。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `script` | ✅ | string | 视频脚本（每行一个镜头） |
| `output` | ✅ | string | 输出 MP4 路径 |

## 前置配置
- `ffmpeg`（合成）

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_generate_video --args '{"script":"量子计算崛起\n融资达10亿","output":"/tmp/gvid.mp4"}'
```

## 输出
`detail.output`（MP4）+ `scenes` + `bytes`。缺 output → `needs_output`；缺 ffmpeg → `needs_engine`。

## 门控规则
- script / output 必填，否则 `passed=false`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/video-generate` |
| MCP | `cyberppt_generate_video` |