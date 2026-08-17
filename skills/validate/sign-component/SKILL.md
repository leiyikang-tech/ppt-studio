# SHA256 组件签名 (CAP-QG-004)

## 定位
在 PPTX 重建阶段锁定已批准的蓝图结构——对蓝图 PNG + 冻结内容锁 + 组件标注生成 `blueprint_component_signature` JSON，锁定每个必保留组件的类型与子组件，防止重建时结构漂移。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `blueprint` | ✅ | string | 已批准的蓝图 PNG 路径 |
| `content_lock` | ✅ | string | 冻结的 slide_content_lock JSON 路径 |
| `components` | ✅ | string | 组件标注 JSON 路径（含非空 components 数组） |
| `slide` | ✅ | integer | 页号 |
| `out` | ✅ | string | 输出组件签名 JSON 路径 |

## 执行
调用底层 `scripts/build_component_signature.py`，等价命令行：
```bash
python3 scripts/build_component_signature.py --blueprint <bp> --content-lock <lock> --components <comp> --slide <n> --out <out>
```

## 输出
生成 `cyberppt.blueprint_component_signature.v1` JSON，含 `slide/locked/blueprint_sha256/content_lock_sha256/components`。

## 门控规则
- `components` 数组**必须非空**，每元素必含 `id/type/priority/required_subcomponents` 且 `must_preserve_type == true`，否则 `locked=false`。
- 每个组件要求 `blueprint_sha256` 与 `content_lock_sha256` 锁定，任何变更导致签名不匹配 → 阻断。

## 复用的基础脚本
`scripts/build_component_signature.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/sign-component` |
| MCP | `cyberppt_sign_component` |