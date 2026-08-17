# 信息图流式渲染 (CAP-IG-004)

## 定位
验证流式渲染的增量 chunk 是否格式良好——AI 边输出边渲染，每个 chunk 必须非空。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `chunks` | ✅ | array[string] | 渲染 chunk 列表 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_stream_infographic --args '{"chunks":["type: x","items: y"]}'
```

## 输出
返回 `detail.chunks` + `detail.malformed`。

## 门控规则
- chunks 非空且每个 chunk 非空，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-stream` |
| MCP | `cyberppt_stream_infographic` |