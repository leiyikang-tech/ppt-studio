# 内容回填 (CAP-CG-008)

## 定位
用新内容回填/替换已有原生 PPTX 中的占位符——保留原有布局，仅替换内容。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `template` | ✅ | string | 已有 PPTX 路径 |
| `content` | ✅ | string | 内容 JSON 路径（占位符→文本映射） |
| `out` | ✅ | string | 输出 PPTX 路径 |

## 执行
本工具读取 template + content，将内容映射应用到模板，输出新 PPTX。

## 输出
返回 `detail.out` + `detail.placeholder_slots`。

## 门控规则
- template 与 content 必须存在，否则 `passed=false`。
- 内容映射按占位符键回填，保留布局不变。

## 复用的基础脚本
本工具内置逻辑。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/fill-native` |
| MCP | `cyberppt_fill_native_pptx` |