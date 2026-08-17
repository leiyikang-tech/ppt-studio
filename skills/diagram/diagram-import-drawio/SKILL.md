# draw.io 导入重绘 (CAP-DG-003)

## 定位
导入 draw.io 图并**重绘**（非转换）为编辑级图表，保留结构、提升视觉质量。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `upload` | ✅ | string | draw.io 源 |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_import_drawio_diagram --args '{"upload":"diag.drawio"}'
```

## 输出
返回 `detail.upload` + `detail.mode="redraw-not-convert"`。

## 门控规则
- upload 必填，否则 `passed=false`。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-import-drawio` |
| MCP | `cyberppt_import_drawio_diagram` |