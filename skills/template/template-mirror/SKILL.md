# Mirror 编译器 (CAP-TM-008)

## 定位
把已学习的模板目录（`learn_template` 产出的 brand/style/layout/deck JSON）**编译为单一自包含 mirror bundle**，供后续应用到新 deck。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `template_dir` | ✅ | string | 含已学习模板 JSON 的目录（须存在） |
| `output` | ✅ | string | compile 后的 mirror bundle JSON 路径 |

## 执行
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_mirror_template --args '{"template_dir":"/tmp/tplib","output":"/tmp/mirror.json"}'
```

## 输出
`detail.mirror`（bundle 路径）+ `components`（打包的模板 kinds）+ `component_count`。

## 门控规则
- template_dir 须存在且含 ≥1 个 `<kind>.json`，否则 `passed=false`。
- 输出 `{schema: cyberppt.template_mirror.v1, compiled_at, components}` 单文件。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/template-mirror` |
| MCP | `cyberppt_mirror_template` |