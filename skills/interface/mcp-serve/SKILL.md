# MCP Server 启动 (CAP-IF-001)

## 定位
启动 ppt-studio 的 MCP 网关——承载全部 15+9+12+12 个工具的统一接入点。本身即 `scripts/mcp_*` 的 serve 模式。

## 输入
无参数（服务器常驻进程）。

## 执行
启动任一模块的 MCP server：
```bash
python3 scripts/mcp_interface.py serve
python3 scripts/mcp_quality_gate.py serve
python3 scripts/mcp_generation.py serve
python3 scripts/mcp_content.py serve
```

## 输出
stdio JSON-RPC 协议流：initialize / tools/list / tools/call。

## 门控规则
- 服务器必须响应 initialize，返回 `serverInfo` + `protocolVersion`。
- tools/call 的错误映射为 isError，不崩溃服务器。

## 复用的基础脚本
`scripts/mcp_*.py`（所有模块的 serve 模式）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/mcp-serve` |
| MCP | 自身（无独立工具） |