# 双硬门验证 (CAP-QG-001)

## 定位
校验 PPTX 是否**同时**通过可编辑性门 AND 视觉保真门——两个子门独立判定，任何一个失败则整页阻断交付。质量门控驱动的原生 PPTX 生成，双硬门是唯一主线。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 待验证 PPTX 路径 |
| `manifest` | ❌ | string | stage-3 slide_manifest.json 路径 |
| `visual_qa` | ❌ | string | stage-3 visual_qa_gate.json 路径 |

## 执行
调用底层 `scripts/validate_pptx.py`，等价命令行：
```bash
python3 scripts/validate_pptx.py <pptx> --manifest <manifest> --visual-qa <visual_qa> --strict
```

## 输出
返回 JSON（`cyberppt.quality_gate.v1`）：
```json
{
  "schema": "cyberppt.quality_gate.v1",
  "capability": "CAP-QG-001",
  "passed": true,
  "detail": {
    "editability_passed": true,
    "visual_fidelity_passed": true,
    "error_count": 0,
    "warnings": [],
    "summary": { "slide_count": 1, "native_text_shapes": 1, ... }
  }
}
```

## 门控规则
- **通过条件**：`editability_passed == true` AND `visual_fidelity_passed == true`。
- **可编辑性门**：报告 `errors` 中非 `VISUAL*` 开头检查码全部为 0。
- **视觉保真门**：报告 `errors` 中 `VISUAL*` 开头检查码全部为 0。
- 两个子门独立判定，**不可互相替代**——这是双硬门的核心语义。

## 复用的基础脚本
`scripts/validate_pptx.py`（116 检查码；strict 模式将 strict-failure warnings 提升为 errors）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/validate-dual-gate` |
| MCP | `cyberppt_validate_dual_gate` |