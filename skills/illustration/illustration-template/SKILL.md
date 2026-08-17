# 插图模板库 (CAP-IL-003)

## 定位
列出可复用的插图模板（bananahub 可复用模板）。

## 输入
无必填参数。

## 执行
```bash
python3 scripts/mcp_media.py call --tool cyberppt_list_illustration_templates
```

## 输出
返回 `detail.templates[]` + `detail.count`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_media.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/illustration-template` |
| MCP | `cyberppt_list_illustration_templates` |