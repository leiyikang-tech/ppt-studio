# PptxGenJS 原生生成 (CAP-CG-004)

## 定位
验证 PPTX 由原生（非图片）管线生成——检查产物包含可编辑的原生 slide XML，证明可用 PptxGenJS/pptx-generator 编辑而非图片化。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 待验证 PPTX 路径 |

## 执行
本工具内置校验：解压 PPTX，确认存在 `slides/slide1.xml` 等原生 slide 部件。

## 输出
返回 `detail.native_slide_found` + `passed`。

## 门控规则
- **通过条件**：PPTX 含原生 slide XML（可编辑）。
- 缺文件 → `passed=false`；无原生 slide → `passed=false`。
- 与 `MANIFEST_PYTHON_PPTX_FORBIDDEN`（禁 python-pptx）配合，确保产物可编辑。

## 复用的基础脚本
本工具内置逻辑。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/generate-native` |
| MCP | `cyberppt_generate_native` |