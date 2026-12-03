# -*- coding: utf-8 -*-
"""草稿箱：非 C 盘归档、主题+辅助方案命名、重名后缀、七步模板文件。"""
import json
import os
import re
import shutil
from datetime import datetime

from . import config

STEPS = [
    ("theme", "主题.md"),
    ("effect", "辅助参考模板.md"),
    ("audio", "辅助音频模板.md"),
    ("material", "辅助素材模板.md"),
    ("text", "辅助文本模板.md"),
    ("fx", "辅助特效转场模板.md"),
    ("final", "最终方案.md"),
]
STEP_LABELS = ["主题", "效果", "音频", "素材", "文本", "特效转场", "最终文档"]


def _safe_name(text):
    text = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", str(text)).strip()
    return text[:60] or "未命名"


def ensure_root(cfg=None):
    cfg = cfg or config.load_config()
    root = cfg.get("draft_root") or config.default_draft_root()
    os.makedirs(root, exist_ok=True)
    return root


def project_path(name):
    return os.path.join(ensure_root(), name)


def meta_path(name):
    return os.path.join(project_path(name), "meta.json")


def _write_meta(name, meta):
    path = meta_path(name)
    meta["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def read_meta(name):
    try:
        with open(meta_path(name), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def create_project(theme, platform="剪映"):
    root = ensure_root()
    theme = _safe_name(theme)
    base = theme + "+辅助方案"
    name = base
    n = 1
    while os.path.exists(os.path.join(root, name)):
        name = "%s%d" % (base, n)
        n += 1
    folder = os.path.join(root, name)
    os.makedirs(os.path.join(folder, "media"), exist_ok=True)
    os.makedirs(os.path.join(folder, "frames"), exist_ok=True)
    meta = {
        "theme": theme,
        "folder": name,
        "platform": platform,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "current_step": 0,
        "completed": [],
        "media": [],
        "music": [],
    }
    _write_meta(name, meta)
    return name


def list_projects():
    root = ensure_root()
    items = []
    if not os.path.isdir(root):
        return items
    for name in os.listdir(root):
        if not os.path.isdir(os.path.join(root, name)):
            continue
        meta = read_meta(name)
        items.append({
            "name": name,
            "theme": meta.get("theme", ""),
            "created_at": meta.get("created_at", ""),
            "updated_at": meta.get("updated_at", ""),
            "current_step": meta.get("current_step", 0),
            "completed": meta.get("completed", []),
            "platform": meta.get("platform", "剪映"),
        })
    items.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return items


def step_file(name, key):
    for k, filename in STEPS:
        if k == key:
            return os.path.join(project_path(name), filename)
    raise KeyError(key)


def read_step(name, key):
    path = step_file(name, key)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def save_step(name, key, content, current_step=None):
    path = step_file(name, key)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content or "")
    meta = read_meta(name)
    if current_step is not None:
        meta["current_step"] = int(current_step)
    # 依据「实际非空文件」重算完成状态，避免空文件被误标为已完成
    completed = []
    for k, _filename in STEPS:
        text = read_step(name, k).strip()
        if not text:
            break
        completed.append(k)
    meta["completed"] = completed
    _write_meta(name, meta)


def update_meta(name, **kwargs):
    meta = read_meta(name)
    meta.update(kwargs)
    _write_meta(name, meta)


def clear_steps_after(name, current_index):
    """修改某步骤后，删除其后续步骤文件与记录。"""
    meta = read_meta(name)
    keep = [k for k, _ in STEPS[:current_index + 1]]
    for key, _ in STEPS[current_index + 1:]:
        path = step_file(name, key)
        if os.path.exists(path):
            os.remove(path)
    meta["completed"] = [k for k in meta.get("completed", []) if k in keep]
    meta["current_step"] = int(current_index)
    _write_meta(name, meta)


def clear_current_and_after(name, current_index):
    for key, _ in STEPS[current_index:]:
        path = step_file(name, key)
        if os.path.exists(path):
            os.remove(path)
    meta = read_meta(name)
    meta["completed"] = [k for k in meta.get("completed", []) if k in [x for x, _ in STEPS[:current_index]]]
    meta["current_step"] = max(0, int(current_index) - 1)
    _write_meta(name, meta)


def delete_project(name):
    folder = project_path(name)
    if os.path.isdir(folder):
        shutil.rmtree(folder)
        return True
    return False


def add_media(name, src_path, kind="video"):
    """复制素材到项目 media 目录并命名为 p1、p2……"""
    folder = os.path.join(project_path(name), "media")
    os.makedirs(folder, exist_ok=True)
    meta = read_meta(name)
    items = meta.get("media", [])
    if kind == "music":
        items = meta.get("music", [])
        prefix = "m"
        target_dir = os.path.join(folder, "music")
        os.makedirs(target_dir, exist_ok=True)
    else:
        prefix = "p"
        target_dir = folder
    n = 1
    while any(it.get("name") == "%s%d" % (prefix, n) for it in items):
        n += 1
    label = "%s%d" % (prefix, n)
    ext = os.path.splitext(src_path)[1].lower() or ".bin"
    dst = os.path.join(target_dir, label + ext)
    shutil.copy2(src_path, dst)
    items.append({
        "name": label,
        "path": dst,
        "origin": os.path.basename(src_path),
        "kind": kind,
    })
    if kind == "music":
        meta["music"] = items
    else:
        meta["media"] = items
    _write_meta(name, meta)
    return dst


def export_final(name, content):
    """在桌面生成“主题+辅助方案”文档，同时输出 md 和 txt。"""
    meta = read_meta(name)
    theme = _safe_name(meta.get("theme", name))
    desktop = config.desktop_path()
    base = theme + "+辅助方案"

    def unique_path(ext):
        target = os.path.join(desktop, base + ext)
        n = 1
        while os.path.exists(target):
            target = os.path.join(desktop, "%s%d%s" % (base, n, ext))
            n += 1
        return target

    md_path = unique_path(".md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(content)
    txt_path = unique_path(".txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(content)
    update_meta(name, final_export=md_path, final_export_txt=txt_path)
    return md_path


def _human_steps(name):
    """把六步模板提炼成「一步一步照着做」的人工剪辑指引。"""
    meta = read_meta(name)
    theme = meta.get("theme", name)
    lines = [
        "# %s+辅助方案" % theme,
        "",
        "> 第一部分：人工剪辑指引。按顺序照做即可，不用理解原理。",
        "",
    ]
    labels = {"theme": "定主题", "effect": "定效果", "audio": "配音乐",
              "material": "选素材", "text": "加文字", "fx": "加特效转场"}
    step_no = 0
    for index, (key, _filename) in enumerate(STEPS):
        if key == "final":
            continue
        text = read_step(name, key).strip()
        if not text:
            continue
        step_no += 1
        lines.append("## 第 %d 步：%s" % (step_no, labels.get(key, STEP_LABELS[index])))
        lines.append("")
        # 只保留可执行的要点行（去掉演示模式提示、引用说明、空标题）
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line.startswith(">"):
                continue
            if line.startswith("#"):
                continue
            if line.startswith("- ") or line[0].isdigit() or line.startswith("###"):
                lines.append(line)
        lines.append("")
    if step_no == 0:
        lines.append("（还没有生成任何步骤内容）")
    lines += ["---", ""]
    return "\n".join(lines)


def _ai_spec(name):
    """把六步内容打包成机器可读的 JSON，方便 Agent 解析加工。"""
    meta = read_meta(name)
    payload = {
        "schema": "jianji.edit_plan.v1",
        "theme": meta.get("theme", name),
        "platform": meta.get("platform", "剪映"),
        "project": name,
        "media": [
            {"id": m.get("name"), "file": m.get("origin"), "kind": m.get("kind")}
            for m in meta.get("media", [])
        ],
        "music": [
            {"id": m.get("name"), "file": m.get("origin")}
            for m in meta.get("music", [])
        ],
        "sections": {},
        "raw": {},
    }
    for key, _filename in STEPS:
        if key == "final":
            continue
        text = read_step(name, key).strip()
        if not text:
            continue
        payload["sections"][key] = {
            "label": dict(STEPS).get(key, key),
            "char_count": len(text),
            "has_content": True,
        }
        payload["raw"][key] = text
    return (
        "## 第二部分：机器可读数据（供 AI Agent 解析）\n\n"
        "以下 JSON 包含主题、平台、素材清单和六步完整原文，Agent 可直接解析加工。\n\n"
        "```json\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n```\n"
    )


def compose_final(name):
    """生成双部分文档：人看的操作步骤 + 机器可读的 JSON。"""
    return _human_steps(name) + "\n" + _ai_spec(name)
