# -*- coding: utf-8 -*-
"""配置管理：API Key 入口、模型预设、草稿箱路径。"""
import json
import os

APP_DIR = os.path.join(
    os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming"),
    "JianjiAssistant",
)
CONFIG_PATH = os.path.join(APP_DIR, "config.json")

PROVIDERS = {
    "zhipu": {
        "label": "智谱 GLM（免费视觉模型，推荐）",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4v-flash",
        "note": "GLM-4V-Flash 官方免费，支持图像理解，适合画面分析；需实名认证，不绑卡。有并发限流，以控制台为准。",
        "apply_url": "https://bigmodel.cn/",
    },
    "siliconflow": {
        "label": "硅基流动（免费额度，支持画面）",
        "base_url": "https://api.siliconflow.cn/v1",
        "model": "Qwen/Qwen2.5-VL-7B-Instruct",
        "note": "注册即送千万级免费 Token，国内直连无需代理；Qwen2.5-VL 支持画面分析。免费模型清单以平台为准。",
        "apply_url": "https://cloud.siliconflow.cn/",
    },
    "dashscope": {
        "label": "阿里云百炼（新用户免费额度）",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-vl-max-latest",
        "note": "开通百炼后按模型发放免费 Token，通常 100 万 Token / 90 天；qwen-vl 系列支持画面分析。",
        "apply_url": "https://bailian.console.aliyun.com/",
    },
    "openrouter": {
        "label": "OpenRouter（免费模型，海外）",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "nvidia/nemotron-nano-12b-v2-vl:free",
        "note": "选带 :free 后缀的免费模型，部分支持视觉；需海外网络。免费模型随时变动，以平台列表为准。",
        "apply_url": "https://openrouter.ai/keys",
    },
    "groq": {
        "label": "Groq（免费额度，海外，纯文本）",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "note": "免费层约 1000 次/天，速度快；纯文本，不支持画面分析（素材步骤会用文字信息推断）。需海外网络。",
        "apply_url": "https://console.groq.com/keys",
    },
    "deepseek": {
        "label": "DeepSeek（自备 Key，非免费）",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "note": "官方 API 按量计费；纯文本，不支持画面分析。",
        "apply_url": "https://platform.deepseek.com/",
    },
    "custom": {
        "label": "自定义（OpenAI 兼容接口）",
        "base_url": "",
        "model": "",
        "note": "任何兼容 OpenAI /chat/completions 的服务都可以填这里，自行填写接口地址和模型 ID。",
        "apply_url": "",
    },
}


def default_draft_root():
    """默认草稿箱放在非 C 盘。"""
    for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
        drive = letter + ":\\"
        if os.path.isdir(drive):
            return os.path.join(drive, "草稿箱文件夹")
    return os.path.join(os.path.expanduser("~"), "草稿箱文件夹")


def default_config():
    return {
        "provider": "zhipu",
        "api_key": "",
        "model": PROVIDERS["zhipu"]["model"],
        "base_url": PROVIDERS["zhipu"]["base_url"],
        "draft_root": default_draft_root(),
        "update_url": "",
        "platform": "",
        "music_notice_ack": False,
    }


def load_config():
    cfg = default_config()
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            cfg.update(saved)
    except Exception:
        pass
    # 迁移：Gemini 已移除，旧配置自动切到智谱
    if cfg.get("provider") == "gemini":
        cfg["provider"] = "zhipu"
        cfg["model"] = PROVIDERS["zhipu"]["model"]
        cfg["base_url"] = PROVIDERS["zhipu"]["base_url"]
        cfg["api_key"] = ""
    if cfg.get("provider") not in PROVIDERS:
        cfg["provider"] = "zhipu"
    return cfg


def save_config(cfg):
    os.makedirs(APP_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def desktop_path():
    """获取真实桌面路径，兼容 OneDrive 重定向。"""
    home = os.path.expanduser("~")
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        )
        value, _ = winreg.QueryValueEx(key, "Desktop")
        winreg.CloseKey(key)
        path = os.path.expandvars(value)
        if os.path.isdir(path):
            return path
    except Exception:
        pass
    for candidate in (os.path.join(home, "Desktop"), os.path.join(home, "桌面")):
        if os.path.isdir(candidate):
            return candidate
    return home
