# Manifest 验证 (CAP-IF-005)

## 定位
验证 slide_manifest 的结构完整性——检查单页模式 + 每页 generation_engine 是否齐全，确保 manifest 可安全进入门控管线。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `manifest` | ✅ | string | slide_manifest JSON 路径 |

## 执行
调用底层校验逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_validate_manifest --args '{"manifest":"<m.json>"}'
```

## 输出
返回 `detail.valid` + `detail.problems` + `detail.slide_count`。

## 门控规则
- **通过条件**：mode == single_page 且无 structure problem。
- mode 为 batch（批量模式）→ `passed=false`（禁止批量化生成）。
- 页缺 generation_engine → `passed=false`。

## 复用的基础脚本
`scripts/mcp_interface.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/manifest-validate` |
| MCP | `cyberppt_validate_manifest` |