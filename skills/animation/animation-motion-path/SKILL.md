# Motion Path 生成 (CAP-AN-003)

## 定位
生成动画 motion path——line / arc / zigzag / freeform。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `kind` | ✅ | string | line / arc / zigzag / freeform |
| `points` | 条件 | array | freeform 需要采样点列表 |

## 执行
```bash
python3 scripts/mcp_motion.py call --tool cyberppt_create_motion_path --args '{"kind":"line"}'
python3 scripts/mcp_motion.py call --tool cyberppt_create_motion_path --args '{"kind":"freeform","points":[0,1,2,...,19]}'
```

## 输出
返回 `detail.kind` + `detail.sample_points` + `detail.trace_gate_min`。

## 门控规则
- kind 必填；freeform 必须提供 points，否则 `passed=false`。
- 核心曲线追踪门：freeform motion path 至少 16 采样点（CyberPPT 曲线追踪门规范）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/animation-motion-path` |
| MCP | `cyberppt_create_motion_path` |