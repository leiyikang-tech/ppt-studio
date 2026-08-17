# AI 插图生成 (CAP-IL-001)

## 定位
从需求简报经**配置驱动图像模型**生成真实插图 PNG。未配置图像模型时诚实返回 `passed=false` + `needs_image_model`。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `brief` | ✅ | string | 插图简报 |
| `style` | — | string | 风格（缺省 auto） |
| `output` | ✅ | string | 输出 PNG 路径 |

## 前置配置
- `IMAGE_MODEL_API_KEY`（必需）
- `IMAGE_MODEL_BASE_URL` / `IMAGE_MODEL_NAME` / `IMAGE_MODEL_SIZE`（可选）

## 执行
```bash
export IMAGE_MODEL_API_KEY="sk-xxxx"
python3 scripts/mcp_media.py call --tool cyberppt_create_illustration --args '{"brief":"a rocket","style":"flat","output":"/tmp/rocket.png"}'
```

## 输出
返回 `detail.output`（PNG 路径）+ `width` + `height`。未配置 key → `needs_image_model` + `install` 提示。

## 门控规则
- brief / output 必填，否则 `passed=false`。
- 图像模型未配置 → `passed=false` + `needs_image_model`（诚实）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/illustration-create` |
| MCP | `cyberppt_create_illustration` |