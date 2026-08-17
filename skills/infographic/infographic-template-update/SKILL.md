# 信息图模板更新 (CAP-IG-010)

## 定位
管理信息图自定义模板库——在磁盘 JSON 模板库注册/更新模板，供后续 `infographic_create` 复用。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `name` | ✅ | string | 模板名 |
| `template` | ✅ | object | 模板定义 JSON（layout/accent/结构等） |
| `library` | — | string | 模板库目录（缺省 `./infographic_templates`） |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_update_infographic_template --args '{"name":"Q3 Report","template":{"layout":"list","accent":"#123456"},"library":"/tmp/ig_tpl"}'
```

## 输出
`detail.library` + `template_file`（写入的 JSON 路径）+ `name`。模板名自动规范化为 kebab-case 文件名。

## 门控规则
- name / template(对象) 必填，否则 `passed=false`。
- 写入 `{name, updated, template}` 结构到 `<library>/<slug>.json`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/infographic-template-update` |
| MCP | `cyberppt_update_infographic_template` |