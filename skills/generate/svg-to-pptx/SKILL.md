# SVG→DrawingML 编译 (CAP-CG-001)

## 定位
将 SVG 矢量内容编译为 OOXML DrawingML 原生自由几何（`<a:custGeom>`）——产物是 PowerPoint 原生可编辑形状，而非图片。覆盖 M/L/C/S/Q/T/A/Z 全路径命令 + 渐变 + 文本 + 仿射坐标变换。

## 输入
| 参数 | 必填 | 类型 | 说明 |
|------|------|------|------|
| `svg` | ✅ | string | SVG 内容字符串（含 `<path d="...">`） |
| `canvas` | ❌ | object | canvas 规格 `{width_in, height_in, svg_viewbox_px}` |
| `out` | ❌ | string | 可选：输出 PPTX 路径——把编译出的几何内嵌为可编辑原生自由形状（FREEFORM）幻灯片 |
| `title` | ❌ | string | 建整份 deck 时的幻灯片标题 |

## 执行
调用底层 `scripts/svg_drawingml_bridge.py` 的 `compile_path(d)`；传入 `out` 时经 `_slide_from_geometry` + `_build_package` 产出完整可打开 PPTX（原生 FREEFORM 形状）：
```bash
python3 scripts/svg_drawingml_bridge.py --svg <file.svg> --canvas '{"width_in":13.333,"height_in":7.5}' --out <custGeom.xml>
python3 scripts/mcp_generation.py call --tool cyberppt_compile_svg_to_pptx --args '{"svg":"<svg><path d='\"'\"'M10,10 L100,10 L100,100 Z'\"'\"'/></svg>","out":"<deck.pptx>","title":"triangle"}'
```

## 输出
返回 JSON：
```json
{
  "schema": "cyberppt.generation.v1",
  "capability": "CAP-CG-001",
  "passed": true,
  "detail": {
    "drawingml": "<a:custGeom ...>...</a:custGeom>",
    "unsupported_commands": [],
    "has_cust_geom": true
  }
}
```

## 门控规则
- **通过条件**：SVG 含可解析的 `<path d="...">` 且 `unsupported_commands` 为空。
- SVG 为空 / 无 path → `passed=false`。
- 路径命令覆盖 M/L/H/V/C/S/Q/T/A/Z；Q→C 三次转换、A→Cubic 弧线转换（SVG F.6.5）、弧线拆 <=90° 分段。
- 产物形状为原生 `FREEFORM`（`<a:custGeom>`），非图片；PowerPoint 可直接选中/编辑。
- 建 deck 时嵌入 `_build_package` 完整 OOXML 骨架（theme/master/layout/rels 链），可打开无修复提示。

## 复用的基础脚本
`scripts/svg_drawingml_bridge.py`。

## 双形态
| 形态 | 标识 |
|------|------|
| Skill | `cyber-ppt/svg-to-pptx` |
| MCP | `cyberppt_compile_svg_to_pptx` |