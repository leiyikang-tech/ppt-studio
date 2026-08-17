#!/usr/bin/env python3
"""Rebuild palette-01 dense spec as a 3-column / 6-module MBB grid.

Mirrors the reference palette-01 layout exactly: 3 vertical columns, each with a
column header + 2 stacked modules, plus SO-WHAT band and footer. Uses real
CyberPPT stats (per-server tool counts from 实现状态矩阵, capability levels from
能力全集). Density target: >= 130 native elements, enforced by CAP-QG-016
overlap gate before delivery.
"""
import json
import sys
from pathlib import Path

W, H = 13.333, 7.5
BG = "#F3F4EF"
RED = "#8B1E1E"
INK = "#111111"
GRAY = "#555555"
LINE = "#D6D6D2"

texts, shapes, tables, charts = [], [], [], []


def T(x, y, w, h, text, size=11, color=INK, bold=False, align="left", z=None):
    t = {"x": round(x, 3), "y": round(y, 3), "w": round(w, 3), "h": round(h, 3),
         "text": text, "fontSize": size, "color": color, "bold": bold, "align": align}
    if z is not None:
        t["z"] = z
    texts.append(t)


def R(x, y, w, h, fill=LINE, line=LINE, z=None):
    sh = {"type": "rect", "x": round(x, 3), "y": round(y, 3),
          "w": round(w, 3), "h": round(h, 3), "fill": fill, "line": line}
    if z is not None:
        sh["z"] = z
    shapes.append(sh)


def heading(x, y, w, txt, size=10.5):
    # top-aligned colored-cap heading with a thin underline, per column
    T(x, y, w, 0.24, txt, size, INK, True)
    R(x, y + 0.30, w, 0.015, fill=RED, line=RED)


# ---------------- BAND A + B: HEADER / TITLE ----------------
R(0, 0, W, 0.30, fill=RED, line=RED)
T(0.55, 0.36, 4.6, 0.28, "行业研究 · 战略 ｜ CyberPPT 能力全景", 10, RED, True)
T(11.5, 0.36, 1.3, 0.28, "v1.9 · 2026", 10, GRAY, False, "right")
T(0.55, 0.62, 12.2, 0.52, "CyberPPT：132 项能力的咨询级分量能信息图", 22, INK, True)
T(0.55, 1.18, 12.2, 0.30, "从质量门控、智能化生成到编排决策与专精制图——能力规模、层级分布与工业化门控的量化全景", 11.5, GRAY)
R(0.55, 1.56, 12.2, 0.015)

# ---------------- BAND C: 3 COLUMN HEADERS + FULL-WIDTH DIVIDER ----------------
cols = [
    # (x, w, header) — three equal columns with ~2% gutters, mirroring reference
    (0.75, 3.85, "能力基座"),
    (4.74, 3.85, "增长动能"),
    (8.73, 3.85, "能力画像"),
]
for cx, cw, chdr in cols:
    T(cx, 1.68, cw, 0.24, chdr, 11, INK, True)
    R(cx, 1.98, cw, 0.035, fill=RED, line=RED)

# ---------------- COLUMN 1: 能力基座 ----------------
x1, w1 = cols[0][0], cols[0][1]
T(x1, 2.12, 1.6, 0.46, "132", 24, RED, True)
T(x1 + 1.55, 2.20, 2.4, 0.22, "已实现工具", 9, GRAY)
T(x1 + 1.55, 2.42, 2.4, 0.22, "全部 REAL，0 存根", 8.5, GRAY)
T(x1, 2.72, w1, 0.22, "各服务端工具数", 10.5, INK, True)
domains = [
    ("diagram", 18), ("infovisual", 17), ("quality", 16), ("motion", 14),
    ("generation", 13), ("interface", 13), ("content", 11), ("media", 11),
]
max_v = 20.0
# 8 rows over a tall band to fill column 1 and leave generous row pitch
bar_area_y0, bar_area_h = 3.00, 2.55
slot_h = bar_area_h / len(domains)
bar_h = slot_h * 0.50
for i, (dname, val) in enumerate(domains):
    by = bar_area_y0 + i * slot_h + (slot_h - bar_h) / 2
    T(x1, by, 1.45, 0.18, dname, 7.5, INK)
    track_x = x1 + 1.50
    track_w = w1 - 2.30
    idx = i % 2
    R(track_x, by + 0.01, track_w, 0.10, fill="#E3E3DE", line="#E3E3DE")
    fill_w = min(track_w * (val / max_v), track_w)
    R(track_x, by + 0.01, fill_w, 0.10, fill=RED if idx == 0 else "#B45858",
      line=RED if idx == 0 else "#B45858", z=12)
    T(track_x + track_w + 0.05, by, 0.5, 0.18, str(val), 7.5, INK, True, "right")

# ---------------- COLUMN 2: 增长动能 ----------------
x2, w2 = cols[1][0], cols[1][1]
T(x2, 2.05, 1.2, 0.36, "468", 22, RED, True)
T(x2 + 1.35, 2.10, 2.4, 0.20, "回归测试通过", 8.5, GRAY)
T(x2 + 1.35, 2.32, 2.4, 0.20, "门禁全绿，零回归", 8, GRAY)
T(x2, 2.60, w2, 0.20, "模块覆盖", 10.5, INK, True)
tables.append({"x": x2, "y": 2.76, "w": w2, "headers": ["模块", "工具", "REAL"],
               "rows": [["质量门控 QG", "16", "100%"], ["核心生成 CG", "13", "100%"],
                        ["内容保真 CT", "11", "100%"], ["专精制图 DG/IG", "35", "100%"],
                        ["编排 OR", "11", "100%"]],
               "colW": [2.35, 0.65, 0.65], "borderColor": LINE, "fill": BG, "rowH": 0.235})
T(x2, 4.14, w2, 0.20, "平台指标", 10.5, INK, True)
chips = [("11", "MCP服务端"), ("0", "栅格图"), ("0", "越界元素")]
for i, (num, lab) in enumerate(chips):
    cx_ = x2 + i * (w2 / 3)
    cw_ = w2 / 3 - 0.22
    R(cx_, 4.32, cw_, 0.84, fill="#FBEDEB", line="#F0D9D6")
    T(cx_ + 0.08, 4.42, cw_ - 0.16, 0.40, num, 17, RED, True, "center", z=15)
    T(cx_ + 0.08, 4.92, cw_ - 0.16, 0.20, lab, 7, GRAY, False, "center", z=15)
T(x2, 5.34, w2, 0.20, "模块 REAL 占比", 10.5, INK, True)
real_bars = [("核心生成 CG", 100), ("内容保真 CT", 100), ("图画专精 DG/IG", 100), ("编排 OR", 100)]
for i, (cat, pct) in enumerate(real_bars):
    by = 5.52 + i * 0.215
    T(x2, by, 1.9, 0.17, cat, 7.5, INK)
    tr_x = x2 + 1.95
    tr_w = w2 - 2.70
    R(tr_x, by + 0.02, tr_w, 0.09, fill="#E3E3DE", line="#E3E3DE")
    fw = tr_w * (pct / 100)
    R(tr_x, by + 0.02, fw, 0.09, fill=RED, line=RED, z=12)
    T(tr_x + tr_w + 0.06, by, 0.4, 0.17, f"{pct}%", 7.5, INK, True, "right", z=15)

# ---------------- COLUMN 3: 能力画像 ----------------
x3, w3 = cols[2][0], cols[2][1]
T(x3, 2.12, w3, 0.22, "能力层级分布", 10.5, INK, True)
charts.append({"type": "doughnut", "x": x3 - 0.10, "y": 2.42, "w": 1.55, "h": 1.9,
               "series": [{"name": "层级", "labels": ["L1", "L2", "L3", "其他"], "values": [58, 67, 4, 3]}],
               "colors": ["#1D4ED8", "#B91C1C", "#3F6212", "#9CA3AF"],
               "showValue": False, "showTitle": False, "holeSize": 62, "legendPos": "n"})
T(x3 + 0.16, 3.18, 1.1, 0.34, "3", 22, INK, True, "center", z=15)
T(x3 + 0.16, 3.50, 1.1, 0.20, "LEVELS", 8, GRAY, False, "center", z=15)
legend = [("L1 核心", "44.1%", "#1D4ED8"), ("L2 增强", "51.1%", "#B91C1C"),
          ("L3 专精", "3.1%", "#3F6212"), ("其他", "2.3%", "#9CA3AF")]
for i, (lab, pct, clr) in enumerate(legend):
    ly = 2.48 + i * 0.42
    R(x3 + 2.15, ly, 0.11, 0.11, fill=clr, line=clr, z=15)
    T(x3 + 2.30, ly - 0.03, w3 - 2.35 - 0.05, 0.20, f"{lab}  {pct}", 7.5, INK, z=15)
T(x3, 4.66, w3, 0.20, "关键发现", 10.5, INK, True)
bullets = [
    "• 质量门控新增重叠门禁，杜绝信息遮挡",
    "• 全程零 p:pic，原生可编辑形状落地",
    "• 反造假约束：数据均可溯源至能力全集",
]
for i, b in enumerate(bullets):
    R(x3 - 0.12, 4.90 + i * 0.55, 0.07, 0.28, fill=RED, line=RED)
    T(x3, 4.90 + i * 0.55, w3 - 0.2, 0.34, b, 7.5, INK)

# ---------------- BAND E: SO WHAT ----------------
R(0.55, 6.52, 12.2, 0.015)
R(0.55, 6.62, 11.6, 0.52, fill=RED, line=RED)
T(0.75, 6.68, 1.0, 0.34, "SO WHAT", 11, "#FFFFFF", True, "left", z=15)
T(2.20, 6.70, 9.7, 0.36,
  "三栏网格全景呈现：132 项能力全 REAL、468 测试门禁全绿、四层能力结构清晰 —— 可编辑、高密度、不造假三件事同时成立。",
  10, "#FFFFFF", True, "left", z=15)

# ---------------- BAND F: FOOTER ----------------
T(0.55, 7.14, 7.0, 0.22, "来源：CyberPPT 能力全集 v1.9 ｜ 实现状态矩阵 ｜ 能力分级自 能力全集 §3.1", 8, GRAY)
T(11.3, 7.14, 1.5, 0.22, "03 / 04", 9, GRAY, False, "right")

slide = {"bgColor": BG, "texts": texts, "shapes": shapes, "tables": tables, "charts": charts}
spec = {"canvas": {"width": W, "height": H}, "slides": [slide]}
out = Path(sys.argv[1] if len(sys.argv) > 1 else __file__).resolve().parent.parent / "docs" / "palette01_高密度_spec.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(spec, f, ensure_ascii=False, indent=1)

print(json.dumps({"texts": len(texts), "shapes": len(shapes), "tables": len(tables),
                  "charts": len(charts), "total": len(texts) + len(shapes) + len(tables) + len(charts),
                  "out": out}))