# 能力注册表查询 (CAP-IF-007)

## 定位
查询能力全集注册表——按能力 ID（如 CAP-CG-001）或关键词（如 quality）检索能力定义，定位其 domain 与实现状态。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `id` | — | string | 能力 ID（与 keyword 二选一） |
| `keyword` | — | string | 关键词（与 id 二选一） |

## 执行
调用底层查询逻辑，等价命令行：
```bash
python3 scripts/mcp_interface.py call --tool cyberppt_query_capability --args '{"keyword":"quality"}'
```

## 输出
返回 `detail.matches[]`（含 id + domain + status）。

## 门控规则
- 必须提供 id 或 keyword（至少一个），否则 `passed=false`。
- 无匹配 → `passed=false`。

## 复用的基础脚本
`scripts/mcp_interface.py`（CATALOG 常量）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/capability-query` |
| MCP | `cyberppt_query_capability` |