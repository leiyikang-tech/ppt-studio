#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a PptxGenJS spec.json that applies the JA Solar (晶澳科技) brand
template visual system to the high-density CyberPPT capability infographic.

Brand system extracted from `晶澳科技品牌PPT模版 - 最简版.pptx`:
  - deep navy  #050052 (header band / cover / spine / accents)
  - bright blue #00009B (secondary accent / section labels)
  - content bg #F2F4F7 (never pure white)
  - body text #333333, secondary #666666
  - white text on navy bands
Recreated as NATIVE editable shapes via PptxGenJS (0 PICTURE) — honoring
CyberPPT's engine mandate and the editability principle.

Contents (2 slides):
  1) Cover  — split navy/white panel + cyan arc motif + white title
  2) Dense  — JA Solar content-page header band (navy) + high-density
              3-column capability infographic on light-gray canvas.
"""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1
           else Path(__file__).resolve().parent.parent / "docs" / "ja_solar_spec.json")

# ---- JA Solar brand palette ----
NAVY = "#050052"
BLUE = "#00009B"
INK = "#333333"
GRAY = "#666666"
LINE = "#D0D5DD"
BG = "#F2F4F7"
WHITE = "#FFFFFF"

# =====================================================================
# SLIDE 1 — COVER (JA Solar split navy/white + cyan arc)
# =====================================================================
cover = {"slides": [], "backgrounds": [], "texts": [], "shapes": [],
         "tables": [], "charts": []}
spec = {"slides": [cover]}

# left navy panel (0-7.3in full height), right white panel
cover["shapes"].append({"type": "rect", "x": 0, "y": 0, "w": 7.3, "h": 7.5,
                        "fill": NAVY, "z": 1})
cover["shapes"].append({"type": "rect", "x": 7.3, "y": 0, "w": 6.03, "h": 7.5,
                        "fill": WHITE, "line": WHITE, "z": 1})

# cyan arc motif on navy panel — thin bright-blue freeform (brand signature sweep)
cover["geometry"] = [{"x": 4.30, "y": 1.2, "w": 3.2, "h": 5.4,
                      "points": [{"x": 0.05, "y": 0.90, "moveTo": True},
                                 {"curve": {"type": "quadratic",
                                            "pt1": {"x": 0.30, "y": 0.35},
                                            "pt2": {"x": 0.85, "y": 0.28}}},
                                 {"curve": {"type": "quadratic",
                                            "pt1": {"x": 0.62, "y": 0.70},
                                            "pt2": {"x": 0.10, "y": 0.90}}},
                                 {"x": 0.05, "y": 0.90}],
                      "line": "#2E7BC6", "lineWidth": 2.5}]

cover["texts"].append({"x": 0.55, "y": 0.55, "w": 3.2, "h": 0.4,
                       "text": "JA SOLAR", "fontSize": 14, "color": WHITE,
                       "bold": True, "align": "left", "z": 15, "valign": "top",
                       "fontFace": "Arial"})
cover["texts"].append({"x": 0.60, "y": 2.35, "w": 6.4, "h": 1.5,
                       "text": "CyberPPT\n能力全景", "fontSize": 40,
                       "color": WHITE, "bold": True, "align": "left",
                       "z": 15, "valign": "top", "breakLine": True,
                       "fontFace": "Microsoft YaHei"})
cover["texts"].append({"x": 0.62, "y": 4.30, "w": 6.2, "h": 0.5,
                       "text": "从质量门控到专精制图  132 项能力全 REAL",
                       "fontSize": 15, "color": "#9DB8E6", "align": "left",
                       "z": 15, "valign": "top", "fontFace": "Microsoft YaHei"})
cover["texts"].append({"x": 0.62, "y": 4.90, "w": 6.2, "h": 0.4,
                       "text": "可编辑 · 高密度 · 不造假",
                       "fontSize": 12, "color": "#7E98C9", "align": "left",
                       "z": 15, "valign": "top", "fontFace": "Microsoft YaHei"})
cover["texts"].append({"x": 0.62, "y": 6.80, "w": 4.5, "h": 0.35,
                       "text": "2026-08", "fontSize": 10, "color": "#9DB8E6",
                       "align": "left", "z": 15, "valign": "top",
                       "fontFace": "Arial"})
# right white panel caption box
cover["texts"].append({"x": 7.70, "y": 5.55, "w": 4.6, "h": 1.3,
                       "text": "咨询级信息密度 · 138 项原生可编辑对象\n零位图 PICTURE · 475 测试门禁全绿",
                       "fontSize": 13, "color": INK, "align": "left",
                       "z": 15, "valign": "top", "breakLine": True,
                       "fontFace": "Microsoft YaHei"})


# =====================================================================
# SLIDE 2 — HIGH-DENSITY CONTENT with JA SOLAR header band
# =====================================================================
content = {"slides": [], "backgrounds": [], "texts": [], "shapes": [],
           "tables": [], "charts": [], "geometry": []}
# render-geometry gate (CAP-QG-017) annotations: real column x-ranges + footer band top
content["columns"] = [{"name": "col1", "x": 0.50, "w": 4.00},
                      {"name": "col2", "x": 4.66, "w": 4.00},
                      {"name": "col3", "x": 8.82, "w": 4.00}]
content["footer_top_in"] = 6.50
spec["slides"].append(content)
S = lambda x, y, w, h, fill, line=None, z=10: content["shapes"].append(
    {"type": "rect", "x": round(x, 3), "y": round(y, 3),
     "w": round(w, 3), "h": round(h, 3), "fill": fill,
     **({"line": line} if line else {}), "z": z})
T = lambda x, y, w, h, text, sz, color, bold=False, align="left", z=5, font=None: content["texts"].append(
    {"x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "h": round(h, 3),
     "text": text, "fontSize": sz, "color": color, "bold": bold,
     "align": align, "z": z, "valign": "top", "fontFace": font})


def doughnut(x, y, w, h, labels, values, colors, hole=62):
    content["charts"].append({
        "type": "doughnut", "x": round(x, 3), "y": round(y, 3),
        "w": round(w, 3), "h": round(h, 3),
        "series": [{"name": "层级", "labels": labels, "values": values}],
        "colors": colors, "showValue": False, "showTitle": False,
        "holeSize": hole, "legendPos": "n"})


def table(x, y, w, headers, rows, colW, rowH=0.26):
    content["tables"].append({
        "x": round(x, 3), "y": round(y, 3), "w": round(w, 3),
        "headers": headers, "rows": rows, "colW": colW,
        "borderColor": LINE, "fill": BG, "rowH": rowH})

# ---- content-page background: light gray ----
S(0, 0, 13.333, 7.5, BG, z=1)

# ---- JA SOLAR NAVY HEADER BAND (0 - 1.13") ----
S(0, 0, 13.333, 1.13, NAVY, z=2)                    # navy strip
# bright blue bottom rule
S(0, 1.13, 13.333, 0.05, "#3B82F6", z=2)
# section breadcrumb (top-left, white)
T(0.50, 0.16, 8.0, 0.28, "01 · 能力全景  CAPABILITIES", 11, "#9DB8E6", False, "left", 15, "Arial")
# page title (white bold)
T(0.50, 0.44, 10.5, 0.55, "CyberPPT 131 项能力 · 咨询级高密度一页", 26, WHITE, True, "left", 15, "Microsoft YaHei")
# page number (top-right, white)
T(12.20, 0.30, 0.9, 0.35, "02", 11, WHITE, True, "right", 15, "Arial")

# ---- BODY content region: y 1.5 - 6.95 ----
cols = [
    (0.50, 4.00),   # col1 [x,w]
    (4.66, 4.00),   # col2
    (8.82, 4.00),   # col3
]
RED = "#C62828"      # keep a data-viz accent that reads on navy palette

# ---- COLUMN 1: 能力基座 (KPI + horizontal bars) ----
x1, w1 = cols[0]
T(x1, 1.62, w1, 0.24, "能力基座", 11, BLUE, True)
T(x1, 1.90, 1.1, 0.5, "131", 30, NAVY, True)
T(x1 + 1.15, 1.98, w1 - 1.2, 0.20, "注册 MCP 工具", 9, GRAY)
T(x1 + 1.15, 2.20, w1 - 1.2, 0.20, "全 REAL · 零 STUB", 8.5, GRAY)
S(x1, 2.55, w1, 0.012, "#4A90E2", z=3)   # accent divider
T(x1, 2.66, w1, 0.18, "引擎 REAL 占比（按服务端）", 9.5, INK, True)
# REAL per-server tool counts (11 MCP servers, from 实现状态矩阵)
bar_rows = [
    ("质量门控 QG", 16), ("核心生成 CG", 13), ("内容保真 CT", 11),
    ("专精制图 DG", 18), ("信息科学 IG", 17), ("优化动画 MO", 14),
    ("接口桥接 IF", 13), ("插图海报 ME", 11), ("图标表格 AS", 8),
    ("编排决策 OR", 7), ("地图制图 MP", 4),
]
_max = max(c for _, c in bar_rows)
for i, (cat, cnt) in enumerate(bar_rows):
    pct = cnt / _max * 100
    by = 2.92 + i * 0.32
    T(x1, by, 2.0, 0.15, cat, 7, INK)
    tr_x, tr_w = x1 + 2.0, w1 - 2.0 - 0.55
    S(tr_x, by + 0.02, tr_w, 0.10, "#D8DEE7", z=5)
    S(tr_x, by + 0.02, tr_w * pct / 100, 0.10, BLUE, z=12)
    T(tr_x + tr_w + 0.05, by, 0.4, 0.15, str(cnt), 7, NAVY, True, "right", 15)
# CAP-QG-017: bar_rows data + track geometry drive the render-geometry bar assertion
content["bars"] = [
    {"label": cat, "data": cnt, "x": tr_x, "y": round(2.92 + i * 0.32, 3),
     "w": round(tr_w, 3), "track": "#D8DEE7", "fill": BLUE}
    for i, (cat, cnt) in enumerate(bar_rows)]

# ---- COLUMN 2: 增长动能 (KPI + table + chips) ----
x2, w2 = cols[1]
T(x2, 1.62, w2, 0.24, "增长动能", 11, BLUE, True)
T(x2, 1.90, 1.1, 0.5, "475", 30, NAVY, True)
T(x2 + 1.15, 1.98, w2 - 1.2, 0.20, "回归测试通过", 9, GRAY)
T(x2 + 1.15, 2.20, w2 - 1.2, 0.20, "门禁全绿 · 零回归", 8.5, GRAY)
S(x2, 2.55, w2, 0.012, "#4A90E2", z=3)
T(x2, 2.66, w2, 0.18, "模块覆盖率（表）", 9.5, INK, True)
table(x2, 2.88, w2,
      ["模块", "工具", "REAL"],
      [["质量门控 QG", "16", "100%"], ["核心生成 CG", "13", "100%"],
       ["内容保真 CT", "11", "100%"], ["专精制图 DG", "35", "100%"]],
      [2.35, 0.65, 0.65], rowH=0.215)
T(x2, 4.06, w2, 0.17, "平台指标", 9.5, INK, True)
chips = [("11", "MCP服务端"), ("0", "栅格图"), ("0", "越界元素")]
for i, (num, lab) in enumerate(chips):
    cx = x2 + i * (w2 / 3)
    cw = w2 / 3 - 0.30
    S(cx, 4.28, cw, 0.80, "#E8EDF7", "#C9D5EA", z=8)
    content["texts"].append({"x": cx + 0.08, "y": 4.38, "w": cw - 0.16,
                             "h": 0.38, "text": num, "fontSize": 17,
                             "color": NAVY, "bold": True, "align": "center",
                             "z": 15, "valign": "top"})
    content["texts"].append({"x": cx + 0.08, "y": 4.82, "w": cw - 0.16,
                             "h": 0.20, "text": lab, "fontSize": 7,
                             "color": GRAY, "align": "center", "z": 15,
                             "valign": "top"})
T(x2, 5.30, w2, 0.17, "模块 REAL 占比", 9.5, INK, True)
real_bars = [("核心生成 CG", 100), ("内容保真 CT", 100),
             ("图画专精 DG", 100), ("编排决策 OR", 100)]
for i, (cat, pct) in enumerate(real_bars):
    by = 5.50 + i * 0.215
    T(x2, by, 1.9, 0.15, cat, 7, INK)
    tr_x, tr_w = x2 + 1.9, w2 - 2.6
    S(tr_x, by + 0.02, tr_w, 0.09, "#D8DEE7", z=5)
    S(tr_x, by + 0.02, tr_w * pct / 100, 0.09, NAVY, z=12)
    T(tr_x + tr_w + 0.05, by, 0.4, 0.15, f"{pct}%", 7, INK, True, "right", 15)

# ---- COLUMN 3: 能力画像 (doughnut + legend + bullets) ----
x3, w3 = cols[2]
T(x3, 1.62, w3, 0.24, "能力画像", 11, BLUE, True)
T(x3, 1.90, w3, 0.18, "能力层级分布", 9.5, INK, True)
doughnut(x3 - 0.10, 2.16, 1.55, 2.35,
         ["L1", "L2", "L3", "其他"], [58, 67, 4, 3],
         ["#050052", "#2563C9", "#7E98C9", "#C9D5EA"], hole=62)
content["texts"].append({"x": x3 + 0.14, "y": 3.06, "w": 1.05, "h": 0.28,
                         "text": "3", "fontSize": 22, "color": NAVY,
                         "bold": True, "align": "center", "z": 15,
                         "valign": "top"})
content["texts"].append({"x": x3 + 0.14, "y": 3.36, "w": 1.05, "h": 0.16,
                         "text": "LEVELS", "fontSize": 8, "color": GRAY,
                         "align": "center", "z": 15, "valign": "top",
                         "fontFace": "Arial"})
legend = [("L1 核心", "44.1%", "#050052"), ("L2 增强", "51.1%", "#2563C9"),
          ("L3 专精", "3.1%", "#7E98C9"), ("其他", "2.3%", "#C9D5EA")]
for i, (lab, pct, clr) in enumerate(legend):
    ly = 2.30 + i * 0.34
    S(x3 + 2.24, ly, 0.10, 0.10, clr, z=15)
    content["texts"].append({"x": x3 + 2.40, "y": ly - 0.02, "w": w3 - 2.4,
                             "h": 0.18, "text": f"{lab}  {pct}",
                             "fontSize": 7, "color": INK, "align": "left",
                             "z": 15, "valign": "top"})
S(x3, 4.72, w3, 0.012, "#4A90E2", z=3)
T(x3, 4.84, w3, 0.18, "关键发现", 9.5, BLUE, True)
bullets = [
    "重叠门禁 + z 序，杜绝信息遮挡",
    "全链路原生可编辑，零 p:pic",
    "数据可溯源，反造假约束生效",
    "SVG/图/文一键入模板，晶澳规范",
]
for i, b in enumerate(bullets):
    by = 5.14 + i * 0.36
    S(x3 - 0.10, by + 0.02, 0.06, 0.24, BLUE, z=12)
    content["texts"].append({"x": x3, "y": by, "w": w3 - 0.15, "h": 0.30,
                             "text": b, "fontSize": 7.5, "color": INK,
                             "align": "left", "z": 15, "valign": "top"})

# ---- SO WHAT conclusion band (navy, mirrors JA Solar accent) ----
S(0.50, 6.55, 12.33, 0.015, "#4A90E2", z=3)
S(0.50, 6.62, 11.8, 0.50, NAVY, z=9)
content["texts"].append({"x": 0.70, "y": 6.70, "w": 1.1, "h": 0.32,
                         "text": "SO WHAT", "fontSize": 10, "color": WHITE,
                         "bold": True, "align": "left", "z": 15,
                         "valign": "top", "fontFace": "Arial"})
content["texts"].append({"x": 2.05, "y": 6.70, "w": 10.3, "h": 0.34,
                         "text": "三栏网格全景：131 项能力全 REAL、475 测试门禁全绿、四层能力结构清晰 —— 可编辑、高密度、不造假同时成立，并以晶澳科技品牌模版规范落地。",
                         "fontSize": 9.5, "color": WHITE, "bold": True,
                         "align": "left", "z": 15, "valign": "top",
                         "fontFace": "Microsoft YaHei"})

# ---- footer ----
content["texts"].append({"x": 0.50, "y": 7.20, "w": 7.0, "h": 0.22,
                         "text": "数据来源：CyberPPT 能力全集 v1.9 · 实现状态矩阵", "fontSize": 7,
                         "color": GRAY, "align": "left", "z": 15,
                         "valign": "top", "fontFace": "Microsoft YaHei"})
content["texts"].append({"x": 12.20, "y": 7.20, "w": 0.9, "h": 0.22,
                         "text": "02", "fontSize": 7, "color": GRAY,
                         "align": "right", "z": 15, "valign": "top",
                         "fontFace": "Arial"})

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"wrote {OUT}")
for i, cl in enumerate(spec["slides"]):
    n = (len(cl.get("texts", [])) + len(cl.get("shapes", [])) +
         len(cl.get("tables", [])) + len(cl.get("charts", [])) +
         len(cl.get("geometry", [])))
    print(f"  slide{i+1}: {n} elements")