# -*- coding: utf-8 -*-
"""素材分析：ffmpeg 读时长/分辨率并抽帧，供多模态模型“看懂画面”。

发布版只内置一个 ffmpeg.exe，不用 ffprobe，减小单文件体积。
"""
import base64
import os
import re
import shutil
import subprocess
import sys

_BUNDLE = getattr(sys, "_MEIPASS", None)
if _BUNDLE:
    _bundled = os.path.join(_BUNDLE, "ffmpeg.exe")
    FFMPEG = _bundled if os.path.exists(_bundled) else (shutil.which("ffmpeg") or "ffmpeg")
else:
    FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif", ".heic"}
VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".m4v", ".webm"}


def kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    return "other"


def _run(cmd, timeout=60):
    try:
        return subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return None


def _seconds(text):
    """把 00:01:23.45 转成秒。"""
    try:
        parts = text.split(":")
        return (int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2]))
    except Exception:
        return 0.0


def probe(path):
    """用 ffmpeg -i 的 stderr 解析时长、分辨率、帧率。"""
    if kind_of(path) == "image":
        return {"duration": 0.0, "width": 0, "height": 0, "fps": 0, "kind": "image"}
    info = {"duration": 0.0, "width": 0, "height": 0, "fps": 0, "kind": "video"}
    result = _run([FFMPEG, "-hide_banner", "-i", path], 30)
    if result is None:
        return info
    text = result.stderr or result.stdout or ""
    m = re.search(r"Duration:\s*(\d+:\d+:\d+\.?\d*)", text)
    if m:
        info["duration"] = _seconds(m.group(1))
    m = re.search(r"[Vv]ideo:.*?(\d{2,5})x(\d{2,5})", text)
    if m:
        info["width"], info["height"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?)\s*fps", text)
    if m:
        try:
            info["fps"] = round(float(m.group(1)), 2)
        except ValueError:
            pass
    return info


def extract_frames(path, out_dir, max_frames=6):
    """从视频均匀抽帧，图片直接缩放一帧。返回 [(路径, 秒数), ...]。"""
    os.makedirs(out_dir, exist_ok=True)
    kind = kind_of(path)
    frames = []
    if kind == "image":
        target = os.path.join(out_dir, "still.jpg")
        cmd = [FFMPEG, "-y", "-loglevel", "error", "-i", path,
               "-vf", "scale=512:-2", "-frames:v", "1", target]
        result = _run(cmd, 45)
        if result is not None and os.path.exists(target):
            return [(target, 0)]
        return []
    duration = probe(path).get("duration") or 0
    if duration <= 0:
        target = os.path.join(out_dir, "still.jpg")
        result = _run([FFMPEG, "-y", "-loglevel", "error", "-i", path,
                       "-vf", "scale=512:-2", "-frames:v", "1", target], 45)
        if result is not None and os.path.exists(target):
            return [(target, 0)]
        return []
    step = duration / (max_frames + 1)
    for i in range(max_frames):
        moment = step * (i + 1)
        if moment >= duration:
            break
        target = os.path.join(out_dir, "f%02d_%03ds.jpg" % (i + 1, int(moment)))
        cmd = [
            FFMPEG, "-y", "-loglevel", "error",
            "-ss", "%.2f" % moment, "-i", path,
            "-vf", "scale=512:-2", "-frames:v", "1", "-q:v", "5", target,
        ]
        result = _run(cmd, 45)
        if result is not None and os.path.exists(target) and os.path.getsize(target) > 0:
            frames.append((target, moment))
    return frames


def encode_images(items):
    """items: [(path, seconds), ...] -> OpenAI 兼容 image_url 部件列表。"""
    result = []
    for item in items:
        if isinstance(item, (tuple, list)):
            path, moment = item
        else:
            path, moment = item, None
        if not os.path.exists(path):
            continue
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode("ascii")
        label = "画面 %.1f 秒" % moment if moment is not None else "画面"
        result.append({
            "type": "image_url",
            "image_url": {"url": "data:image/jpeg;base64," + data, "detail": "low"},
            "_label": label,
        })
    return result


def media_summary(items):
    """给模型看的素材清单文本。"""
    lines = []
    for it in items:
        info = probe(it["path"])
        lines.append(
            "- %s（原文件 %s，类型 %s，时长 %.1f 秒，%dx%d，%.2f fps）" % (
                it["name"], it.get("origin", ""), it.get("kind", ""),
                info["duration"], info["width"], info["height"], info["fps"],
            )
        )
    return "\n".join(lines) or "（未导入素材）"
