# 海报→PPTX 单页 (CAP-PS-005)

## 定位
规划海报→PPTX 单页转换——原生文本，保证可编辑（非扁平化图片）。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_poster_to_slide
```

## 输出
返回 `detail.target="pptx-single-slide"` + `detail.native_text` + `detail.platform="cyberppt"`。

## 门控规则
- 恒通过；`native_text=true` 确保可编辑。

## 复用的基础脚本
`scripts/mcp_media.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/poster-to-slide` |
| MCP | `cyberppt_poster_to_slide` |