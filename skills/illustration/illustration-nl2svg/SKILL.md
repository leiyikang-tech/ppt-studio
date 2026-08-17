# SVG.chat NL→SVG (CAP-IL-005)

## 定位
规划自然语言→SVG 插图转换（SVG.chat 引擎），产出可编辑 SVG。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `instruction` | ✅ | string | 自然语言指令 |

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_nl2svg_illustration --args '{"instruction":"draw a tree"}'
```

## 输出
返回 `detail.engine="svg.chat"` + `detail.svg_output`。

## 门控规则
- instruction 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_media.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/illustration-nl2svg` |
| MCP | `cyberppt_nl2svg_illustration` |