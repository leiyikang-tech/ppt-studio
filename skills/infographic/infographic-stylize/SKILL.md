# 信息图风格化 (CAP-IG-007)

## 定位
选择信息图风格化引擎——rough（手绘）/ pattern-fill（图案填充）/ gradient（渐变）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `engine` | ✅ | string | rough / pattern-fill / gradient |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_stylize_infographic --args '{"engine":"rough"}'
```

## 输出
返回 `detail.engine` + `detail.applied`。

## 门控规则
- engine 必须属于 3 类之一，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`（STYLIZE_ENGINES）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-stylize` |
| MCP | `cyberppt_stylize_infographic` |