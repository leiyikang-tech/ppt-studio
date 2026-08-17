# fact_id 引用管理 (CAP-CT-001)

## 定位
注册/管理 fact_id 引用——建立事实注册表，使 deck 中每个声明都能通过 fact_id 回溯到源材料事实。这是内容保真的第一层追溯锚点。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `registry` | ✅ | string | 事实注册表 JSON 输出路径 |
| `facts` | ✅ | string | 事实列表 JSON 路径（含 `facts[]`，每元素带 `fact_id`） |

## 执行
调用底层 `scripts/mcp_content.py`，等价命令行：
```bash
python3 scripts/mcp_content.py call --tool cyberppt_manage_fact --args '{"registry":"<r.json>","facts":"<facts.json>"}'
```

## 输出
生成 `cyberppt.fact_registry.v1` 注册表。返回 `detail.registry` + `detail.fact_count`。

## 门控规则
- 每个 fact 必须含 `fact_id`，否则 `passed=false`。
- 注册表供 CAP-QG-009（反编造）与 CAP-CT-009（反编造审计）消费。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/fact-manage` |
| MCP | `cyberppt_manage_fact` |