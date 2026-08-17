# 引擎选择 (CAP-OR-002)

## 定位
把资产/域类型路由到最优生成引擎（skill 级）——比模块 D 的 `route_engine`（CAP-IF-006）更进一步，到引擎+优先级。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `asset_type` | ✅ | string | 域或文件类型：infographic / science / diagram / animation / video / mindmap / map / chart / table / formula / .pptx 等 |

## 执行
内置域→引擎映射：
```bash
python3 scripts/mcp_orchestrate.py call --tool cyberppt_select_engine --args '{"asset_type":"infographic"}'
```

## 输出
返回 `detail.engine` + `detail.priority`。

## 门控规则
- asset_type 必填；未知类型 → `passed=false`。
- 引擎优先级（冲突时优先生效）：CyberPPT(80) > DD(75) > AntV(72) > Scipilot(70) > GT(68) > Markmap(66) > Remotion(62) > Manim(60) > Banana(58) > Posterskill(56) > Folium(54) > PPTM(55)。

## 复用的基础脚本
`scripts/mcp_orchestrate.py`（DOMAIN_ENGINE + ENGINE_PRIORITY）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/engine-select` |
| MCP | `cyberppt_select_engine` |