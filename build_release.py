# -*- coding: utf-8 -*-
"""一键打包发布版：单文件 exe（内置 ffmpeg）+ version.json 更新清单模板。

用法：
    py -3.13 build_release.py

升级版本：先改 core/version.py 里的 VERSION，再运行本脚本。
产物：
    release/剪辑辅助_v<版本>.exe
    release/version.json     （更新清单模板，填好 url 后放到更新地址即可）
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core import version

RELEASE_DIR = os.path.join(HERE, "release")
BUILD_DIR = os.path.join(HERE, ".build_release")
SPEC_DIR = os.path.join(HERE, ".spec_release")
ICON = os.path.join(HERE, "assets", "app_icon.ico")
FFMPEG = os.environ.get("FFMPEG_PATH") or shutil.which("ffmpeg")


def main():
    if not FFMPEG or not os.path.exists(FFMPEG):
        raise SystemExit("找不到 ffmpeg.exe，请设置环境变量 FFMPEG_PATH 指向它。")

    os.makedirs(RELEASE_DIR, exist_ok=True)
    tag = version.VERSION
    exe_name = "剪辑辅助_v%s.exe" % tag
    tmp_exe = os.path.join(BUILD_DIR, "dist", "剪辑辅助.exe")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--onefile", "--windowed",
        "--name", "剪辑辅助",
        "--add-binary", "%s;." % FFMPEG,
        "--distpath", os.path.join(BUILD_DIR, "dist"),
        "--workpath", os.path.join(BUILD_DIR, "work"),
        "--specpath", SPEC_DIR,
    ]
    if os.path.exists(ICON):
        cmd += ["--icon", ICON, "--add-data", "%s;assets" % ICON]
    cmd.append(os.path.join(HERE, "main.py"))
    print("打包中，请稍候…")
    subprocess.run(cmd, check=True, cwd=HERE)

    target = os.path.join(RELEASE_DIR, exe_name)
    shutil.copy2(tmp_exe, target)
    print("已生成：", target)
    print("大小：%.1f MB" % (os.path.getsize(target) / 1024 / 1024))

    manifest = {
        "version": tag,
        "url": "https://example.com/" + exe_name.replace(" ", "%20"),
        "notes": "请填写本次更新说明",
    }
    manifest_path = os.path.join(RELEASE_DIR, "version.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("已生成更新清单模板：", manifest_path)
    print("更新方式：把 exe 和 version.json 上传到你的下载地址，"
          "在应用设置里填入 version.json 的 URL 即可检查更新。")


if __name__ == "__main__":
    main()
