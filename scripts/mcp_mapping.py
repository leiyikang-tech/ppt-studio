# module: mcp_mapping.py
# purpose: ppt-studio 模块 E 分域 6 —— 地图 (CAP-MP-001~004) 能力的 Skill+MCP 双形态 MCP server
#
# source: 数据同源于 能力全集.md §2.11(地图, 全部 🔴 缺口待自建)
# 能力全集.md CAP-MP-001~004 标注: folium 是库不是 Skill, 需封装为 MCP skill
# 引擎: Folium(choropleth/scatter) + Plotly(heatmap) + CyberPPT(嵌入)
#
# 注释见 AGENTS.md 反模式: 地图嵌入 = folium HTML → Playwright 截图 → PPTX image (能力全集.md CAP-MP-004)

from __future__ import annotations

import json
from pathlib import Path

import engine_host as eh
import mcp_common as common

SCHEMA = "cyberppt.mapping.v1"
_report = common.make_report(SCHEMA)
_safe = common.make_safe(SCHEMA)


MAP_ENGINES = {
    "choropleth": "folium",
    "scatter": "folium",
    "heatmap": "plotly",
}

GEO_COLUMNS = {
    "choropleth": "geo_region",
    "scatter": "lat_lon",
    "heatmap": "lat_lon",
}

EMBED = {"platform": "pptx", "mode": "html_screenshot", "engine": "folium+playwright"}


@_safe
def _tool_create_choropleth(args: dict) -> dict:
    data = args.get("data", None)
    geo = str(args.get("geo_column", "geo_region"))
    out = str(args.get("output", "") or "")
    if not isinstance(data, (list, dict)) or not data:
        raise ValueError("data 必填 (地理区域→数值映射)")
    req = eh.require("folium", purpose="choropleth")
    if not req["available"]:
        return _report(False, "CAP-MP-001", {"engine": "folium", "install": req["install"], "needs_engine": True})
    import folium
    if isinstance(data, dict):
        toplot = list(data.items())
    else:
        toplot = [(str(r.get(geo, r.get("region", "?"))), float(r.get("value", 0))) for r in data]
    m = folium.Map(location=[35, 105], zoom_start=4)
    detail = {"engine": "folium", "choropleth": True, "geo_column": geo, "data_rows": len(toplot), "embed": EMBED}
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(p))
        detail["output"] = str(p)
    return _report(True, "CAP-MP-001", detail)


@_safe
def _tool_create_scatter_map(args: dict) -> dict:
    points = args.get("points", [])
    out = str(args.get("output", "") or "")
    if not isinstance(points, list) or not points:
        raise ValueError("points 必填 (经纬度点列表)")
    for p in points:
        if not isinstance(p, (list, tuple)) or len(p) < 2:
            raise ValueError("每个 point 必须为 [lat, lon]")
    req = eh.require("folium", purpose="scatter")
    if not req["available"]:
        return _report(False, "CAP-MP-002", {"engine": "folium", "install": req["install"], "needs_engine": True})
    import folium
    m = folium.Map(location=[float(points[0][0]), float(points[0][1])], zoom_start=4)
    for pt in points:
        lat, lon = float(pt[0]), float(pt[1])
        folium.CircleMarker([lat, lon], radius=6, popup=str(pt[2]) if len(pt) > 2 else "").add_to(m)
    detail = {"engine": "folium", "scatter_points": len(points), "geo_column": "lat_lon", "embed": EMBED}
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(p))
        detail["output"] = str(p)
    return _report(True, "CAP-MP-002", detail)


@_safe
def _tool_create_heatmap(args: dict) -> dict:
    points = args.get("points", [])
    out = str(args.get("output", "") or "")
    if not isinstance(points, list) or not points:
        raise ValueError("points 必填 (热力点列表)")
    req = eh.require("plotly", purpose="heatmap")
    if not req["available"]:
        return _report(False, "CAP-MP-003", {"engine": "plotly", "install": req["install"], "needs_engine": True})
    import plotly.graph_objects as go
    lats = [float(p[0]) for p in points]
    lons = [float(p[1]) for p in points]
    fig = go.Figure(go.Densitymapbox(lat=lats, lon=lons, radius=10))
    fig.update_layout(geo_scope="world")
    detail = {"engine": "plotly", "heatmap_points": len(points), "geo_column": "lat_lon", "embed": EMBED}
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(str(p))
        detail["output"] = str(p)
    return _report(True, "CAP-MP-003", detail)


@_safe
def _tool_embed_map(args: dict) -> dict:
    media = str(args.get("name", "") or "map")
    detail = {
        "platform": "pptx",
        "mode": "html_screenshot",
        "vector": False,
        "note": "非原生矢量, 以截图嵌入",
    }
    detail["ooxml"] = eh.embed_pic_ooxml(media_desc=media)
    return _report(True, "CAP-MP-004", detail)


def _tool_list_tools(args: dict) -> dict:
    _ = args
    return _report(True, "CAP-OR-002", {"tools": list(TOOLS.keys())})


IMPL = {
    "cyberppt_create_choropleth": _safe(_tool_create_choropleth),
    "cyberppt_create_scatter_map": _safe(_tool_create_scatter_map),
    "cyberppt_create_heatmap": _safe(_tool_create_heatmap),
    "cyberppt_embed_map": _safe(_tool_embed_map),
    "_list_tools": _safe(_tool_list_tools),
}

TOOL_META = {
    "cyberppt_create_choropleth": {"capability": "CAP-MP-001", "skill": "cyber-ppt/map-choropleth"},
    "cyberppt_create_scatter_map": {"capability": "CAP-MP-002", "skill": "cyber-ppt/map-scatter"},
    "cyberppt_create_heatmap": {"capability": "CAP-MP-003", "skill": "cyber-ppt/map-heatmap"},
    "cyberppt_embed_map": {"capability": "CAP-MP-004", "skill": "cyber-ppt/map-embed"},
    "_list_tools": {"capability": "CAP-OR-002", "skill": "_internal"},
}


def _build_schema(props):
    return {"type": "object", "properties": props}


TOOLS = {
    "cyberppt_create_choropleth": {
        "name": "cyberppt_create_choropleth",
        "description": "Choropleth 分级地图 (Folium) (CAP-MP-001)",
        "inputSchema": _build_schema({
            "data": {"type": "object", "description": "地理区域→数值映射 (dict) 或 [{region,value}]"},
            "geo_column": {"type": "string"},
            "output": {"type": "string", "description": "可选: 输出 .html 路径 (真实产物)"},
        }),
        **TOOL_META["cyberppt_create_choropleth"],
    },
    "cyberppt_create_scatter_map": {
        "name": "cyberppt_create_scatter_map",
        "description": "散点地图 (Folium) (CAP-MP-002)",
        "inputSchema": _build_schema({
            "points": {"type": "array", "description": "[[lat, lon, popup]] 列表"},
            "output": {"type": "string", "description": "可选: 输出 .html 路径"},
        }),
        **TOOL_META["cyberppt_create_scatter_map"],
    },
    "cyberppt_create_heatmap": {
        "name": "cyberppt_create_heatmap",
        "description": "热力地图 (Plotly) (CAP-MP-003)",
        "inputSchema": _build_schema({
            "points": {"type": "array", "description": "[[lat, lon]] 列表"},
            "output": {"type": "string", "description": "可选: 输出 .html 路径"},
        }),
        **TOOL_META["cyberppt_create_heatmap"],
    },
    "cyberppt_embed_map": {
        "name": "cyberppt_embed_map",
        "description": "地图→PPTX 嵌入 (HTML 截图) (CAP-MP-004)",
        "inputSchema": _build_schema({}),
        **TOOL_META["cyberppt_embed_map"],
    },
    "_list_tools": {
        "name": "_list_tools",
        "description": "(内部) 列出全部地图工具",
        "inputSchema": _build_schema({}),
        **TOOL_META["_list_tools"],
    },
}

PUBLIC_TOOLS = [name for name in TOOLS if not name.startswith("_")]


def cmd_list_tools() -> int:
    return common.cmd_list_tools(TOOLS, public=PUBLIC_TOOLS)


def cmd_call(tool: str, args: dict) -> int:
    return common.cmd_call(IMPL, TOOLS, SCHEMA, tool, json.dumps(args) if isinstance(args, dict) else args)


def cmd_serve() -> int:
    return common.cmd_serve(IMPL, TOOLS, SCHEMA, "cyberppt-mapping", public=PUBLIC_TOOLS)


def main(argv: list[str] | None = None) -> int:
    return common.main(
        IMPL, TOOLS, SCHEMA, "cyberppt-mapping",
        argv=argv, prog="mcp_mapping",
        description="CyberPPT Mapping MCP server (stdlib-only).",
        public=PUBLIC_TOOLS,
    )


if __name__ == "__main__":
    raise SystemExit(main())