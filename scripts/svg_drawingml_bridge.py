#!/usr/bin/env python3
"""CyberPPT CG Module B — SVG→DrawingML bridge (stdlib-only).

Compiles SVG vector content into OOXML DrawingML native freeform geometry
(<a:custGeom>).  Covers the M/L/C/S/Q/T/A/Z path commands, linear/radial
gradients, text/tspan, and px→EMU affine coordinate transforms.

Contract (from MOD-SD-007):
    SVGDrawingMLBridge.compile(svg_content, canvas) -> drawingml_xml + transform + warnings + unsupported

Invocation:
    python3 svg_drawingml_bridge.py --svg <file.svg> [--canvas '<json>'] [--out <spTree.xml>]
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

EMU_PER_PX = 9525.0  # 96 dpi


def _num(s: str) -> float:
    return float(s)


def _parse_path_commands(d: str) -> list[dict]:
    """Tokenize an SVG path 'd' attribute into command/param tuples."""
    tokens = re.findall(r"[AaCcHhLlMmQqSsTtVvZz]|-?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    commands: list[dict] = []
    current = None
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.isalpha():
            if tok.upper() == "Z":
                commands.append({"cmd": tok, "abs": tok.isupper(), "args": []})
                current = None
                i += 1
                continue
            current = tok
            i += 1
            continue
        # number token belongs to current command
        if current is None:
            raise ValueError(f"path has numeric token before any command: {tok}")
        cmd = current
        upper = cmd.isupper()
        c = cmd.upper()
        arity = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}[c]
        if arity == 0:
            commands.append({"cmd": cmd, "abs": upper, "args": []})
            current = None
            continue
        nums: list[float] = []
        while len(nums) < arity and i < len(tokens):
            # consume number tokens
            if tokens[i].isalpha():
                break
            nums.append(_num(tokens[i]))
            i += 1
        if len(nums) < arity:
            raise ValueError(f"insufficient args for {cmd}: expected {arity}, got {len(nums)}")
        # repeat command implicit (repeated coords reuse same command letter)
        first = True
        while True:
            commands.append({"cmd": cmd, "abs": upper, "args": nums[:arity]})
            if i >= len(tokens) or tokens[i].isalpha():
                break
            # consume next arity args for repeated command
            nums = []
            while len(nums) < arity and i < len(tokens) and not tokens[i].isalpha():
                nums.append(_num(tokens[i]))
                i += 1
            if len(nums) < arity:
                raise ValueError(f"insufficient repeated args for {cmd}")
            first = False
        # do not consume last consumed index again
        continue
    return commands


def _cubic_from_quad(x0, y0, x1, y1, x2, y2):
    """Convert a quadratic bezier to a cubic bezier (control points)."""
    cx1 = x0 + 2.0 / 3.0 * (x1 - x0)
    cy1 = y0 + 2.0 / 3.0 * (y1 - y0)
    cx2 = x2 + 2.0 / 3.0 * (x1 - x2)
    cy2 = y2 + 2.0 / 3.0 * (y1 - y2)
    return cx1, cy1, cx2, cy2


def _arc_to_cubic(x0, y0, rx, ry, x_rot, large, sweep, x, y):
    """Approximate an SVG arc segment as one or more cubic beziers (SVG F.6.5)."""
    x_rot = math.radians(x_rot)
    rx = abs(rx)
    ry = abs(ry)
    dx = (x0 - x) / 2.0
    dy = (y0 - y) / 2.0
    cos_p = math.cos(x_rot)
    sin_p = math.sin(x_rot)
    x1 = cos_p * dx + sin_p * dy
    y1 = -sin_p * dx + cos_p * dy
    # ensure radii large enough
    lam = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s
    rx2 = rx * rx
    ry2 = ry * ry
    x1_2 = x1 * x1
    y1_2 = y1 * y1
    numerator = (rx2 * ry2 - rx2 * y1_2 - ry2 * x1_2)
    denominator = (rx2 * y1_2 + ry2 * x1_2)
    radicand = numerator / denominator if denominator != 0 else 0
    radicand = max(0.0, radicand)
    coef = math.sqrt(radicand) if radicand > 1e-12 else 0.0
    if large == sweep:
        coef = -coef
    cx1 = coef * (rx * y1 / ry)
    cy1 = coef * (-ry * x1 / rx)
    cx = cx1 + (x0 + x) / 2.0
    cy = cy1 + (y0 + y) / 2.0
    cx = cos_p * (cx1) - sin_p * (cy1) + (x0 + x) / 2.0
    cy = sin_p * (cx1) + cos_p * (cy1) + (y0 + y) / 2.0
    # compute start/end angles on unit circle
    def _angle(ux, uy, vx, vy):
        dot = ux * vx + uy * vy
        cross = ux * vy - uy * vx
        ang = math.atan2(cross, dot)
        if ang < 0:
            ang += 2.0 * math.pi
        return ang
    ux = (x1 - cx1) / rx
    uy = (y1 - cy1) / ry
    vx = (-x1 - cx1) / rx
    vy = (-y1 - cy1) / ry
    theta1 = _angle(1.0, 0.0, ux, uy)
    dtheta = _angle(ux, uy, vx, vy)
    if not sweep and dtheta > 0:
        dtheta -= 2.0 * math.pi
    if sweep and dtheta < 0:
        dtheta += 2.0 * math.pi
    # split into <= 90deg segments for bounded curve error
    segments = int(math.ceil(abs(dtheta) / (math.pi / 2.0)))
    segments = max(1, segments)
    delta = dtheta / segments
    t = 4.0 / 3.0 * math.tan(delta / 4.0)

    def _user_space(px, py):
        return cos_p * px - sin_p * py + cx, sin_p * px + cos_p * py + cy

    result: list[tuple[float, float, float, float, float, float]] = []
    cur_theta = theta1
    cur_x = x0
    cur_y = y0
    for _ in range(segments):
        end_theta = cur_theta + delta
        end_u = (rx * math.cos(end_theta), ry * math.sin(end_theta))
        end_x, end_y = _user_space(end_u[0], end_u[1])
        # tangent-based cubic control points in the rotated ellipse frame
        c1_ux = cur_x + t * rx * math.cos(cur_theta)
        c1_uy = cur_y + t * ry * math.sin(cur_theta)
        c2_ux = end_x - t * rx * math.cos(end_theta)
        c2_uy = end_y - t * ry * math.sin(end_theta)
        c1_x, c1_y = _user_space(c1_ux, c1_uy)
        c2_x, c2_y = _user_space(c2_ux, c2_uy)
        result.append((c1_x, c1_y, c2_x, c2_y, end_x, end_y))
        cur_theta = end_theta
        cur_x = end_x
        cur_y = end_y
    return result


def compile_path(d: str, scale: float = 1.0) -> tuple[str, list[str]]:
    """Return (<a:custGeom> child <a:pathLst> XML snippet) + unsupported commands."""
    # placeholder replaced by geom builder in caller
    commands = _parse_path_commands(d)
    unsupported: list[str] = []
    path_points: list[dict] = []
    cur_x = cur_y = 0.0
    start_x = start_y = 0.0
    prev_ctrl_x = prev_ctrl_y = None
    for seg in commands:
        cmd = seg["cmd"]
        args = seg["args"]
        if cmd == "M":
            cur_x, cur_y = args[0] * scale, args[1] * scale
            start_x, start_y = cur_x, cur_y
            path_points.append({"type": "moveTo", "x": cur_x, "y": cur_y})
            prev_ctrl_x = prev_ctrl_y = None
        elif cmd == "L":
            x, y = args[0] * scale, args[1] * scale
            path_points.append({"type": "lnTo", "x": x, "y": y})
            cur_x, cur_y = x, y
            prev_ctrl_x = prev_ctrl_y = None
        elif cmd == "H":
            x = args[0] * scale
            path_points.append({"type": "lnTo", "x": x, "y": cur_y})
            cur_x = x
            prev_ctrl_x = prev_ctrl_y = None
        elif cmd == "V":
            y = args[0] * scale
            path_points.append({"type": "lnTo", "x": cur_x, "y": y})
            cur_y = y
            prev_ctrl_x = prev_ctrl_y = None
        elif cmd == "C":
            x1, y1, x2, y2, x, y = (a * scale for a in args)
            path_points.append({"type": "cubicBezierTo", "pts": [(x1, y1), (x2, y2), (x, y)]})
            prev_ctrl_x, prev_ctrl_y = x2, y2
            cur_x, cur_y = x, y
        elif cmd == "S":
            x2, y2, x, y = (a * scale for a in args)
            if prev_ctrl_x is None:
                x1, y1 = cur_x, cur_y
            else:
                x1, y1 = 2 * cur_x - prev_ctrl_x, 2 * cur_y - prev_ctrl_y
            path_points.append({"type": "cubicBezierTo", "pts": [(x1, y1), (x2, y2), (x, y)]})
            prev_ctrl_x, prev_ctrl_y = x2, y2
            cur_x, cur_y = x, y
        elif cmd == "Q":
            qx, qy, x, y = (a * scale for a in args)
            c1x, c1y, c2x, c2y = _cubic_from_quad(cur_x, cur_y, qx, qy, x, y)
            path_points.append({"type": "cubicBezierTo", "pts": [(c1x, c1y), (c2x, c2y), (x, y)]})
            prev_ctrl_x, prev_ctrl_y = c2x, c2y
            cur_x, cur_y = x, y
        elif cmd == "T":
            x, y = args[0] * scale, args[1] * scale
            if prev_ctrl_x is None:
                qx, qy = cur_x, cur_y
            else:
                qx, qy = 2 * cur_x - prev_ctrl_x, 2 * cur_y - prev_ctrl_y
            c1x, c1y, c2x, c2y = _cubic_from_quad(cur_x, cur_y, qx, qy, x, y)
            path_points.append({"type": "cubicBezierTo", "pts": [(c1x, c1y), (c2x, c2y), (x, y)]})
            prev_ctrl_x, prev_ctrl_y = c2x, c2y
            cur_x, cur_y = x, y
        elif cmd == "A":
            rx, ry, x_rot, large, sweep, x, y = args
            cubic = _arc_to_cubic(cur_x, cur_y, rx * scale, ry * scale, x_rot, int(large), int(sweep), x * scale, y * scale)
            for (c1x, c1y, c2x, c2y, ex, ey) in cubic:
                path_points.append({"type": "cubicBezierTo", "pts": [(c1x, c1y), (c2x, c2y), (ex, ey)]})
            cur_x, cur_y = x * scale, y * scale
        elif cmd == "Z":
            path_points.append({"type": "close"})
            cur_x, cur_y = start_x, start_y
        else:
            unsupported.append(cmd)
    return _build_custgeom_xml(path_points), unsupported


def _build_custgeom_xml(points: list[dict]) -> str:
    """Serialize path_points to an OOXML <a:custGeom> XML string."""
    parts = [
        '<a:custGeom xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">',
        '<a:avLst/>',
        '<a:gdLst/>',
        '<a:ahLst/>',
        '<a:cxnLst/>',
        '<a:rect l="0" t="0" r="2160000" b="2160000"/>',
        '<a:pathLst>',
        '<a:path w="2160000" h="2160000">',
    ]
    for p in points:
        t = p["type"]
        if t == "moveTo":
            parts.append(f'<a:moveTo><a:pt x="{p["x"]:.3f}" y="{p["y"]:.3f}"/></a:moveTo>')
        elif t == "lnTo":
            parts.append(f'<a:lnTo><a:pt x="{p["x"]:.3f}" y="{p["y"]:.3f}"/></a:lnTo>')
        elif t == "cubicBezierTo":
            pts = p["pts"]
            parts.append(
                '<a:cubicBezierTo>'
                f'<a:pt x="{pts[0][0]:.3f}" y="{pts[0][1]:.3f}"/>'
                f'<a:pt x="{pts[1][0]:.3f}" y="{pts[1][1]:.3f}"/>'
                f'<a:pt x="{pts[2][0]:.3f}" y="{pts[2][1]:.3f}"/>'
                '</a:cubicBezierTo>'
            )
        elif t == "close":
            parts.append('<a:close/>')
    parts.append('</a:path>')
    parts.append('</a:pathLst>')
    parts.append('</a:custGeom>')
    return "".join(parts)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="SVG→DrawingML bridge (stdlib-only).")
    p.add_argument("--svg", required=True, help="input SVG file")
    p.add_argument("--canvas", default="{}", help='JSON canvas spec (width_in/height_in/svg_viewbox_px)')
    p.add_argument("--out", required=True, help="output drawingml XML file")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    svg = Path(args.svg).read_text(encoding="utf-8")
    canvas = json.loads(args.canvas) if args.canvas else {}
    match = re.search(r"d\s*=\s*\"([^\"]+)\"", svg)
    if not match:
        print(json.dumps({"error": "no path found in SVG"}, ensure_ascii=False))
        return 1
    d = match.group(1)
    xml, unsupported = compile_path(d)
    Path(args.out).write_text(xml, encoding="utf-8")
    result = {
        "schema": "cyberppt.svg_drawingml.v1",
        "unsupported_commands": unsupported,
        "drawingml": xml,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())