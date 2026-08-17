# D2 渲染 (CAP-DG-011)

## 定位
把 D2 图形编程语言源码经 **d2 二进制** 渲染为真实 SVG（dagre 布局）。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `src` | ✅ | string | D2 源码 |
| `output` | ✅ | string | 输出 SVG/PNG 路径 |

## 前置配置
- `d2` 二进制（`curl -fsSL https://d2lang.com/install.sh | sh`）

## 执行
```bash
python3 scripts/mcp_diagram.py call --tool cyberppt_render_d2 --args '{"src":"direction: right\na -> b -> c","output":"/tmp/d2.svg"}'
```

## 输出
`detail.real_svg=true` + `output`（真实 SVG）。缺 d2 → `needs_engine` + 下载提示。

## 门控规则
- src / output 非空；d2 不可用 → 诚实 `needs_engine`。
- Kroki 不再是渲染后端。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/diagram-d2` |
| MCP | `cyberppt_render_d2` |