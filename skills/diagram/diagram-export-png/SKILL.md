# 图表 PNG 导出 (CAP-DG-006)

## 定位
导出图表为 PNG（Playwright 2x 渲染）。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_export_diagram_png
```

## 输出
返回 `detail.format="png"` + `detail.renderer="playwright-2x"` + `detail.plan_ready`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-export-png` |
| MCP | `cyberppt_export_diagram_png` |