# 跨引擎路由 (CAP-IF-006)

## 定位
将资产类型路由到正确的生成引擎——pptxgenjs/svg→cyberppt、antv-infographic→antv、latex/chart→pptm，确保每种资产用最合适的引擎生成。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `asset_type` | ✅ | string | pptxgenjs / svg / drawingml / antv-infographic / latex / chart |

## 执行
调用底层路由逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_route_engine --args '{"asset_type":"antv-infographic"}'
```

## 输出
返回 `detail.asset_type` + `detail.engine`。

## 门控规则
- asset_type 必须属于已知类型，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_interface.py`（ENGINES 常量）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/engine-route` |
| MCP | `cyberppt_route_engine` |