# SHA256 内容锁定 (CAP-QG-003)

## 定位
在蓝图阶段锁定 Phase 1 内容——对已确认的 outline/evidence 生成 `slide_content_lock` JSON，含源文件 SHA256，防止后续阶段内容被改动而不被发现。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `outline` | ✅ | string | 已确认的 stage-1 outline/evidence JSON 路径（**必须含 slides 数组**） |
| `slide` | ✅ | integer | 要锁定的页号 |
| `out` | ✅ | string | 输出 content lock JSON 路径 |

## 执行
调用底层 `scripts/build_content_lock.py`，等价命令行：
```bash
python3 scripts/build_content_lock.py --outline <outline> --slide <slide> --out <out>
```

## 输出
生成 `cyberppt.slide_content_lock.v1` JSON，含 `slide/source_outline_sha256/locked/missing_fields` + 各内容字段。返回 MCP report，`detail.lock_slide` + `detail.hash_fields`。

## 门控规则
- outline 必须是含 `slides` 数组的 manifest（每页含 `slide` 编号），否则拒绝。
- 生成 `source_outline_sha256`；后续 verify 时源文件哈希不一致 → 内容锁失效 → 阻断。

## 复用的基础脚本
`scripts/build_content_lock.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/lock-content` |
| MCP | `cyberppt_lock_content` |