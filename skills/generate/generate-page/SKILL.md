# 逐页生成与审批 (CAP-CG-003)

## 定位
单页模式逐页生成 PPTX——每次只生成指定的一页，须经用户审批后才进入下一页。禁止批量化一次性生成。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `outline` | ✅ | string | outline manifest JSON 路径 |
| `page` | ✅ | integer | 要生成的页号 |
| `pptx` | ✅ | string | 输出 PPTX 路径（单页） |

## 执行
调用底层生成管线，等价命令行：
```bash
python3 scripts/mcp_generation.py call --tool cyberppt_generate_page --args '{"outline":"<o.json>","page":2,"pptx":"<p.pptx>"}'
```

## 输出
生成单页 PPTX。返回 `detail.out` + `detail.page` + `detail.single_page=true`。

## 门控规则
- 每页独立审批：page_execution.mode=single_page（CAP-QG-010 校验）。
- outline 中必须存在指定 page，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_generation.py`（`_tool_generate_page`）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/generate-page` |
| MCP | `cyberppt_generate_page` |