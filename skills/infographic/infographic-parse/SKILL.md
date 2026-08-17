# 信息图 DSL 解析 (CAP-IG-002)

## 定位
解析/验证 AntV Infographic DSL 片段——AntV DSL 是缩进式语法，要求至少一个根键 + 非空体。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `dsl` | ✅ | string | DSL 片段 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_parse_infographic_dsl --args '{"dsl":"type: sequence\\nitems:\\n  - a"}'
```

## 输出
返回 `detail.parsed` + `detail.length`。

## 门控规则
- dsl 必填且必须含 `key:` / `key=` 根标记，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-parse` |
| MCP | `cyberppt_parse_infographic_dsl` |