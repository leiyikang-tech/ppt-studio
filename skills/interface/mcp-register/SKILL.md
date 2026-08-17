# MCP 工具注册 (CAP-IF-002)

## 定位
将新工具注册进接口层——校验工具签名（inputSchema），注册后即可通过 MCP 网关发现与调用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `name` | ✅ | string | 工具名 |
| `tool_spec` | ✅ | string | 工具规格 JSON 路径（含 inputSchema） |

## 执行
调用底层 `scripts/mcp_interface.py`，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_register_tool --args '{"name":"cyberppt_x","tool_spec":"<spec.json>"}'
```

## 输出
返回 `detail.registered` + `detail.schema_valid`。

## 门控规则
- tool_spec 必须存在且含 `inputSchema`，否则 `passed=false`。
- 注册成功即通过。

## 复用的基础脚本
`scripts/mcp_interface.py`（CATALOG 常量）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/mcp-register` |
| MCP | `cyberppt_register_tool` |