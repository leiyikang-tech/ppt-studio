# 品牌一致性插图生成 (CAP-IL-004)

## 定位
从简报 + 品牌调色板经**配置驱动图像模型**生成品牌一致的真实插图 PNG。未配置时诚实 `needs_image_model`。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `brief` | ✅ | string | 插图简报 |
| `palette` | ✅ | array | 品牌调色板（十六进制色值数组） |
| `output` | ✅ | string | 输出 PNG 路径 |

## 前置配置
- `IMAGE_MODEL_API_KEY`（必需）；`IMAGE_MODEL_*` 可选

## 执行
```bash
export IMAGE_MODEL_API_KEY="sk-xxxx"
python3 scripts/mcp_media.py call --tool cyberppt_create_brand_illustration --args '{"brief":"hero banner","palette":["#1a1a2e","#e94560"],"output":"/tmp/banner.png"}'
```

## 输出
`detail.output` + `width` + `height`。未配置 → `needs_image_model`。

## 门控规则
- brief / palette 非空 / output 必填，否则 `passed=false`。
- 调色板前 6 色注入 prompt 保证品牌一致性。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/illustration-brand` |
| MCP | `cyberppt_create_brand_illustration` |