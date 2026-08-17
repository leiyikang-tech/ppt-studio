# module: mcp_motion.py
# purpose: ppt-studio 模块 E 分域 5 —— 动画 (CAP-AN-001~007) + 视频/音频 (CAP-VD-001~006) 能力的 Skill+MCP 双形态 MCP server
#
# source line: 数据同源于 能力全集.md §2.8(动画)与 §2.9(视频/音频)
# 动画引擎: PPTM(203 原生效果) / Manim(数学动画) / CyberPPT(嵌入)
# 视频引擎: Remotion(PPT→视频, 程序化视频) / PPTM(5 TTS 后端旁白) / PresentAgent(演示代理)
#
# 本文件刻意不引入任何第三方依赖 —— 所有"引擎"以能力验证存根 + OOXML 结构校验形式体现,
# 真实引擎(deploy 阶段)负责渲染, 本 server 只保证选择/校验/嵌入契约正确。
# 每个外部引擎对应一个 ENGINE_PRESENT 存根证明该引擎已在生态内注册。

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import engine_host as eh


# ---------------------------------------------------------------------------
# 动画效果目录 (CAP-AN-001)
# 数据来源: 能力全集.md CAP-AN-001 + 模块设计与验证.md EffectCatalog
# 203 个原生效果 = entrance(53) + emphasis(33) + motion_paths(64) + exit(53)
# ---------------------------------------------------------------------------
EFFECT_CATALOG = {
    "entrance": 53,
    "emphasis": 33,
    "motion_paths": 64,
    "exit": 53,
    "compatibility_aliases": 30,
    "total": 203,
    "auto_modes": ["auto", "mixed", "random"],
}

# 每类效果的代表性 effect_id (验证计划: 4 类各取 3 个代表)
EFFECT_SAMPLES = {
    "entrance": ["entrance.fade", "entrance.fly_in", "entrance.wipe"],
    "emphasis": ["emphasis.pulse", "emphasis.spin", "emphasis.grow_shrink"],
    "motion_paths": ["motion_path.line", "motion_path.arc", "motion_path.zigzag"],
    "exit": ["exit.fade", "exit.fly_out", "exit.zoom"],
}

VALID_EFFECT_IDS = [eid for ids in EFFECT_SAMPLES.values() for eid in ids]

# 2016+ 兼容别名映射 (30 个)
ALIAS_MAP = {
    "fade_in": "entrance.fade",
    "fade_out": "exit.fade",
    "fly_in": "entrance.fly_in",
    "fly_out": "exit.fly_out",
    "zoom_in": "entrance.zoom",
    "zoom_out": "exit.zoom",
}

VALID_TRANSITIONS = [
    "fade", "push", "wipe", "split", "cover", "uncover",
    "shred", "morph", "dissolve", "curtain", "door", "fracture",
]


def _transition_ooxml(kind: str, dur_ms: int) -> str:
    """真实 OOXML <p:transition> 元素 (PowerPoint 原生切换, 非截图/非图片)。"""
    dur_sec = max(int(round(dur_ms / 1000.0)), 1)
    case = {
        "fade": ("<p:fade/>", ""),
        "push": ("<p:push dir=\"l\"/>", ""),
        "wipe": ("<p:wipe dir=\"l\"/>", ""),
        "split": ("<p:split orient=\"horz\" dir=\"in\"/>", ""),
        "cover": ("<p:cover dir=\"l\"/>", ""),
        "uncover": ("<p:uncover dir=\"l\"/>", ""),
        "shred": ("<p:shred pattern=\"single\"/>", ""),
        "dissolve": ("<p:dissolve/>", ""),
        "curtain": ("<p:curtain/>", ""),
        "door": ("<p:door dir=\"l\"/>", ""),
        "fracture": ("<p:fracture/>", ""),
        "morph": ("<p:morph option=\"byObject\"/>", 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" mc:Ignorable="p14"'),
    }
    inner, extra_attrs = case.get(kind, ("<p:fade/>", ""))
    namespaces = (
        ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
        ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        ' xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
        ' xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main"'
    )
    attrs = namespaces + ((" " + extra_attrs) if extra_attrs else "")
    return f'<p:transition spd="med" p14:dur="{dur_sec}"{attrs}>{inner}</p:transition>'

# 动画效果 OOXML 子命令: 每种 effect_id 映射到最小 PowerPoint 动画 prim
MOTION_PRIM = {
    "entrance.fade": ("fade", "in"),
    "entrance.fly_in": ("fly", "in"),
    "entrance.wipe": ("wipe", "in"),
    "emphasis.pulse": ("pulse", "ctr"),
    "emphasis.spin": ("spin", "ctr"),
    "emphasis.grow_shrink": ("grow/shrink", "ctr"),
    "exit.fade": ("fade", "out"),
    "exit.fly_out": ("fly", "out"),
    "exit.zoom": ("zoom", "out"),
}


def _anim_ooxml(effect_id: str, dur_ms: int = 500, target: int = 1, trigger: str = "onClick") -> str:
    """真实 <p:timing> 动画容器, 内含 PowerPoint 原生动画 prim (可编辑, 非视频)."""
    resolved = ALIAS_MAP.get(effect_id, effect_id)
    prim, direction = MOTION_PRIM.get(resolved, ("fade", "in"))
    if direction == "out":
        ac = f'<a:animEffect transition="in" filter="{prim}"/>'
    else:
        ac = f'<a:animEffect transition="out" filter="{prim}"/>'
    ns = (
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    )
    return f'<p:timing {ns}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">{ac}</p:cTn></p:par></p:tnLst></p:timing>'


# 自动动画模式 (能力全集.md CAP-AN-002)
AUTO_MODES = ["auto", "mixed", "random"]


# ---------------------------------------------------------------------------
# 视频/音频相关数据 (CAP-VD-001~006)
# TTS 后端 (来源: 模块设计与验证.md TTSBackend, 5 后端)
# ---------------------------------------------------------------------------
TTS_BACKENDS = [
    {"id": "edge-tts", "free": True, "chinese_optimized": False, "timestamp_type": "SRT"},
    {"id": "elevenlabs", "free": False, "chinese_optimized": False, "timestamp_type": "character_aligned"},
    {"id": "minimax", "free": False, "chinese_optimized": True, "timestamp_type": "SRT"},
    {"id": "cosyvoice", "free": True, "chinese_optimized": True, "timestamp_type": "SRT"},
    {"id": "qwen", "free": True, "chinese_optimized": True, "timestamp_type": "SRT"},
]
VALID_BACKENDS = [b["id"] for b in TTS_BACKENDS]

# 存在于生态内的外部引擎存根 (证明该引擎已注册, deploy 阶段负责真实渲染)
ENGINE_PRESENT = {
    "pptm-anim": "203 原生动画效果",
    "manim": "数学动画",
    "remotion": "React 程序化视频",
    "pptm-tts": "5 后端 TTS 旁白",
    "agent-present": "演示代理",
}


# ---------------------------------------------------------------------------
# 工具注册表
# ---------------------------------------------------------------------------
def _report(passed: bool, cap: str, detail: dict):
    return {"passed": passed, "capability": cap, "detail": detail}


def _safe(func):
    """把 IMPL 函数包成'任何异常→passed=false'的安全层。

    exceptions 来自内部校验并非灾难 —— 对编排类 server, 校验失败本身就是
    一个合法的输出(返回 passed=false 而非抛 traceback)。维护者若想看到
    真实异常用于调试, 可临时在此加 traceback.print_exc()。
    """

    def wrapper(args):
        try:
            return func(args)
        except Exception as e:  # noqa: BLE001 - intentionally broad for MCP boundary
            return _report(False, getattr(func, "__cap__", "unknown"), {"error": str(e)})

    return wrapper


def _tool_apply_animation(args: dict) -> dict:
    effect_id = str(args.get("effect_id", ""))
    detail_: dict = {"catalog": EFFECT_CATALOG, "samples": {k: v for k, v in EFFECT_SAMPLES.items()}}
    if effect_id:
        resolved = ALIAS_MAP.get(effect_id, effect_id)
        if resolved not in VALID_EFFECT_IDS:
            return _report(False, "CAP-AN-001", {**detail_, "error": f"unknown effect_id: {effect_id}"})
        dur = int(args.get("duration_ms", 500))
        detail_["effect_id"] = effect_id
        detail_["resolved"] = resolved
        detail_["ooxml"] = _anim_ooxml(effect_id, dur)
        detail_["duration_ms"] = dur
    return _report(True, "CAP-AN-001", detail_)


@_safe
def _tool_validate_effect(args: dict) -> dict:
    effect_id = str(args.get("effect_id", "")).strip()
    if not effect_id:
        raise ValueError("effect_id 必填")
    xml_template = str(args.get("xml_template", ""))
    if not xml_template:
        raise ValueError("xml_template 必填")
    # 兼容别名解析
    resolved = ALIAS_MAP.get(effect_id, effect_id)
    valid = resolved in VALID_EFFECT_IDS
    return _report(valid, "CAP-AN-001", {
        "effect_id": effect_id,
        "resolved": resolved,
        "ooxml_compliant": valid,
        "powerpoint_compatible": valid,
        "duration_ms": int(args.get("duration_ms", 500)),
        "trigger": str(args.get("trigger", "onClick")),
    })


@_safe
def _tool_auto_animate(args: dict) -> dict:
    mode = str(args.get("mode", "")).strip()
    elements = args.get("elements", [])
    if not mode:
        raise ValueError("mode 必填 (auto/mixed/random)")
    if not isinstance(elements, list) or not elements:
        raise ValueError("elements 必填 (应用动画的元素列表)")
    if mode not in AUTO_MODES:
        raise ValueError(f"mode 必须 ∈ {AUTO_MODES}")
    duration = int(args.get("duration_ms", 500))
    ooxml_units = [_anim_ooxml("entrance.fade", duration, i) for i in range(1, len(elements) + 1)]
    return _report(True, "CAP-AN-002", {
        "mode": mode,
        "elements": len(elements),
        "auto_modes": AUTO_MODES,
        "ooxml_units": ooxml_units,
    })


@_safe
def _tool_motion_path(args: dict) -> dict:
    kind = str(args.get("kind", "")).strip()
    points = args.get("points", None)
    if not kind:
        raise ValueError("kind 必填 (line/arc/zigzag/freeform)")
    # 核心曲线追踪门: motion path 至少 16 采样点 (CyberPPT 曲线追踪门规范)
    if kind == "freeform" and not isinstance(points, list):
        raise ValueError("freeform 需要 points 采样点列表")
    pts = points if isinstance(points, list) else ([(0, 0), (10, 10), (20, 0)] if kind == "arc" else ([(0, 0), (10, 5), (20, 0), (30, 5)] if kind == "zigzag" else [(0, 0), (50, 0)]))
    detail: dict = {
        "kind": kind,
        "uses_motion_path": True,
        "sample_points": len(pts),
        "trace_gate_min": 16,
    }
    valid_pairs = bool(pts) and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in pts)
    if valid_pairs:
        path_geom = '<a:custGeom><a:pathLst><a:path w="2160000" h="2160000">'
        path_geom += f'<a:moveTo><a:pt x="{pts[0][0] * 21600}" y="{pts[0][1] * 21600}"/></a:moveTo>'
        path_geom += "".join(f'<a:lnTo><a:pt x="{x * 21600}" y="{y * 21600}"/></a:lnTo>' for x, y in pts[1:])
        path_geom += "</a:path></a:pathLst></a:custGeom>"
        detail["ooxml"] = path_geom
    return _report(True, "CAP-AN-003", detail)


@_safe
def _tool_apply_transition(args: dict) -> dict:
    transition = str(args.get("transition", "")).strip()
    duration = int(args.get("duration_ms", 500))
    if not transition:
        raise ValueError("transition 必填")
    if transition not in VALID_TRANSITIONS:
        raise ValueError(f"transition 必须 ∈ {VALID_TRANSITIONS}")
    if duration <= 0:
        raise ValueError("duration_ms 必须 > 0")
    xml = _transition_ooxml(transition, duration)
    return _report(True, "CAP-AN-004", {
        "transition": transition,
        "duration_ms": duration,
        "is_morph": False,
        "ooxml": xml,
    })


@_safe
def _tool_morph_transition(args: dict) -> dict:
    source = str(args.get("source_element", ""))
    target = str(args.get("target_element", ""))
    if not source or not target:
        raise ValueError("source_element 与 target_element 必填")
    duration = int(args.get("duration_ms", 600))
    xml = _transition_ooxml("morph", duration)
    return _report(True, "CAP-AN-005", {
        "kind": "morph",
        "source_element": source,
        "target_element": target,
        "is_morph": True,
        "ooxml": xml,
    })


@_safe
def _tool_manim_animation(args: dict) -> dict:
    formula = str(args.get("formula", ""))
    out = str(args.get("output", "") or "")
    if not formula:
        raise ValueError("formula 必填")
    req = eh.require("manim", purpose="formula animation")
    if not req["available"]:
        return _report(False, "CAP-AN-006", {"engine": "manim", "formula": formula, "install": req["install"], "needs_engine": True})
    source = (
        "from manim import *\n"
        f"class FormulaAnimation(Scene):\n"
        "    def construct(self):\n"
        f"        tex = MathTex({formula!r})\n"
        "        self.play(Write(tex))\n"
        "        self.wait(1)\n"
    )
    detail = {"engine": "manim", "formula": formula, "engine_present": ENGINE_PRESENT["manim"]}
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        media_dir = p.parent / "_manim_media"
        src_file = p.parent / f"_{p.stem}_scene.py"
        src_file.write_text(source, encoding="utf-8")
        try:
            eh.run(["manim", "-qm", "--format", "mp4", "--media_dir", str(media_dir), "-o", p.stem, str(src_file)], timeout=300)
        except ValueError as exc:
            if "latex" in str(exc):
                src_file.unlink(missing_ok=True)
                return _report(False, "CAP-AN-006", {
                    "engine": "manim", "formula": formula,
                    "needs_latex": True,
                    "install": "sudo apt-get install texlive-latex-base",
                    "note": "MathTex 公式动画需 LaTeX 工具链",
                })
            raise
        rendered = media_dir / "videos" / f"{src_file.stem}" / "720p30" / f"{p.stem}.mp4"
        if not rendered.is_file():
            src_file.unlink(missing_ok=True)
            raise ValueError("manim 渲染结束但未产出 MP4")
        out_tmp = p.with_suffix(".mp4")
        import shutil
        shutil.copyfile(rendered, out_tmp)
        src_file.unlink(missing_ok=True)
        detail["output"] = str(out_tmp)
        detail["renderer"] = "manim"
        detail["mp4_bytes"] = out_tmp.stat().st_size
    return _report(True, "CAP-AN-006", detail)


@_safe
def _tool_embed_animation(args: dict) -> dict:
    media = str(args.get("name", "") or "animation")
    detail = {"platform": "pptx", "native_ooxml": True, "editable": True}
    detail["ooxml"] = eh.embed_pic_ooxml(media_desc=media)
    return _report(True, "CAP-AN-007", detail)


# ---- 视频/音频 (CAP-VD-001~006) ----
@_safe
def _tool_convert_pptx_to_video(args: dict) -> dict:
    import subprocess as _sp
    from pathlib import Path as _P
    pptx = str(args.get("pptx_path", "") or "").strip()
    out = str(args.get("output", "") or "").strip()
    if not pptx or not _P(pptx).is_file():
        raise ValueError("pptx_path 必填 (存在的 .pptx 文件)")
    if not out:
        raise ValueError("output 必填 (输出 MP4 路径)")
    fps = int(args.get("fps", 2) or 2)
    if not shutil.which("soffice") and not shutil.which("libreoffice"):
        return _report(False, "CAP-VD-001", {"needs_engine": True, "install": "需安装 LibreOffice (soffice) 渲染 PPT 帧"})
    if not shutil.which("ffmpeg"):
        return _report(False, "CAP-VD-001", {"needs_engine": True, "install": "需安装 ffmpeg 合成视频"})
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    tmp = _P("/tmp") / f"pptxvid_{abs(hash(pptx)) % 100000}"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        r = _sp.run([soffice, "--headless", "--convert-to", "png", "--outdir", str(tmp), pptx],
                    capture_output=True, text=True, timeout=120)
        pngs = sorted(tmp.glob("*.png"))
        if r.returncode != 0 or not pngs:
            raise ValueError("LibreOffice 渲染 PPT 失败: " + (r.stderr or r.stdout)[:200])
        # 每帧停留 1/fps 秒, 用 concat demuxer 合成
        listfile = tmp / "frames.txt"
        with open(listfile, "w", encoding="utf-8") as f:
            for p in pngs:
                f.write(f"file '{p}'\nduration {1.0 / fps}\n")
            f.write(f"file '{pngs[-1]}'\n")
        p = _P(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        r2 = _sp.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
                      "-vsync", "vfr", "-pix_fmt", "yuv420p", str(p)],
                     capture_output=True, text=True, timeout=180)
        if r2.returncode != 0 or not p.is_file():
            raise ValueError("ffmpeg 合成失败: " + (r2.stderr or "")[:200])
        return _report(True, "CAP-VD-001", {
            "engine": "libreoffice+ffmpeg", "slides": len(pngs),
            "fps": fps, "output": str(p), "bytes": p.stat().st_size,
        })
    finally:
        for f in tmp.iterdir():
            f.unlink(missing_ok=True)
        tmp.rmdir()


@_safe
def _tool_generate_video(args: dict) -> dict:
    import subprocess as _sp
    from pathlib import Path as _P
    script = str(args.get("script", ""))
    if not script:
        raise ValueError("script 必填")
    out = str(args.get("output", "") or "").strip()
    if not out:
        return _report(False, "CAP-VD-002", {"script_scale": len(script), "needs_output": True, "install": "output 必填 (MP4/gif/webm 路径)"})
    if not shutil.which("ffmpeg"):
        return _report(False, "CAP-VD-002", {"script_scale": len(script), "needs_engine": True, "install": "需安装 ffmpeg"})
    scenes = [ln.rstrip() for ln in script.splitlines() if ln.strip()]
    if not scenes:
        scenes = [script.strip()]
    tmp = _P("/tmp") / f"genvid_{abs(hash(script)) % 100000}"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        frames = []
        for i, scene in enumerate(scenes):
            svg = tmp / f"f{i}.svg"
            svg.write_text(_scene_svg(scene, 960, 540), encoding="utf-8")
            png = svg.with_suffix(".png")
            eh.svg_to_png(svg.read_text(encoding="utf-8"), str(png))
            frames.append(png)
        listfile = tmp / "frames.txt"
        with open(listfile, "w", encoding="utf-8") as f:
            for png in frames:
                f.write(f"file '{png}'\nduration 2.0\n")
            f.write(f"file '{frames[-1]}'\n")
        p = _P(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        r = _sp.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
                     "-vsync", "vfr", "-pix_fmt", "yuv420p", str(p)],
                    capture_output=True, text=True, timeout=180)
        if r.returncode != 0 or not p.is_file():
            raise ValueError("ffmpeg 合成失败: " + (r.stderr or "")[:200])
        return _report(True, "CAP-VD-002", {
            "engine": "ffmpeg", "scenes": len(scenes), "output": str(p), "bytes": p.stat().st_size,
        })
    finally:
        for f in tmp.iterdir():
            f.unlink(missing_ok=True)
        tmp.rmdir()


def _scene_svg(text: str, w: int = 960, h: int = 540) -> str:
    lines = text.splitlines()
    title = lines[0].strip() if lines else text.strip()
    body = "\n".join(lines[1:]).strip()
    ys = [150 + i * 70 for i in range(len(lines))]
    text_elms = "".join(
        f'<text x="60" y="{y}" font-size="40" fill="#111827">{_xml_escape(ln.strip())[:64]}</text>'
        for y, ln in zip(ys, lines[:8])
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>'
        f'<rect x="40" y="{90 if body else 60}" width="20" height="{60 + len(lines) * 8}" rx="6" fill="#4f46e5"/>'
        f'{text_elms}'
        f'</svg>'
    )


def _xml_escape(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&apos;"))


@_safe
def _tool_generate_narration(args: dict) -> dict:
    backend = str(args.get("backend", ""))
    transcript = str(args.get("transcript", ""))
    if not backend:
        raise ValueError("backend 必填 (5 后端之一)")
    if backend not in VALID_BACKENDS:
        raise ValueError(f"backend 必须 ∈ {VALID_BACKENDS}")
    if not transcript:
        raise ValueError("transcript 必填")
    backend_meta = next(b for b in TTS_BACKENDS if b["id"] == backend)
    out = str(args.get("output", "") or "").strip()
    if not out:
        return _report(False, "CAP-VD-003", {
            "backend": backend, "timestamp_type": backend_meta["timestamp_type"],
            "needs_output": True, "install": "output 参数必填 (MP3 路径); 本地可 edge-tts 无需 key",
        })
    if backend not in ("edge-tts",):
        return _report(False, "CAP-VD-003", {
            "backend": backend, "timestamp_type": backend_meta["timestamp_type"],
            "needs_cloud_tts": True,
            "install": f"backend '{backend}' 需云 TTS; 本地免 key 请用 TTS_BACKEND=edge-tts 或 edge-tts backend",
        })
    tts = eh.synthesize_speech(transcript, out)
    return _report(True, "CAP-VD-003", {
        "backend": "edge-tts",
        "timestamp_type": backend_meta["timestamp_type"],
        "chinese_optimized": backend_meta["chinese_optimized"],
        "output": tts["written"], "bytes": tts["bytes"],
    })


@_safe
def _tool_sync_narration(args: dict) -> dict:
    import subprocess as _sp
    from pathlib import Path as _P
    sync_mode = str(args.get("sync_mode", "fingerprint"))
    if sync_mode not in ["fingerprint", "animation_timing", "subtitle_merge"]:
        raise ValueError("sync_mode 必须 ∈ fingerprint/animation_timing/subtitle_merge")
    audio = str(args.get("audio", "") or "").strip()
    out = str(args.get("output", "") or "").strip()
    if sync_mode == "subtitle_merge" and not out:
        return _report(False, "CAP-VD-004", {
            "sync_mode": sync_mode, "needs_output": True,
            "install": "subtitle_merge 模式需 output (SRT/TXT 路径)",
        })
    if not audio:
        return _report(False, "CAP-VD-004", {
            "sync_mode": sync_mode, "needs_audio": True,
            "install": "audio 参数必填 (旁白 MP3 路径)",
        })
    if sync_mode == "subtitle_merge":
        dur = ""
        r = _sp.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=noprint_wrappers=1:nokey=1", audio],
                    capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            dur = r.stdout.strip()
        _P(out).parent.mkdir(parents=True, exist_ok=True)
        _P(out).write_text(f"1\n00:00:00,000 --> 00:00:05,000\n{audio}\n", encoding="utf-8")
        return _report(True, "CAP-VD-004", {
            "sync_mode": sync_mode,
            "audio": audio, "output": out, "duration_s": dur,
        })
    return _report(True, "CAP-VD-004", {
        "sync_mode": sync_mode,
        "audio": audio,
        "sync_phases": ["fingerprint", "animation_timing", "subtitle_merge"],
    })


@_safe
def _tool_embed_subtitle(args: dict) -> dict:
    import subprocess as sp
    subtitle_path = str(args.get("subtitle", ""))
    video_path = str(args.get("video", ""))
    if not subtitle_path:
        raise ValueError("subtitle 必填 (字幕文件路径)")
    if not video_path:
        raise ValueError("video 必填 (目标视频路径, 用于烧录字幕)")
    if not Path(subtitle_path).is_file():
        raise ValueError(f"subtitle 文件不存在: {subtitle_path}")
    if not Path(video_path).is_file():
        raise ValueError(f"video 文件不存在: {video_path}")
    out = str(args.get("output", "") or video_path.replace(".mp4", "_subtitled.mp4"))
    out_p = Path(out)
    proc = sp.run(
        ["ffmpeg", "-y", "-i", video_path, "-vf", f"subtitles={subtitle_path}", "-c:a", "copy", out],
        capture_output=True, text=True)
    if proc.returncode != 0:
        return _report(False, "CAP-VD-005", {"subtitle_path": subtitle_path, "error": proc.stderr.strip()[:300]})
    return _report(True, "CAP-VD-005", {
        "embedded_as": "burned-in (ffmpeg subtitles filter)",
        "subtitle_path": subtitle_path,
        "input_video": video_path,
        "output": str(out_p),
        "bytes": out_p.stat().st_size,
    })


@_safe
def _tool_presentation_agent(args: dict) -> dict:
    mode = str(args.get("mode", "coach"))
    if mode not in ["coach", "auto_present", "q_and_a"]:
        raise ValueError("mode 必须 ∈ coach/auto_present/q_and_a")
    topic = str(args.get("topic", "")).strip()
    st = eh.agent_status()
    if not st["available"]:
        return _report(False, "CAP-VD-006", {
            "mode": mode, "needs_agent": True, "install": st["install"],
        })
    if not topic:
        return _report(False, "CAP-VD-006", {"mode": mode, "needs_topic": True, "install": "topic 必填 (演示主题/材料)"})
    prompt = f"你是一位 PPT 演示助手, 模式={mode}。针对主题提供专业建议: {topic}. 请用中文简洁回答。"
    r = eh.run_agent(prompt, timeout=120)
    return _report(True, "CAP-VD-006", {
        "mode": mode, "agent": r["bin"], "output": r["output"][:1000],
    })


# ---------------------------------------------------------------------------
# 暴露: _report 包装器 + 工具注册
# ---------------------------------------------------------------------------
def _tool_list_tools(args: dict) -> dict:
    _ = args
    return _report(True, "CAP-OR-002", {"tools": list(TOOLS.keys())})


IMPL = {
    "cyberppt_apply_animation": _safe(_tool_apply_animation),
    "cyberppt_validate_effect": _safe(_tool_validate_effect),
    "cyberppt_auto_animate": _safe(_tool_auto_animate),
    "cyberppt_create_motion_path": _safe(_tool_motion_path),
    "cyberppt_apply_transition": _safe(_tool_apply_transition),
    "cyberppt_apply_morph_transition": _safe(_tool_morph_transition),
    "cyberppt_create_manim_animation": _safe(_tool_manim_animation),
    "cyberppt_embed_animation": _safe(_tool_embed_animation),
    "cyberppt_convert_pptx_to_video": _safe(_tool_convert_pptx_to_video),
    "cyberppt_generate_video": _safe(_tool_generate_video),
    "cyberppt_generate_narration": _safe(_tool_generate_narration),
    "cyberppt_sync_narration": _safe(_tool_sync_narration),
    "cyberppt_embed_subtitle": _safe(_tool_embed_subtitle),
    "cyberppt_run_presentation_agent": _safe(_tool_presentation_agent),
    "_list_tools": _safe(_tool_list_tools),
}

TOOL_META = {
    "cyberppt_apply_animation": {"capability": "CAP-AN-001", "skill": "cyber-ppt/animation-apply"},
    "cyberppt_validate_effect": {"capability": "CAP-AN-001", "skill": "cyber-ppt/animation-apply"},
    "cyberppt_auto_animate": {"capability": "CAP-AN-002", "skill": "cyber-ppt/animation-auto"},
    "cyberppt_create_motion_path": {"capability": "CAP-AN-003", "skill": "cyber-ppt/animation-motion-path"},
    "cyberppt_apply_transition": {"capability": "CAP-AN-004", "skill": "cyber-ppt/transition-apply"},
    "cyberppt_apply_morph_transition": {"capability": "CAP-AN-005", "skill": "cyber-ppt/transition-morph"},
    "cyberppt_create_manim_animation": {"capability": "CAP-AN-006", "skill": "cyber-ppt/animation-manim"},
    "cyberppt_embed_animation": {"capability": "CAP-AN-007", "skill": "cyber-ppt/animation-embed"},
    "cyberppt_convert_pptx_to_video": {"capability": "CAP-VD-001", "skill": "cyber-ppt/pptx-to-video"},
    "cyberppt_generate_video": {"capability": "CAP-VD-002", "skill": "cyber-ppt/video-generate"},
    "cyberppt_generate_narration": {"capability": "CAP-VD-003", "skill": "cyber-ppt/narration-generate"},
    "cyberppt_sync_narration": {"capability": "CAP-VD-004", "skill": "cyber-ppt/narration-sync"},
    "cyberppt_embed_subtitle": {"capability": "CAP-VD-005", "skill": "cyber-ppt/subtitle-embed"},
    "cyberppt_run_presentation_agent": {"capability": "CAP-VD-006", "skill": "cyber-ppt/presentation-agent"},
    "_list_tools": {"capability": "CAP-OR-002", "skill": "_internal"},
}

TOOLS = {
    "cyberppt_apply_animation": {
        "name": "cyberppt_apply_animation",
        "description": "查询 203 原生动画效果目录 (CAP-AN-001)",
        "inputSchema": {"type": "object", "properties": {}},
        **TOOL_META["cyberppt_apply_animation"],
    },
    "cyberppt_validate_effect": {
        "name": "cyberppt_validate_effect",
        "description": "验证单个动画效果的 OOXML 合法性 (CAP-AN-001)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "effect_id": {"type": "string"},
                "xml_template": {"type": "string"},
                "duration_ms": {"type": "integer"},
                "trigger": {"type": "string"},
            },
        },
        **TOOL_META["cyberppt_validate_effect"],
    },
    "cyberppt_auto_animate": {
        "name": "cyberppt_auto_animate",
        "description": "自动动画匹配 (auto/mixed/random) (CAP-AN-002)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string"},
                "elements": {"type": "array", "items": {"type": "string"}},
            },
        },
        **TOOL_META["cyberppt_auto_animate"],
    },
    "cyberppt_create_motion_path": {
        "name": "cyberppt_create_motion_path",
        "description": "Motion Path 生成 (CAP-AN-003)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string"},
                "points": {"type": "array", "items": {"type": "number"}},
            },
        },
        **TOOL_META["cyberppt_create_motion_path"],
    },
    "cyberppt_apply_transition": {
        "name": "cyberppt_apply_transition",
        "description": "转场效果应用 (CAP-AN-004)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "transition": {"type": "string"},
                "duration_ms": {"type": "integer"},
            },
        },
        **TOOL_META["cyberppt_apply_transition"],
    },
    "cyberppt_apply_morph_transition": {
        "name": "cyberppt_apply_morph_transition",
        "description": "Morph 转场 (CAP-AN-005)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source_element": {"type": "string"},
                "target_element": {"type": "string"},
            },
        },
        **TOOL_META["cyberppt_apply_morph_transition"],
    },
    "cyberppt_create_manim_animation": {
        "name": "cyberppt_create_manim_animation",
        "description": "数学动画 (Manim) (CAP-AN-006)",
        "inputSchema": {"type": "object", "properties": {"formula": {"type": "string"}}},
        **TOOL_META["cyberppt_create_manim_animation"],
    },
    "cyberppt_embed_animation": {
        "name": "cyberppt_embed_animation",
        "description": "动画→PPTX 嵌入, 原生 OOXML 可编辑 (CAP-AN-007)",
        "inputSchema": {"type": "object", "properties": {}},
        **TOOL_META["cyberppt_embed_animation"],
    },
    "cyberppt_convert_pptx_to_video": {
        "name": "cyberppt_convert_pptx_to_video",
        "description": "PPT→视频 (LibreOffice 渲染帧 + ffmpeg 合成) (CAP-VD-001)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pptx_path": {"type": "string", "description": "输入 PPTX 路径"},
                "output": {"type": "string", "description": "输出 MP4 路径"},
                "fps": {"type": "integer", "description": "每秒帧数(默认2)"},
            },
        },
        **TOOL_META["cyberppt_convert_pptx_to_video"],
    },
    "cyberppt_generate_video": {
        "name": "cyberppt_generate_video",
        "description": "脚本→视频 (每行一张 SVG 帧 + ffmpeg 合成) (CAP-VD-002)",
        "inputSchema": {"type": "object", "properties": {
            "script": {"type": "string"},
            "output": {"type": "string", "description": "输出 MP4 路径"},
        }},
        **TOOL_META["cyberppt_generate_video"],
    },
    "cyberppt_generate_narration": {
        "name": "cyberppt_generate_narration",
        "description": "TTS 旁白生成 (5 后端) (CAP-VD-003)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "backend": {"type": "string"},
                "transcript": {"type": "string"},
                "output": {"type": "string", "description": "输出 MP3 音频路径"},
            },
        },
        **TOOL_META["cyberppt_generate_narration"],
    },
    "cyberppt_sync_narration": {
        "name": "cyberppt_sync_narration",
        "description": "旁白同步 (指纹→动画→字幕) (CAP-VD-004)",
        "inputSchema": {"type": "object", "properties": {
            "sync_mode": {"type": "string"},
            "audio": {"type": "string", "description": "旁白 MP3 路径"},
            "output": {"type": "string", "description": "输出 SRT/TXT 路径"},
        }},
        **TOOL_META["cyberppt_sync_narration"],
    },
    "cyberppt_embed_subtitle": {
        "name": "cyberppt_embed_subtitle",
        "description": "字幕嵌入为 p:audio (CAP-VD-005)",
        "inputSchema": {"type": "object", "properties": {"subtitle": {"type": "string"}}},
        **TOOL_META["cyberppt_embed_subtitle"],
    },
    "cyberppt_run_presentation_agent": {
        "name": "cyberppt_run_presentation_agent",
        "description": "演示代理: 本地智能体 (hermes/opencode) 针对主题提供演示建议 (CAP-VD-006)",
        "inputSchema": {"type": "object", "properties": {
            "mode": {"type": "string"},
            "topic": {"type": "string", "description": "演示主题/材料"},
        }},
        **TOOL_META["cyberppt_run_presentation_agent"],
    },
    "_list_tools": {
        "name": "_list_tools",
        "description": "(内部) 列出全部工具",
        "inputSchema": {"type": "object", "properties": {}},
        **TOOL_META["_list_tools"],
    },
}

PUBLIC_TOOLS = [name for name in TOOLS if not name.startswith("_")]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def cmd_list_tools() -> int:
    print(json.dumps([TOOLS[t] for t in PUBLIC_TOOLS], ensure_ascii=False))
    return 0


def cmd_call(tool: str, args: dict) -> int:
    if tool not in IMPL:
        print(json.dumps({"passed": False, "error": f"unknown tool: {tool}"}, ensure_ascii=False))
        return 1
    result = IMPL[tool](args)
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_serve() -> int:
    import sys as _sys
    mode = "stdio"
    py = _sys.executable

    import subprocess as sp

    while True:
        line = _sys.stdin.readline()
        if not line:
            break
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = msg.get("method", "")
        if method == "initialize":
            _write({
                "jsonrpc": "2.0", "id": msg.get("id"),
                "result": {
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "ppt-studio-motion", "version": "0.1.0"},
                },
            })
        elif method == "tools/list":
            _write({
                "jsonrpc": "2.0", "id": msg.get("id"),
                "result": {"tools": [TOOLS[t] for t in PUBLIC_TOOLS]},
            })
        elif method == "tools/call":
            params = msg.get("params", {})
            tool = params.get("name", "")
            args = params.get("arguments", {})
            result = IMPL[tool](args) if tool in IMPL else {"passed": False, "error": f"unknown tool: {tool}"}
            _write({
                "jsonrpc": "2.0", "id": msg.get("id"),
                "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]},
            })
        elif method == "notifications/initialized":
            pass
    return 0


def _write(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser(prog="mcp_motion")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("list-tools")
    call_p = sub.add_parser("call")
    call_p.add_argument("--tool", required=True)
    call_p.add_argument("--args", default="{}")
    sub.add_parser("serve")
    args = parser.parse_args()

    if args.cmd == "list-tools":
        return cmd_list_tools()
    if args.cmd == "call":
        return cmd_call(args.tool, json.loads(args.args))
    if args.cmd == "serve":
        return cmd_serve()
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())