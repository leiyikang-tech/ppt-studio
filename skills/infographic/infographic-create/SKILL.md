# 信息图生成 (CAP-IG-003)

## 定位
从模板 + 数据构建信息图规格（antv.infographic.spec 模式），产出原生可编辑结构。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `data` | ✅ | array | 数据项 |
| `template` | — | string | 模板名（默认 list） |
| `title` | — | string | 标题 |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_create_infographic --args '{"data":[1,2,3],"template":"compare"}'
```

## 输出
返回 `detail.template` + `detail.items` + `detail.editable`。

## 门控规则
- data 必须非空，否则 `passed=false`。
- 产出为可编辑规格（`editable=true`），非静态图片。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-create` |
| MCP | `cyberppt_create_infographic` |