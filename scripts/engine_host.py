"""统一真实引擎探测/加载/安装提示层。

ppt-studio 的专精域(capabilities)依赖外部引擎才产生"真实产物", 而非契约存根。
本模块让每个 MCP server 惰性探测引擎: 已安装→真实调用, 缺失→优雅返回"需安装"报告。
如此测试保持 stdlib-only, 真实部署装了引擎即得到真实产物。

引擎登记表 ENGINE_SPECS 是单一数据源, 新增引擎只改这里。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

PYTHON_MODULES = ["folium", "plotly", "manim", "matplotlib", "PIL"]
NODE_BINS = ["npx", "node", "ffmpeg"]

ENGINE_SPECS = {
    "folium": {"kind": "python", "module": "folium", "pip": "folium"},
    "plotly": {"kind": "python", "module": "plotly", "pip": "plotly"},
    "manim": {"kind": "python", "module": "manim", "pip": "manim"},
    "matplotlib": {"kind": "python", "module": "matplotlib", "pip": "matplotlib"},
    "PIL": {"kind": "python", "module": "PIL", "pip": "pillow"},
    "diagrams": {"kind": "python", "module": "diagrams", "pip": "diagrams"},
    "graphviz": {"kind": "bin", "bin": "dot"},
    "kroki": {"kind": "node", "bin": "npx", "npm": "@badgateway/kroki"},
    "ffmpeg": {"kind": "bin", "bin": "ffmpeg"},
    "npx": {"kind": "bin", "bin": "npx"},
    "node": {"kind": "bin", "bin": "node"},
}


def detect(engine: str) -> dict:
    """探测单个引擎是否可用。返回 {available, kind, hint}。"""
    spec = ENGINE_SPECS.get(engine)
    if not spec:
        return {"available": False, "engine": engine, "hint": f"unknown engine: {engine}"}
    if spec["kind"] == "python":
        try:
            __import__(spec["module"])
            return {"available": True, "engine": engine, "kind": "python", "module": spec["module"]}
        except ImportError:
            return {
                "available": False,
                "engine": engine,
                "kind": "python",
                "hint": f"pip install {spec['pip']}",
            }
    if spec["kind"] == "node":
        found = shutil.which(spec.get("bin", ""))
        if found:
            return {"available": True, "engine": engine, "kind": "node", "bin": found}
        return {"available": False, "engine": engine, "kind": "node", "hint": f"npm install -g {spec.get('npm', engine)}"}
    if spec["kind"] == "bin":
        found = shutil.which(spec["bin"])
        if found:
            return {"available": True, "engine": engine, "kind": "bin", "bin": found}
        return {"available": False, "engine": engine, "kind": "bin", "hint": f"install {engine}"}
    return {"available": False, "engine": engine, "hint": "unknown"}


def detect_many(engines: list[str]) -> dict:
    return {e: detect(e) for e in engines}


def require(engine: str, *, purpose: str) -> dict:
    """探测引擎; 若缺, 返回一个标准"需安装"的 passed=false 报告骨架。"""
    status = detect(engine)
    if status["available"]:
        return {"available": True, "status": status, "purpose": purpose}
    return {
        "available": False,
        "status": status,
        "purpose": purpose,
        "install": status.get("hint", "install engine"),
    }


def run(cmd: list[str], *, timeout: int = 120) -> str:
    """运行外部命令并返回 stdout; 失败抛 ValueError(由 _safe 捕获为 passed=false)。"""
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise ValueError(p.stderr.strip() or " ".join(cmd) or "command failed")
    return p.stdout


def pip_install(engine: str) -> dict:
    """尝试 pip install 一个 python 引擎(用于运行时应急)"""
    spec = ENGINE_SPECS.get(engine)
    if not spec or spec["kind"] != "python":
        return {"ok": False, "engine": engine, "error": "not a pip-installable engine"}
    p = subprocess.run([sys.executable, "-m", "pip", "install", spec["pip"]], capture_output=True, text=True, timeout=300)
    if p.returncode == 0:
        return {"ok": True, "engine": engine, "installed": spec["pip"]}
    return {"ok": False, "engine": engine, "error": p.stderr.strip()[:500]}

# ---------------------------------------------------------------------------
# 配置驱动外部服务: image / tts / agent。判断规则同源(环境变量), 单一数据源原则。
# ---------------------------------------------------------------------------


def image_service_status() -> dict:
    """探测图像模型是否可用(需配置可用的 IMAGE_MODEL_API_KEY)。

    返回 {available, provider, name, size, missing}。可用判定: 配置了 key。
    """
    import os
    provider = os.environ.get("IMAGE_MODEL_PROVIDER", "auto")
    key = os.environ.get("IMAGE_MODEL_API_KEY", "").strip()
    base = os.environ.get("IMAGE_MODEL_BASE_URL", "").rstrip("/")
    name = os.environ.get("IMAGE_MODEL_NAME", "JAI-IMGAGE")
    size = os.environ.get("IMAGE_MODEL_SIZE", "1024x1024")
    missing = []
    if not key:
        missing.append("IMAGE_MODEL_API_KEY")
    if not base:
        missing.append("IMAGE_MODEL_BASE_URL")
    return {
        "available": bool(key),
        "provider": provider,
        "base_url": base,
        "name": name,
        "size": size,
        "missing": missing,
        "install": "export IMAGE_MODEL_API_KEY=<你的图像模型 key>(必需); export IMAGE_MODEL_BASE_URL=<图像模型接口,如 http://localhost:11434/v1>(必需); 可选 IMAGE_MODEL_NAME/SIZE",
    }


def generate_image(prompt: str, out_path: str, **extra) -> dict:
    """配置驱动图像生成: POST /v1/images/generations (OpenAI 兼容) → b64_json → PNG。

    不可用或失败时抛 ValueError(由 _safe 捕获为 passed=false)。
    返回 {written, size, width, height}。
    """
    import os
    import base64
    import json as _json
    import urllib.request
    import urllib.error
    base = os.environ.get("IMAGE_MODEL_BASE_URL", "").rstrip("/")
    key = os.environ.get("IMAGE_MODEL_API_KEY", "").strip()
    name = os.environ.get("IMAGE_MODEL_NAME", "JAI-IMGAGE")
    size = os.environ.get("IMAGE_MODEL_SIZE", "1024x1024")
    if not key:
        raise ValueError("图像模型未配置: 需 export IMAGE_MODEL_API_KEY=<图像模型 API key>")
    if not base:
        raise ValueError("需配置 IMAGE_MODEL_BASE_URL (如 http://localhost:11434/v1)")
    payload = {"model": name, "prompt": prompt, "n": 1, "size": size}
    payload.update({k: v for k, v in extra.items() if v is not None})
    req = urllib.request.Request(
        f"{base}/images/generations",
        data=_json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
    except Exception as exc:
        raise ValueError(f"图像生成调用失败: {exc}")
    try:
        data = _json.loads(body)
    except Exception:
        raise ValueError(f"图像生成返回非 JSON: {body[:200]}")
    if "error" in data:
        raise ValueError(f"图像生成错误: {data['error'].get('message', str(data['error']))[:300]}")
    items = data.get("data") or []
    if not items or not items[0].get("b64_json"):
        raise ValueError("图像生成未返回 b64_json")
    raw = base64.b64decode(items[0]["b64_json"])
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(raw)
    import struct
    try:
        if len(raw) >= 24 and raw[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", raw[16:24])
        else:
            w = h = int(size.split("x")[0] if "x" in size else 1024)
    except Exception:
        w = h = int(size.split("x")[0] if "x" in size else 1024)
    return {"written": out_path, "bytes": len(raw), "width": w, "height": h}


def tts_service_status() -> dict:
    """探测 TTS 是否可用。默认 edge-tts(本地,无 key); 备选云 TTS 需 TTS_API_KEY。"""
    backend = __import__("os").environ.get("TTS_BACKEND", "edge-tts")
    if backend == "edge-tts":
        try:
            __import__("edge_tts")
            import shutil as _sh
            return {"available": True, "backend": "edge-tts", "voice": __import__("os").environ.get("TTS_VOICE", "zh-CN-XiaoxiaoNeural")}
        except ImportError:
            return {"available": False, "backend": "edge-tts", "install": "pip install edge-tts"}
    # 云 TTS
    key = __import__("os").environ.get("TTS_API_KEY", "").strip()
    if not key:
        return {"available": False, "backend": backend, "install": "export TTS_API_KEY=<你的云TTS key> 且 TTS_BACKEND=云服务ID", "missing": ["TTS_API_KEY"]}
    return {"available": True, "backend": backend}


def synthesize_speech(transcript: str, out_path: str, *, voice: str = "") -> dict:
    """配置驱动 TTS 合成: edge-tts(本地) 或云 TTS(需 TTS_API_KEY)。返回 {written, bytes}。"""
    import os
    backend = os.environ.get("TTS_BACKEND", "edge-tts")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    if backend == "edge-tts":
        try:
            import asyncio
            import edge_tts
        except ImportError:
            raise ValueError("edge-tts 未安装: pip install edge-tts")
        v = voice or os.environ.get("TTS_VOICE", "zh-CN-XiaoxiaoNeural")
        rate = os.environ.get("TTS_RATE", "+0%")

        async def _go():
            c = edge_tts.Communicate(transcript, v, rate=rate)
            await c.save(out_path)
        asyncio.run(_go())
    else:
        key = os.environ.get("TTS_API_KEY", "").strip()
        if not key:
            raise ValueError("云 TTS 未配置: TTS_BACKEND 非 edge-tts 时需 TTS_API_KEY")
        raise ValueError(f"云 TTS backend {backend} 尚未接入(仅 edge-tts 当前实走 true)")
    return {"written": out_path, "bytes": Path(out_path).stat().st_size, "backend": backend}


def agent_status() -> dict:
    """探测本地智能体运行时(opencode/hermes, 或 AGENT_BIN 显式指定)。"""
    import os
    exe = os.environ.get("AGENT_BIN", "").strip()
    cands = [exe] if exe else ["opencode", "hermes"]
    for c in cands:
        if c and shutil.which(c):
            return {"available": True, "bin": c, "path": shutil.which(c)}
    return {
        "available": False,
        "install": "安装 opencode 或 hermes 本地智能体, 或 export AGENT_BIN=/path/to/agent",
    }


def run_agent(prompt: str, *, cwd: str | None = None, timeout: int = 120) -> dict:
    """调用本地智能体无交互执行 prompt。返回 {bin, output}。"""
    st = agent_status()
    if not st["available"]:
        raise ValueError(st["install"])
    if st["bin"] == "opencode":
        cmd = [st["bin"], "run", prompt]
    else:
        cmd = [st["bin"], "-z", prompt]
    import os
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    if p.returncode != 0 and not p.stdout.strip():
        raise ValueError(p.stderr.strip()[:300] or f"{st['bin']} 执行失败")
    return {"bin": st["bin"], "output": (p.stdout or "").strip() or (p.stderr or "").strip()}


def embed_pic_ooxml(*, media_desc: str = "embedded", x_in: float = 0.5, y_in: float = 0.5, w_in: float = 6.0, h_in: float = 4.0) -> str:
    """生成可嵌入 PPTX slide 的 <p:pic> 占位 OOXML 片段 (EMU 坐标)。"""
    emu = 914400
    x, y, w, h = int(x_in * emu), int(y_in * emu), int(w_in * emu), int(h_in * emu)
    return (
        f'<p:pic xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<p:nvPicPr><p:cNvPr id="4" name="{media_desc}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
        f'<p:nvPr/></p:nvPicPr>'
        f'<p:blipFill><a:blip r:embed="rId9" cstate="print"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
        f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
    )


def svg_to_png(svg: str, out_path: str) -> dict:
    """用 Pillow 把本项目生成的 <rect>/<line>/<text> SVG 栅格化为真实 PNG。

    覆盖 min-max 元素几何; cairosvg 缺失时也能本地产出位图。
    返回 {ppw, height, written, elements}。SVG 含 icon/path 时需外部栅格器。
    """
    from PIL import Image, ImageDraw  # noqa: PLC0415

    import re as _re
    wm = _re.search(r'width="(\d+)"', svg)
    hm = _re.search(r'height="(\d+)"', svg)
    w, h = int(wm.group(1)) if wm else 1920, int(hm.group(1)) if hm else 1080
    img = Image.new("RGB", (w, h), "#ffffff")
    d = ImageDraw.Draw(img)
    count = 0
    for x, y, ww, hh, rx, fc, sc, sw in _re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="([\d.]+)" fill="#([0-9a-f]{6})" stroke="#([0-9a-f]{6})" stroke-width="([\d.]+)"/>', svg):
        d.rounded_rectangle([float(x), float(y), float(x) + float(ww), float(y) + float(hh)],
                            radius=float(rx), fill="#" + fc, outline="#" + sc, width=int(float(sw) or 1))
        count += 1
    for x1, y1, x2, y2, sc, sw in _re.findall(
        r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)" stroke="#([0-9a-f]{6})" stroke-width="([\d.]+)"/>', svg):
        d.line([float(x1), float(y1), float(x2), float(y2)], fill="#" + sc, width=int(float(sw) or 1))
        count += 1
    for x, y, fz, fc, txt in _re.findall(
        r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)" fill="#([0-9a-f]{6})">([^<]+)</text>', svg):
        d.text((float(x), float(y)), txt, fill="#" + fc)
        count += 1
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return {"px": w, "py": h, "written": out_path, "elements": count}
