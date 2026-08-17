# LaTeX→OMML 公式 (CAP-CG-005)

## 定位
将 LaTeX 数学表达式编译为原生 OMML（Office Math Markup Language）——产物是 PowerPoint 原生可编辑公式，非图片。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `latex` | ✅ | string | LaTeX 数学表达式 |

## 执行
本工具内置 OMML 发射逻辑，识别上标（`x^2` / `10^{n}`）等结构并映射为 `<m:sSup>`。

## 输出
返回 `detail.omml`（`<m:oMath>` XML）+ `detail.latex`。

## 门控规则
- **通过条件**：latex 非空且已生成 `m:oMath`。
- 空表达式 → `passed=false`。

## 复用的基础脚本
本工具内置逻辑（v1 支持基础上标结构；完整公式集依赖 PPT Master 的 LaTeX→OMML 编译器）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/formula-compile` |
| MCP | `cyberppt_compile_formula` |