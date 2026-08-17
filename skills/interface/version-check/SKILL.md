# 版本兼容检查 (CAP-IF-008)

## 定位
检查 schema/版本兼容性——比对实际版本与所需版本，确保各引擎/能力在兼容版本上运行。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `required` | ✅ | string | 所需版本，如 `1.0.0` |
| `actual` | ✅ | string | 实际版本，如 `1.2.3` |

## 执行
调用底层版本比对（语义化版本号数值比较），等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_check_version --args '{"required":"1.0.0","actual":"1.2.3"}'
```

## 输出
返回 `detail.required` + `detail.actual` + `detail.compatible`。

## 门控规则
- required/actual 必填，缺失 → `passed=false`。
- actual ≥ required → `passed=true`；否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_interface.py`（_parse_version）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/version-check` |
| MCP | `cyberppt_check_version` |