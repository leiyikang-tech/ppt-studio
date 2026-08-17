# DrawIO 可编辑图表 (CAP-DG-012)

## 定位
创建可编辑 DrawIO 图表。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_create_drawio_diagram
```

## 输出
返回 `detail.editable=true` + `detail.engine="drawio"`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-drawio` |
| MCP | `cyberppt_create_drawio_diagram` |