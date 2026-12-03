# -*- coding: utf-8 -*-
"""大模型调用：OpenAI 兼容接口，支持文字与图片（画面分析）。

优化点：
- 统一多服务商预设（智谱 / 硅基流动 / 通义 / OpenRouter / Groq / DeepSeek / 自定义）
- 429 限流自动指数退避重试，网络抖动自动重试
- 错误分类更明确，告诉用户下一步怎么做
- 无 Key 时用调用方提供的演示模板，不再用关键词瞎猜
"""
import json
import time
import urllib.error
import urllib.request

from . import config


class LLMError(Exception):
    pass


def _friendly_error(status, body):
    text = body or ""
    if status == 401:
        return "API Key 无效或未开通。请到设置里检查 Key 是否正确、模型服务是否已开通。"
    if status == 403:
        return "没有权限访问该模型。请确认用的是对应服务商的免费模型，且服务已开通。"
    if status == 429:
        return "免费层请求过于频繁。已自动重试仍失败，请稍后再试或换一个模型。"
    if status == 404:
        return "模型名或接口地址不对。请检查设置里的模型 ID 和接口地址是否与服务商标业文档一致。"
    if status and status >= 500:
        return "模型服务暂时不可用（%s），请稍后重试。" % status
    return "调用失败%s：%s" % ("（%s）" % status if status else "", text[:300])


def _post_once(url, payload, api_key, timeout):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def chat(system, user, images=None, cfg=None, temperature=0.7, max_tokens=3000,
         demo=None, retries=2):
    """调用兼容接口。无 Key 时返回调用方提供的演示模板。"""
    cfg = cfg or config.load_config()
    api_key = (cfg.get("api_key") or "").strip()
    if not api_key:
        return demo if demo else "（未配置 API Key，当前为演示模式。）"

    base_url = (cfg.get("base_url") or "").rstrip("/")
    if not base_url:
        raise LLMError("请先在设置里填写接口地址。")
    model = cfg.get("model") or "glm-4v-flash"

    content = []
    if images:
        for img in images:
            content.append({k: v for k, v in img.items() if not k.startswith("_")})
    content.append({"type": "text", "text": user})

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": content},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    url = base_url + "/chat/completions"
    timeout = 180

    last_error = None
    for attempt in range(retries + 1):
        try:
            raw = _post_once(url, payload, api_key, timeout)
            break
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", "replace")
            except Exception:
                body = ""
            if e.code == 429 and attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise LLMError(_friendly_error(e.code, body))
        except Exception as e:
            last_error = e
            if attempt < retries:
                time.sleep(1 + attempt)
                continue
            raise LLMError("网络请求失败：%s\n请检查网络连接，或换一个模型服务商。" % e)
    else:
        raise LLMError("网络请求失败：%s" % last_error)

    try:
        result = json.loads(raw)
        return result["choices"][0]["message"]["content"]
    except Exception:
        raise LLMError("返回结果解析失败：%s" % raw[:300])


def test_connection(cfg=None):
    """设置页连通性测试。"""
    return chat("你是助手。", "请只回复两个字：可用", cfg=cfg, max_tokens=32, retries=0)
