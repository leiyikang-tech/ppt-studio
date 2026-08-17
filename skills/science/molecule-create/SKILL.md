# 分子结构图生成 (CAP-SC-006)

## 定位
**SMILES → 2D 分子结构 SVG**。stdlib 解析（不依赖 RDKit），对常见有机分子输出真实矢量结构图。RDKit 已装时优先使用，否则本地轻量渲染。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `smiles` | ✅ | string | SMILES 字符串 |
| `output` | — | string | 输出 SVG 路径（提供则产出真实文件） |

## 执行
```bash
python3 scripts/mcp_infovisual.py call --tool cyberppt_create_molecule --args '{"smiles":"CCO","output":"/tmp/etoh.svg"}'
```

## 输出
`detail.svg`（真实 SVG 结构图）+ `smiles` + `atoms`。提供 output → 写文件 + `real_svg=true`。

## 门控规则
- smiles 必填；空或未解析出原子 → `passed=false`。
- 支持有机子集：脂肪链（CCO）、分支（CC(=O)C）、芳香环（c1ccccc1）、常见双原子符号（br/cl/si）。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/molecule-create` |
| MCP | `cyberppt_create_molecule` |