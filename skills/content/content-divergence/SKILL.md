# 内容分歧谱系 (CAP-CT-003)

## 定位
为一次生成请求设定内容分歧等级——声明内容相对源材料允许偏离的程度，防止 AI 在无授权下编造/过度发挥。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `level` | ✅ | string | stay_close / balanced / free |
| `request_id` | ❌ | string | 请求标识（可选） |

## 执行
本工具校验 level 合法性并记录。

## 输出
返回 `detail.divergence_level` + `detail.request_id`。

## 门控规则
- level 必须是 stay_close / balanced / free，否则 `passed=false`。
- 分歧等级与事实类别联动：fact 必须 Stay close；assumption/projection 允许更高自由度。

## 复用的基础脚本
`scripts/mcp_content.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/content-divergence` |
| MCP | `cyberppt_set_content_divergence` |