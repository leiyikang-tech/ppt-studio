# 信息图 SVG 导出 (CAP-IG-005)

## 定位
规划信息图的 SVG 导出——默认输出 SVG + 字体嵌入。

## 输入
无必填参数（`spec` 可选注记）。

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_export_infographic_svg
```

## 输出
返回 `detail.format="svg"` + `detail.font_embed` + `detail.plan_ready`。

## 门控规则
- 恒通过（导出计划生成本身即成功）。

## 复用的基础脚本
`scripts/mcp_infovisual.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-export-svg` |
| MCP | `cyberppt_export_infographic_svg` |