# 原生动画效果目录 (CAP-AN-001)

## 定位
查询 203 个原生 PowerPoint 动画效果目录（entrance 53 + emphasis 33 + motion_paths 64 + exit 53）+ 30 个兼容别名；验证单个动画的 OOXML 合法性。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `effect_id` | ✅(校验) | string | 效果 ID，如 `entrance.fade` |
| `xml_template` | ✅(校验) | string | OOXML 模板 |

## 执行
```bash
# 查询目录
python3 scripts/mcp_motion.py call --tool cyberppt_apply_animation

# 校验单个效果
python3 scripts/mcp_motion.py call --tool cyberppt_validate_effect --args '{"effect_id":"entrance.fade","xml_template":"<p:cTn/>"}'
```

## 输出
查询返回 `detail.catalog`（203 效果分 4 类）；校验返回 `detail.ooxml_compliant` + `detail.powerpoint_compatible`。

## 门控规则
- effect_id 必填且属于已注册效果（兼容别名自动解析），否则 `passed=false`。
- 数据同源于 `能力全集.md` CAP-AN-001 + `模块设计与验证.md` EffectCatalog。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/animation-apply` |
| MCP | `cyberppt_apply_animation` / `cyberppt_validate_effect` |