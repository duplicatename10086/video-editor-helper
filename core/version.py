# -*- coding: utf-8 -*-
"""版本与更新检查。发布时用 build_release.py 自动升级 VERSION。"""
import json
import urllib.request

VERSION = "1.3.2"
APP_NAME = "剪辑辅助"

# 更新清单地址：留空则只做本地版本显示。
# 清单格式（UTF-8 JSON）：
# {"version": "1.2.0", "url": "https://example.com/剪辑辅助.exe", "notes": "本次更新说明"}
UPDATE_URL = ""


def compare(a, b):
    """比较版本号，返回 1/a新 0/相等 -1/a旧。"""
    def parse(v):
        try:
            return tuple(int(x) for x in str(v).strip().lstrip("v").split("."))
        except Exception:
            return (0,)
    pa, pb = parse(a), parse(b)
    return (pa > pb) - (pa < pb)


def check_update(url=None, timeout=10):
    """读取更新清单，返回 dict 或抛异常。"""
    target = (url or UPDATE_URL or "").strip()
    if not target:
        return {"available": False, "reason": "未配置更新地址"}
    req = urllib.request.Request(target, headers={"User-Agent": "JianjiAssistant/" + VERSION})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", "replace"))
    latest = data.get("version", "")
    return {
        "available": bool(latest) and compare(latest, VERSION) > 0,
        "version": latest,
        "url": data.get("url", ""),
        "notes": data.get("notes", ""),
        "current": VERSION,
    }
