# DSL 桥接转换 (CAP-IF-003)

## 定位
在三种 DSL 方言之间双向转译——AntV Infographic DSL / PPT Master JSON / CyberPPT manifest，使各引擎产物能进入统一门控管线。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `from` | ✅ | string | 源方言：antv_infographic / ppt_master_json / cyberppt_manifest |
| `to` | ✅ | string | 目标方言（同上） |
| `content` | ✅ | string | 源 DSL JSON 路径 |

## 执行
调用底层桥接逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_bridge_dsl --args '{"from":"antv_infographic","to":"cyberppt_manifest","content":"<d.json>"}'
```

## 输出
返回 `detail.from` + `detail.to` + `detail.converted` + `detail.elements`。

## 门控规则
- from/to 必须是三种方言之一，且 from≠to，否则 `passed=false`。
- content 必须存在。

## 复用的基础脚本
`scripts/mcp_interface.py`（DSL_DIALECTS 常量）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/dsl-bridge` |
| MCP | `cyberppt_bridge_dsl` |