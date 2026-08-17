# 视觉 QA 门控 (CAP-QG-008)

## 定位
视觉保真硬门——基于 visual_qa_gate.json 的 13 个布尔字段做校验，每个 true 字段必须绑定到已存在证据文件路径，禁止自声明；需与 manifest 同跑 strict 全量校验。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 待验证 PPTX 路径 |
| `visual_qa` | ✅ | string | visual_qa_gate.json 路径（必填） |
| `manifest` | ❌ | string | slide_manifest.json 路径 |

## 执行
调用底层 `scripts/validate_pptx.py`，强制传入 visual_qa，等价命令行：
```bash
python3 scripts/validate_pptx.py <pptx> --visual-qa <visual_qa> --manifest <manifest> --strict
```

## 输出
返回 JSON，`detail.report` 含完整验证报告，`detail.error_count` 为错误数。

## 门控规则
- **通过条件**：`errors` 为空。
- visual_qa_gate.json 必须存在，否则 `passed=false`。
- manifest 要求 visual QA 但未提供 → 触发 `VISUAL_QA_NOT_PROVIDED`。
- 每个 true Visual QA 字段必须绑定到已存在文件路径（evidence binding），禁止 self-declaration。

## 复用的基础脚本
`scripts/validate_pptx.py`（`validate_visual_qa` 检查逻辑）

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-visual-qa` |
| MCP | `cyberppt_validate_visual_qa` |