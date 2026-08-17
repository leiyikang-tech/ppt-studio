# 图表品牌定制 (CAP-DG-002)

## 定位
把品牌调色板 + 语义角色映射应用到图表（primary/secondary/accent/bg/text 5 角色）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `palette` | ✅ | array[string] | 品牌调色板（非空） |
| `style_id` | — | string | 风格 ID |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_brand_diagram --args '{"palette":["#111","#222"]}'
```

## 输出
返回 `detail.palette_size` + `detail.style_id` + `detail.roles_mapped`。

## 门控规则
- palette 非空，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-brand` |
| MCP | `cyberppt_brand_diagram` |