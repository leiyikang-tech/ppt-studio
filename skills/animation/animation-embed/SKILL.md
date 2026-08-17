# 动画→PPTX 嵌入 (CAP-AN-007)

## 定位
规划动画→PPTX 嵌入；原生 OOXML 保证可编辑。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_embed_animation
```

## 输出
返回 `detail.platform="pptx"` + `detail.native_ooxml=true` + `detail.editable=true`。

## 门控规则
- 恒通过。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/animation-embed` |
| MCP | `cyberppt_embed_animation` |