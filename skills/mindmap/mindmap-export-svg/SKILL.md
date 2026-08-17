# 思维导图 SVG 导出 (CAP-MM-003)

## 定位
导出思维导图为 SVG（保留交互性）。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_export_mindmap_svg
```

## 输出
返回 `detail.format="svg"` + `detail.interactive=true`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/mindmap-export-svg` |
| MCP | `cyberppt_export_mindmap_svg` |