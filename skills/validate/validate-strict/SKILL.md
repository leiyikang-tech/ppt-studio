# 116 检查码验证 (CAP-QG-002)

## 定位
对 PPTX 做全文严格校验——116 个检查码（97 strict-fail + 11 always-error + 8 warning）全部判定，strict 模式下 hard-rule 违规提升为 errors。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 待验证 PPTX 路径 |
| `manifest` | ❌ | string | slide_manifest.json 路径 |
| `visual_qa` | ❌ | string | visual_qa_gate.json 路径 |
| `strict` | ❌ | boolean | 默认 true，提升 hard-rule 违规为 error |

## 执行
调用底层 `scripts/validate_pptx.py`，等价命令行：
```bash
python3 scripts/validate_pptx.py <pptx> --manifest <manifest> --visual-qa <visual_qa> --strict
```

## 输出
返回 JSON，`detail` 含 `error_count/errors/warnings/summary`，列出每个失败检查码及位置。

## 门控规则
- **通过条件**：`errors` 为空（strict 模式下，所有 strict-failure warnings 已提升为 errors）。
- 非 strict 模式仅校验 always-error 检查码；本模块默认 strict。

## 复用的基础脚本
`scripts/validate_pptx.py`（116 检查码全集）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-strict` |
| MCP | `cyberppt_validate_strict` |