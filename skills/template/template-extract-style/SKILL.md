# 风格模板提取 (CAP-TM-002)

## 定位
从现有 PPTX 提取风格模板为可复用 JSON，捕获版式/视觉风格供统一应用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 源 PPTX 路径 |
| `out` | ✅ | string | 风格模板 JSON 输出路径 |

## 执行
调用底层提取逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_extract_style_template --args '{"pptx":"<t.pptx>","out":"<style.json>"}'
```

## 输出
返回 `detail.out` + `detail.kind="style"`，写出 style 模板 JSON。

## 门控规则
- pptx 必须存在且是有效 ZIP 包（PK 头），否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_interface.py`（_extract_template）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/template-extract-style` |
| MCP | `cyberppt_extract_style_template` |