# 云架构图 (CAP-DG-013)

## 定位
创建云架构图（diagrams 引擎）——支持 aws / gcp / azure 等云服务商。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `provider` | — | string | 云服务商（默认 aws） |

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_create_cloud_diagram --args '{"provider":"gcp"}'
```

## 输出
返回 `detail.provider` + `detail.engine="diagrams"`。

## 门控规则
- 恒通过。

## 复用的基础脚本
`scripts/mcp_diagram.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-cloud` |
| MCP | `cyberppt_create_cloud_diagram` |