# 图片转 PPTX (CAP-CG-012)

## 定位
准备/校验图片以嵌入 PPTX 幻灯片（作为 picture 资产）——检查图片格式是否受支持。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `image` | ✅ | string | 图片路径 |

## 执行
本工具内置校验：检查图片扩展名是否属于受支持集合。

## 输出
返回 `detail.ext` + `detail.accepted` + `detail.size_bytes`。

## 门控规则
- **通过条件**：扩展名属于 {png, jpg, jpeg, gif, svg, webp}。
- 不支持格式（如 pdf）→ `passed=false`。

## 复用的基础脚本
本工具内置逻辑。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/image-to-pptx` |
| MCP | `cyberppt_image_to_pptx` |