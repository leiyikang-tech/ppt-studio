# 模板学习 (CAP-TM-005)

## 定位
从现有 PPTX 学习整套模板——同时提取 brand/style/layout/deck 四类模板到模板库，供后续复用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `pptx` | ✅ | string | 源 PPTX 路径 |
| `template_dir` | ✅ | string | 模板库存放目录 |

## 执行
调用底层学习逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_learn_template --args '{"pptx":"<t.pptx>","template_dir":"<templates/"}'
```

## 输出
返回 `detail.learned[]`（4 个 JSON 路径：brand/style/layout/deck）。

## 门控规则
- pptx 必须存在，template_dir 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_interface.py`（_extract_template）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/template-learn` |
| MCP | `cyberppt_learn_template` |