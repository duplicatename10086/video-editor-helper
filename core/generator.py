# -*- coding: utf-8 -*-
"""七步方案生成：主题 / 效果 / 音频 / 素材 / 文本 / 特效转场 / 最终文档。

离线模式（未配 API Key）时，每步返回基于真实输入的演示模板，
并明确标注「演示模式」，绝不再用写死的无关文案冒充生成结果。
"""
import os
import re

from . import config, llm, media, storage, variety


def _topic(theme_text):
    """从主题文件里提取主题名，失败则回退到通用说法。"""
    m = re.search(r"主题名[：:]\s*(.+)", theme_text or "")
    if m:
        return m.group(1).strip()
    return "本主题"

SYSTEM = (
    "你是资深短视频剪辑规划师，熟悉剪映的操作逻辑。\n"
    "输出简体中文 Markdown，结构清晰、条目可执行，避免空话套话。\n"
    "必须给出具体参数：时间精确到秒、素材用 p1/p2 编号、音量用 dB、转场时长用秒。\n"
    "重要：同一份方案里，每个素材的特效、每处转场、每段字幕字体都要不同，"
    "严禁所有位置都用同一个特效/转场/字体；要根据画面内容和节奏变化选择不同方案。\n"
    "不要声称已经替用户操作了剪映，只提供可照做的方案。"
)

DEMO_HEAD = (
    "> **演示模式**：当前未配置 API Key，以下为基于你输入内容生成的示例模板，"
    "不是大模型生成的真实方案。请到「设置」填入免费 Key 后点「重新生成」获取真实结果。\n\n"
)


def _has_key(cfg=None):
    cfg = cfg or config.load_config()
    return bool((cfg.get("api_key") or "").strip())


def _call(user, demo, images=None, cfg=None, max_tokens=3000):
    """有 Key 走大模型，无 Key 走调用方提供的演示模板。"""
    return llm.chat(SYSTEM, user, images=images, cfg=cfg,
                    max_tokens=max_tokens, demo=DEMO_HEAD + demo)


def gen_theme(raw, cfg=None):
    demo = (
        "## 主题定位\n"
        "- 主题名：%s\n"
        "- 一句话定位：围绕「%s」展开，用镜头记录关键过程与情绪变化。\n"
        "- 内容方向：\n"
        "  1. 开场交代场景与人物；\n"
        "  2. 中段呈现过程、细节与节奏；\n"
        "  3. 结尾给出情绪落点与记忆点。\n"
        "- 关键词：%s、过程、细节、节奏、情绪\n"
        "- 建议文件夹命名：%s+辅助方案\n"
        % (raw, raw, raw, raw)
    )
    return _call(
        "步骤一：主题。用户输入的主题是：%s\n"
        "请生成“主题.md”，包含：1) 精炼主题名（不超过 12 字）；2) 一句话定位；"
        "3) 三句话内容方向；4) 5 个关键词；5) 建议文件夹命名（主题名+辅助方案）。" % raw,
        demo, cfg=cfg, max_tokens=1200,
    )


def gen_effect(theme_text, raw_effect, cfg=None):
    wish = raw_effect or "节奏清晰、情绪递进、画面干净"
    demo = (
        "## 辅助参考模板（%s）\n\n"
        "### 目标观感\n- 根据要求「%s」，整体做到：节奏明确、画面有序、情绪有起伏。\n\n"
        "### 节奏曲线（按秒段）\n"
        "- 0-3 秒：钩子，先给最有冲击力的画面或一句话。\n"
        "- 3-20 秒：主体铺陈，镜头稳、信息清楚。\n"
        "- 20-27 秒：情绪或节奏推高。\n"
        "- 27-30 秒：收束，留一个记忆点。\n\n"
        "### 镜头语言\n- 以中景为主，穿插特写；每个镜头建议 2-4 秒，避免频繁晃动。\n\n"
        "### 色彩与声音基调\n- 色彩统一，避免每段都调色；声音先定音乐再对齐画面。\n\n"
        "### 时长结构\n- 建议总时长 30 秒，按上面四段分配。\n\n"
        "### 避坑提醒\n"
        "1. 不要每段都加特效，容易显乱。\n"
        "2. 转场统一风格，不要混用五种以上。\n"
        "3. 字幕不要挡住主体。\n"
        % (_topic(theme_text), wish)
    )
    return _call(
        "步骤二：效果。\n主题文件：\n%s\n\n用户想要的剪辑效果（简短描述）：%s\n"
        "请扩充润色为“辅助参考模板”，包含：目标观感、节奏曲线（按秒段）、"
        "镜头语言、色彩与声音基调、时长结构、3 条避坑提醒。" % (theme_text, raw_effect),
        demo, cfg=cfg,
    )


def gen_audio(theme_text, effect_text, cfg=None):
    songs = variety.pick_songs(3)
    beats, beat_style = variety.pick_beats()
    song_lines = []
    for name, artist, ver, platform, keyword in songs:
        song_lines.append(
            "- 推荐曲目：《%s》%s（%s）\n"
            "  - 来源平台：%s；搜索关键词「%s」" % (name, artist, ver, platform, keyword))
    demo = (
        "## 音乐方向（%s）\n%s\n\n"
        "> 版权提示：请通过正版平台试听，商用需自行取得授权；此处不提供盗版下载直链。\n\n"
        "## 音频参数\n"
        "- 使用区间：0:00-0:45（按成片长度截取）\n"
        "- 音量：-6 dB；淡入 2 秒、淡出 3 秒\n"
        "- 变速：1.0×，副歌段可 1.05×\n\n"
        "## 卡点时间表（%s）\n"
        "- %s：画面切换 / 主体出场 / 节奏推高 / 特写 / 收尾\n\n"
        "## 使用自己的音乐\n"
        "- 可在「音频」步骤上传本地音乐，方案会按你上传的音乐重新对齐上面的卡点秒数。\n"
        % (_topic(theme_text), "\n".join(song_lines), beat_style, beats)
    )
    return _call(
        "步骤三：音频。\n主题：\n%s\n\n辅助参考模板：\n%s\n"
        "请生成“辅助音频模板”，必须包含：\n"
        "1) 3 首具体推荐歌曲——每首写清歌名、歌手、发行年份或版本、来源平台（QQ音乐/网易云音乐/Apple Music 等）、"
        "可直接复制的搜索关键词；不要提供盗版下载直链，并注明“请通过正版平台试听，商用需自行取得授权”。\n"
        "2) 每首的建议使用区间（几分钟到几分钟）、音量 dB、淡入淡出秒数、变速倍率。\n"
        "3) 卡点时间表：列出第几秒卡点，以及该卡点对应的画面事件。\n"
        "4) 说明用户可以上传自己的音乐替代，并如何在方案里对齐卡点。" % (theme_text, effect_text),
        demo, cfg=cfg,
    )


def analyze_materials(project_name, theme_text, effect_text, audio_text, cfg=None, progress=None):
    """调用多模态模型分析画面，生成辅助素材模板。"""
    meta = storage.read_meta(project_name)
    items = meta.get("media", [])
    if not items:
        return "（未导入视频或照片素材，请先导入。）"

    all_frames = []
    lines = []
    for index, item in enumerate(items):
        if progress:
            progress("正在分析 %s 的画面…" % item["name"])
        out_dir = os.path.join(storage.project_path(project_name), "frames", item["name"])
        frames = media.extract_frames(item["path"], out_dir)
        all_frames.extend(frames)
        lines.append("%s：%s" % (item["name"], media.media_summary([item])))

    summary = "\n".join(lines)
    # 演示模板：基于真实素材清单与时长生成，不用写死文案
    demo_lines = [
        "## 素材分析（基于已导入素材）",
        "",
        "已导入 %d 个素材：\n%s" % (len(items), summary),
        "",
        "## 建议保留区间",
    ]
    for item in items:
        info = media.probe(item["path"])
        duration = info.get("duration") or 0
        if item.get("kind") == "image":
            demo_lines.append("- %s（图片）：建议展示 3 秒，放在开头或结尾做定格。" % item["name"])
        elif duration > 0:
            keep_end = max(1.0, duration - 1.0)
            demo_lines.append(
                "- %s：建议保留 0:00-%.0f 秒（原片 %.1f 秒，去掉开头/结尾各约 1 秒）。" % (
                    item["name"], keep_end, duration))
        else:
            demo_lines.append("- %s：时长未读取成功，请在剪映中确认后手动截取。" % item["name"])
    demo_lines += [
        "",
        "## 排放顺序",
        " → ".join(i["name"] for i in items),
        "",
        "## 卡点对齐",
        "- 0:08 / 0:16 / 0:24 / 0:32 / 0:40 处切换画面，与音频卡点对齐。",
        "",
        "## 不建议使用",
        "- 画面抖动、曝光过度或主体不清晰的片段，请手动剔除。",
    ]
    demo = "\n".join(demo_lines)

    images = media.encode_images(all_frames[:12])
    if progress:
        progress("模型正在理解画面并生成保留区间…")
    user = (
        "步骤四：素材。请根据主题、参考模板、音频模板，以及下面抽帧画面，生成“辅助素材模板”。\n\n"
        "主题：\n%s\n\n辅助参考模板：\n%s\n\n辅助音频模板：\n%s\n\n"
        "素材清单与时长：\n%s\n\n"
        "要求：\n"
        "1) 逐条说明每个素材（p1/p2…）建议保留的起止时间，精确到秒，并说明画面依据；\n"
        "2) 给出最终排放顺序；\n"
        "3) 把切点对齐到音频卡点秒数；\n"
        "4) 标注不适合使用的片段及原因。\n"
        "图片素材请写建议展示时长与出现位置。\n"
        % (theme_text, effect_text, audio_text, summary)
    )
    return _call(user, demo, images=images if images else None, cfg=cfg, max_tokens=3500)


def gen_text(theme_text, effect_text, material_text, audio_text, cfg=None):
    fonts = variety.pick_fonts(3)
    title_font, title_size, title_color, title_anim = fonts[0]
    mid_font, mid_size, mid_color, mid_anim = fonts[1]
    end_font, end_size, end_color, end_anim = fonts[2]
    demo = (
        "## 文本模板（基于当前方案）\n\n"
        "### 标题\n"
        "- 时间：0:03 出现，0:06 淡出\n"
        "- 内容：%s\n"
        "- 字体：%s，%s，%s\n"
        "- 位置：画面上方居中，动画用「%s」\n\n"
        "### 中段字幕\n"
        "- 时间：0:10-0:22，跟随画面切换\n"
        "- 内容：按每段画面写一句短句，不超过 12 字\n"
        "- 字体：%s，%s，%s\n"
        "- 位置：画面下方，关键帧做轻微上移，动画用「%s」\n\n"
        "### 结尾\n"
        "- 时间：0:26-0:30\n"
        "- 内容：一句总结或主题词\n"
        "- 字体：%s，%s，%s；动画：%s + 缓慢放大，与最后卡点对齐\n"
        % (_topic(theme_text), title_font, title_size, title_color, title_anim,
           mid_font, mid_size, mid_color, mid_anim,
           end_font, end_size, end_color, end_anim)
    )
    return _call(
        "步骤五：文本。\n主题：\n%s\n\n辅助参考模板：\n%s\n\n辅助素材模板：\n%s\n\n辅助音频模板：\n%s\n"
        "请生成“辅助文本模板”，逐条列出：出现时间、文字内容、字体（优先系统自带或剪映内置）、"
        "字号、颜色、位置、出现/消失动画、关键帧建议、与卡点的关系。"
        "标题、中段字幕、结尾的字体和动画要各不相同，不要三段都用同一种字体。" % (
            theme_text, effect_text, material_text, audio_text),
        demo, cfg=cfg,
    )


def gen_fx(theme_text, effect_text, material_text, audio_text, text_text, cfg=None, project_name=None):
    # 读取实际素材数量，为每个素材和相邻转场分配不同方案
    count = 2
    if project_name:
        meta = storage.read_meta(project_name)
        count = len(meta.get("media", [])) or 2
    count = max(1, min(count, 8))
    effects = variety.pick_effects(count + 1)
    transitions = variety.pick_transitions(max(1, count - 1))

    fx_lines = []
    for i in range(count):
        name, strength, scene = effects[i]
        fx_lines.append("- p%d 0:05-0:09：%s，%s（适合%s）" % (i + 1, name, strength, scene))
    trans_lines = []
    for i in range(count - 1):
        name, dur, scene = transitions[i]
        trans_lines.append("- p%d → p%d：%s %s（%s）" % (i + 1, i + 2, name, dur, scene))
    if count == 1:
        trans_lines.append("- 只有 1 个素材：不加强制转场，改用关键帧缩放/位移过渡")

    demo = (
        "## 特效与转场（基于当前素材）\n\n"
        "### 素材特效（每个素材用不同特效）\n"
        "%s\n\n"
        "### 转场（每处转场用不同方案）\n"
        "%s\n\n"
        "> 说明：以上为演示模板，具体秒数请按「辅助素材模板」里的保留区间调整。\n"
        % ("\n".join(fx_lines), "\n".join(trans_lines))
    )
    return _call(
        "步骤六：特效和转场。\n主题：\n%s\n\n参考模板：\n%s\n\n素材模板：\n%s\n\n音频模板：\n%s\n\n文本模板：\n%s\n"
        "请生成“辅助特效转场模板”。要求：\n"
        "1) 明确到“p1 第几秒到第几秒加什么特效、强度多少”；\n"
        "2) 明确“哪两个素材之间用什么转场、时长几秒”；\n"
        "3) 只选剪映里常见且高效的特效转场，不要罗列全部功能；\n"
        "4) 每个素材的特效必须不同，每处转场必须用不同方案，严禁全部用同一个转场（如全用闪烁）；\n"
        "5) 转场从剪映常见类型里轮换：叠化、闪黑、推入、运镜模糊、缩放、向左滑动、旋转、水波、故障、擦除等；\n"
        "6) 目标是成片好看、操作最少。" % (
            theme_text, effect_text, material_text, audio_text, text_text),
        demo, cfg=cfg,
    )
