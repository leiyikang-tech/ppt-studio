# 信息图 PNG 导出 (CAP-IG-006)

## 定位
规划信息图的 PNG 导出——通过 Playwright 2x 渲染。

## 输入
无必填参数（`spec` 可选注记）。

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_export_infographic_png
```

## 输出
返回 `detail.format="png"` + `detail.renderer="playwright-2x"` + `detail.plan_ready`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-export-png` |
| MCP | `cyberppt_export_infographic_png` |