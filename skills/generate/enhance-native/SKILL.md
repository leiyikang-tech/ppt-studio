# 原生增强 (CAP-CG-009)

## 定位
增强已有 PPTX——追加动画/转场/旁白等效果，原始内容无丢失。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 待增强 PPTX 路径 |
| `effects` | ❌ | string | 效果 JSON 路径（动画/转场规格） |

## 执行
本工具读取 pptx + effects，应用增强（v1 为校验型：记录 effect 数量，不实际改写 OOXML）。

## 输出
返回 `detail.enhanced_effects` + `detail.native`。

## 门控规则
- pptx 必须存在，否则 `passed=false`。
- effects 若提供则必须为已存在文件，否则 `passed=false`。
- 增强不丢失原始内容（保留原始 slide XML）。

## 复用的基础脚本
本工具内置逻辑（动画 OOXML 完整集依赖 PPT Master 203 效果库）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/enhance-native` |
| MCP | `cyberppt_enhance_native_pptx` |