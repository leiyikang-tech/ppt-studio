# Manifest 生成 (CAP-IF-004)

## 定位
从 outline 生成 slide_manifest（单页模式 + 每页 generation_engine 声明），作为重建阶段的机器可读契约。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `outline` | ✅ | string | outline JSON 路径（含 slides 数组） |
| `out` | ✅ | string | manifest 输出路径 |

## 执行
调用底层生成逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_generate_manifest --args '{"outline":"<o.json>","out":"<m.json>"}'
```

## 输出
返回 `detail.out` + `detail.slide_count`，并写出 manifest 文件。

## 门控规则
- outline 必须含非空 slides 数组，否则 `passed=false`。
- `page_execution.mode` 恒为 `single_page`（强制逐页审批）。

## 复用的基础脚本
`scripts/mcp_interface.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/manifest-generate` |
| MCP | `cyberppt_generate_manifest` |