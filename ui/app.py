# -*- coding: utf-8 -*-
"""剪辑辅助 · 桌面界面（tkinter，无第三方依赖）。"""
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from core import config, generator, llm, media, storage, version

FONT = ("Microsoft YaHei UI", 10)
FONT_TITLE = ("Microsoft YaHei UI", 18, "bold")
FONT_SUB = ("Microsoft YaHei UI", 11)
BG = "#F5F6F8"
CARD = "#FFFFFF"
PRIMARY = "#2F6FED"
TEXT = "#1F2329"
MUTED = "#6B7280"

STEPS = list(zip([k for k, _ in storage.STEPS], storage.STEP_LABELS))
STEP_HINTS = {
    "theme": "输入视频主题，模型会生成主题名、定位、关键词与文件夹命名。",
    "effect": "用一句话描述想要的剪辑效果，模型会扩写成辅助参考模板。",
    "audio": "模型推荐具体歌曲/版本/来源平台，并给出音量、淡入淡出与卡点。",
    "material": "导入视频或照片，模型会看画面并给出保留区间、顺序与卡点对齐。",
    "text": "生成该打什么字、什么字体、放哪里、关键帧等文本方案。",
    "fx": "明确到秒的特效与素材之间的转场方案。",
    "final": "汇总前六步，确认后导出文档到桌面。",
}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("剪辑辅助 · 鲸鲸指南")
        self._set_icon()
        self.geometry("1080x760")
        self.minsize(940, 660)
        self.configure(bg=BG)
        self.cfg = config.load_config()
        self.wizard = None
        self.busy = False
        self.status_var = tk.StringVar(value=self._status_text())
        self._style()
        self._bind_clipboard()
        self.show_home()

    # ---------- 基础 ----------
    def _bind_clipboard(self):
        """给当前界面所有输入框绑定右键菜单和 Ctrl+C/V/X/A。

        用递归遍历 + widget.bind（bind_all 在 ttk 环境下不触发），
        每次界面重建后调用一次即可。
        """
        def is_text_widget(w):
            return isinstance(w, (tk.Text, tk.Entry, ttk.Entry))

        def selected_text(w):
            if isinstance(w, tk.Text):
                try:
                    return w.get("sel.first", "sel.last")
                except Exception:
                    return ""
            try:
                return w.selection_get()
            except Exception:
                return ""

        def do_copy(w):
            text = selected_text(w)
            if not text:
                return
            try:
                self.clipboard_clear()
                self.clipboard_append(text)
            except Exception:
                pass

        def do_paste(w):
            try:
                data = self.clipboard_get()
            except Exception:
                return
            if data:
                w.insert("insert", data)

        def do_cut(w):
            text = selected_text(w)
            if not text:
                return
            try:
                self.clipboard_clear()
                self.clipboard_append(text)
                w.delete("sel.first", "sel.last")
            except Exception:
                pass

        def do_select_all(w):
            if isinstance(w, tk.Text):
                w.tag_add("sel", "1.0", "end")
            else:
                w.select_range(0, "end")

        if not hasattr(self, "_clip_menu"):
            self._clip_menu = tk.Menu(self, tearoff=0)
            self._clip_menu.add_command(label="复制", command=lambda: self._menu_action("copy"))
            self._clip_menu.add_command(label="粘贴", command=lambda: self._menu_action("paste"))
            self._clip_menu.add_command(label="剪切", command=lambda: self._menu_action("cut"))
            self._clip_menu.add_separator()
            self._clip_menu.add_command(label="全选", command=lambda: self._menu_action("select"))

        def walk(widget):
            for child in widget.winfo_children():
                if is_text_widget(child):
                    child.bind("<Control-c>", lambda e, w=child: (do_copy(w), "break")[1])
                    child.bind("<Control-C>", lambda e, w=child: (do_copy(w), "break")[1])
                    child.bind("<Control-v>", lambda e, w=child: (do_paste(w), "break")[1])
                    child.bind("<Control-V>", lambda e, w=child: (do_paste(w), "break")[1])
                    child.bind("<Control-x>", lambda e, w=child: (do_cut(w), "break")[1])
                    child.bind("<Control-X>", lambda e, w=child: (do_cut(w), "break")[1])
                    child.bind("<Control-a>", lambda e, w=child: (do_select_all(w), "break")[1])
                    child.bind("<Control-A>", lambda e, w=child: (do_select_all(w), "break")[1])
                    def popup(e, w=child):
                        self._menu_target = w
                        try:
                            self._clip_menu.tk_popup(e.x_root, e.y_root)
                        finally:
                            self._clip_menu.grab_release()
                    child.bind("<Button-3>", popup)
                walk(child)

        self.after(10, lambda: walk(self))

    def _menu_action(self, action):
        """右键菜单操作。"""
        w = getattr(self, "_menu_target", None)
        if w is None:
            return
        if isinstance(w, tk.Text):
            if action == "copy":
                try:
                    t = w.get("sel.first", "sel.last")
                    self.clipboard_clear(); self.clipboard_append(t)
                except Exception:
                    pass
            elif action == "paste":
                try:
                    w.insert("insert", self.clipboard_get())
                except Exception:
                    pass
            elif action == "cut":
                try:
                    t = w.get("sel.first", "sel.last")
                    self.clipboard_clear(); self.clipboard_append(t)
                    w.delete("sel.first", "sel.last")
                except Exception:
                    pass
            elif action == "select":
                w.tag_add("sel", "1.0", "end")
        else:
            if action == "copy":
                try:
                    t = w.selection_get()
                    self.clipboard_clear(); self.clipboard_append(t)
                except Exception:
                    pass
            elif action == "paste":
                try:
                    w.insert("insert", self.clipboard_get())
                except Exception:
                    pass
            elif action == "cut":
                try:
                    t = w.selection_get()
                    self.clipboard_clear(); self.clipboard_append(t)
                    w.delete("sel.first", "sel.last")
                except Exception:
                    pass
            elif action == "select":
                w.select_range(0, "end")

    def _set_icon(self):
        """设置窗口图标，打包后从 _MEIPASS 读取。"""
        try:
            import sys
            if getattr(sys, "frozen", False):
                icon_path = os.path.join(sys._MEIPASS, "assets", "app_icon.ico")
            else:
                icon_path = os.path.join(
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "assets", "app_icon.ico")
            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD, relief="flat")
        style.configure("TLabel", background=BG, foreground=TEXT, font=FONT)
        style.configure("Card.TLabel", background=CARD, foreground=TEXT, font=FONT)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=FONT)
        style.configure("Card.Muted.TLabel", background=CARD, foreground=MUTED, font=FONT)
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=FONT_TITLE)
        style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=FONT_SUB)
        style.configure("TButton", font=FONT, padding=7)
        style.configure("Big.TButton", font=("Microsoft YaHei UI", 12, "bold"), padding=14)
        style.configure("TEntry", font=FONT, padding=6)
        style.configure("Treeview", font=FONT, rowheight=28)
        style.configure("Treeview.Heading", font=FONT)

    def _status_text(self):
        key = self.cfg.get("api_key")
        mode = "演示模式（未配置 Key）" if not key else "模型：" + (self.cfg.get("model") or "")
        return "v%s    |    草稿箱：%s    |    %s" % (
            version.VERSION, self.cfg.get("draft_root"), mode)

    def _clear(self):
        for child in self.winfo_children():
            child.destroy()
        # 界面重建后重新给输入框绑定剪贴板快捷键和右键菜单
        self.after(10, lambda: self._bind_clipboard())

    def _status_bar(self):
        frame = ttk.Frame(self)
        frame.pack(side="bottom", fill="x")
        ttk.Label(frame, textvariable=self.status_var, style="Muted.TLabel").pack(
            side="left", padx=16, pady=6)

    def _card(self, parent, **pack):
        card = tk.Frame(parent, bg=CARD, highlightbackground="#E5E7EB", highlightthickness=1)
        card.pack(**pack)
        return card

    def _async(self, fn, message, done):
        if self.busy:
            return
        self.busy = True
        self.status_var.set(message)
        self.update_idletasks()

        def worker():
            try:
                result = fn()
            except Exception as exc:
                self.after(0, lambda: self._fail(str(exc)))
                return

            def finish():
                self.busy = False
                self.status_var.set(self._status_text())
                done(result)

            self.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _fail(self, msg):
        self.busy = False
        self.status_var.set(self._status_text())
        messagebox.showerror("出错了", msg, parent=self)

    # ---------- 首页 ----------
    def show_home(self):
        self._clear()
        self.wizard = None
        top = ttk.Frame(self)
        top.pack(fill="x", padx=28, pady=(24, 8))
        ttk.Label(top, text="剪辑辅助", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text=" · 鲸鲸指南  |  用文字辅助剪辑", style="Sub.TLabel").pack(
            side="left", padx=12, pady=(8, 0))

        center = ttk.Frame(self)
        center.pack(expand=True, fill="both", padx=28, pady=12)

        card = self._card(center, expand=True, fill="both", padx=0, pady=0)
        inner = tk.Frame(card, bg=CARD)
        inner.pack(expand=True, fill="both", padx=32, pady=32)

        tk.Label(inner, text="第一步：选择支持平台", bg=CARD, fg=TEXT,
                 font=FONT_SUB).pack(anchor="w")
        platform_frame = tk.Frame(inner, bg=CARD)
        platform_frame.pack(anchor="w", pady=(10, 24))
        selected = self.cfg.get("platform", "")
        jy_color = PRIMARY if selected == "剪映" else "#E8ECF3"
        jy_fg = "#FFFFFF" if selected == "剪映" else TEXT
        jy = tk.Button(platform_frame, text="剪映" + ("  ✓" if selected == "剪映" else ""),
                       bg=jy_color, fg=jy_fg, font=FONT, relief="flat", width=14,
                       command=self._choose_platform)
        jy.pack(side="left", padx=(0, 10))
        tk.Button(platform_frame, text="其他平台（开发中）", bg="#F0F1F3", fg=MUTED,
                  font=FONT, relief="flat", width=20,
                  command=lambda: messagebox.showinfo(
                      "提示", "当前仅支持剪映，其他平台后续更新。", parent=self)).pack(side="left")

        tk.Label(inner, text="开始创作一份辅助方案", bg=CARD, fg=TEXT,
                 font=("Microsoft YaHei UI", 13, "bold")).pack(anchor="w")
        state = "normal" if selected else "disabled"
        start = ttk.Button(inner, text="开始创作辅助方案", style="Big.TButton",
                           state=state, command=self.new_project)
        start.pack(fill="x", pady=(12, 10))
        if not selected:
            tk.Label(inner, text="请先选择平台", bg=CARD, fg=MUTED, font=FONT).pack(anchor="w")
        else:
            tk.Label(inner, text="当前平台：%s  |  草稿箱：%s" % (
                selected, self.cfg.get("draft_root")), bg=CARD, fg=MUTED, font=FONT).pack(anchor="w")

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", padx=28, pady=(8, 12))
        ttk.Button(bottom, text="选择支持平台", command=self._choose_platform).pack(side="left", padx=(0, 8))
        ttk.Button(bottom, text="设置", command=self.show_settings).pack(side="left", padx=8)
        ttk.Button(bottom, text="草稿箱", command=self.show_drafts).pack(side="left", padx=8)
        self._status_bar()

    def _choose_platform(self):
        self.cfg["platform"] = "剪映"
        config.save_config(self.cfg)
        self.show_home()

    # ---------- 设置 ----------
    def show_settings(self):
        self._clear()
        top = ttk.Frame(self)
        top.pack(fill="x", padx=28, pady=(22, 10))
        ttk.Label(top, text="设置", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="  当前版本 v%s" % version.VERSION, style="Muted.TLabel").pack(side="left")
        ttk.Button(top, text="检查更新", command=self._check_update).pack(side="right", padx=(0, 8))
        ttk.Button(top, text="返回首页", command=self.show_home).pack(side="right")

        card = self._card(self, padx=28, pady=4, fill="x")
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x", padx=24, pady=20)

        row = tk.Frame(inner, bg=CARD)
        row.pack(fill="x", pady=6)
        tk.Label(row, text="模型服务商", bg=CARD, fg=TEXT, font=FONT, width=14, anchor="w").pack(side="left")
        provider_var = tk.StringVar()
        labels = {v["label"]: k for k, v in config.PROVIDERS.items()}
        combo = ttk.Combobox(row, textvariable=provider_var, state="readonly", width=38,
                             values=list(labels.keys()))
        combo.pack(side="left")
        current_label = config.PROVIDERS.get(self.cfg.get("provider"), config.PROVIDERS["zhipu"])["label"]
        provider_var.set(current_label)

        key_row = tk.Frame(inner, bg=CARD)
        key_row.pack(fill="x", pady=6)
        tk.Label(key_row, text="API Key", bg=CARD, fg=TEXT, font=FONT, width=14, anchor="w").pack(side="left")
        key_var = tk.StringVar(value=self.cfg.get("api_key", ""))
        key_entry = ttk.Entry(key_row, textvariable=key_var, show="*", width=52)
        key_entry.pack(side="left", fill="x", expand=True)
        show_var = tk.BooleanVar(value=False)

        def toggle_key():
            key_entry.configure(show="" if show_var.get() else "*")
        tk.Checkbutton(key_row, text="显示", variable=show_var, command=toggle_key,
                       bg=CARD, fg=TEXT, font=FONT).pack(side="left", padx=8)

        def open_apply_page():
            import webbrowser
            key = labels[provider_var.get()]
            webbrowser.open(config.PROVIDERS[key]["apply_url"])

        ttk.Button(key_row, text="申请免费 Key", command=open_apply_page).pack(side="left", padx=4)

        base_row = tk.Frame(inner, bg=CARD)
        base_row.pack(fill="x", pady=6)
        tk.Label(base_row, text="接口地址", bg=CARD, fg=TEXT, font=FONT, width=14, anchor="w").pack(side="left")
        base_var = tk.StringVar(value=self.cfg.get("base_url", ""))
        ttk.Entry(base_row, textvariable=base_var, width=52).pack(side="left", fill="x", expand=True)

        model_row = tk.Frame(inner, bg=CARD)
        model_row.pack(fill="x", pady=6)
        tk.Label(model_row, text="模型 ID", bg=CARD, fg=TEXT, font=FONT, width=14, anchor="w").pack(side="left")
        model_var = tk.StringVar(value=self.cfg.get("model", ""))
        ttk.Entry(model_row, textvariable=model_var, width=52).pack(side="left", fill="x", expand=True)

        update_row = tk.Frame(inner, bg=CARD)
        update_row.pack(fill="x", pady=6)
        tk.Label(update_row, text="更新地址", bg=CARD, fg=TEXT, font=FONT,
                 width=14, anchor="w").pack(side="left")
        update_var = tk.StringVar(value=self.cfg.get("update_url", ""))
        ttk.Entry(update_row, textvariable=update_var, width=52).pack(side="left", fill="x", expand=True)

        draft_row = tk.Frame(inner, bg=CARD)
        draft_row.pack(fill="x", pady=6)
        tk.Label(draft_row, text="草稿箱路径", bg=CARD, fg=TEXT, font=FONT,
                 width=14, anchor="w").pack(side="left")
        draft_var = tk.StringVar(value=self.cfg.get("draft_root", ""))
        ttk.Entry(draft_row, textvariable=draft_var, width=46).pack(side="left", fill="x", expand=True)

        def pick_draft():
            path = filedialog.askdirectory(title="选择草稿箱文件夹")
            if path:
                if os.path.splitdrive(path)[0].upper() == "C:":
                    messagebox.showwarning("注意", "指南要求草稿箱建在 C 盘以外，请确认是否继续。", parent=self)
                draft_var.set(path)
        ttk.Button(draft_row, text="浏览", command=pick_draft).pack(side="left", padx=6)

        def on_provider_change(_event=None):
            key = labels[provider_var.get()]
            preset = config.PROVIDERS[key]
            base_var.set(preset["base_url"])
            model_var.set(preset["model"])
            note_var.set(
                "如何接通真实模型（3 步）：\n"
                "1. 点上方「申请免费 Key」，用 Google 或邮箱注册（免费、不绑卡）\n"
                "2. 复制生成的 Key，粘贴到上面的「API Key」框\n"
                "3. 点下方「测试连接」，显示成功即可开始创作\n\n"
                + preset["note"] + "\n申请地址：" + preset["apply_url"]
            )
        combo.bind("<<ComboboxSelected>>", on_provider_change)

        note_frame = tk.Frame(card, bg="#F8FAFC", highlightbackground="#E5E7EB", highlightthickness=1)
        note_frame.pack(fill="x", padx=24, pady=(4, 16))
        _preset = config.PROVIDERS.get(self.cfg.get("provider"), config.PROVIDERS["zhipu"])
        note_var = tk.StringVar(value=(
            "如何接通真实模型（3 步）：\n"
            "1. 点上方「申请免费 Key」，用 Google 或邮箱注册（免费、不绑卡）\n"
            "2. 复制生成的 Key，粘贴到上面的「API Key」框\n"
            "3. 点下方「测试连接」，显示成功即可开始创作\n\n"
            + _preset["note"] + "\n申请地址：" + _preset["apply_url"]
        ))
        tk.Label(note_frame, textvariable=note_var, bg="#F8FAFC", fg=MUTED, font=FONT,
                 justify="left", wraplength=940, anchor="w").pack(fill="x", padx=12, pady=12)

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=28, pady=12)

        def collect():
            return {
                "provider": labels[provider_var.get()],
                "api_key": key_var.get().strip(),
                "base_url": base_var.get().strip(),
                "model": model_var.get().strip(),
                "draft_root": draft_var.get().strip(),
                "update_url": update_var.get().strip(),
                "platform": self.cfg.get("platform", ""),
                "music_notice_ack": self.cfg.get("music_notice_ack", False),
            }

        def save_settings(quiet=False):
            self.cfg = collect()
            config.save_config(self.cfg)
            if not quiet:
                messagebox.showinfo("已保存", "设置已保存。", parent=self)
            self.status_var.set(self._status_text())

        def test():
            save_settings(quiet=True)
            if not self.cfg.get("api_key"):
                messagebox.showinfo(
                    "演示模式",
                    "未配置 API Key，当前为离线演示模式。\n请到 Google AI Studio 免费获取 Key 后填入。",
                    parent=self,
                )
                return
            self._async(lambda: llm.test_connection(self.cfg),
                        "正在测试连接…",
                        lambda r: messagebox.showinfo("连接成功", "模型回复：%s" % r[:80], parent=self))

        ttk.Button(btns, text="测试连接", command=test).pack(side="left")
        ttk.Button(btns, text="保存设置", command=lambda: save_settings()).pack(side="left", padx=8)
        ttk.Button(btns, text="返回首页", command=lambda: (save_settings(quiet=True), self.show_home())).pack(side="right")
        self._status_bar()

    def _check_update(self):
        url = (self.cfg.get("update_url") or "").strip()
        if not url:
            messagebox.showinfo(
                "检查更新",
                "当前版本 v%s\n\n尚未配置更新地址。\n在设置页填入更新清单 URL 后即可检查新版本。\n\n清单格式：\n"
                '{"version": "1.2.0", "url": "下载地址", "notes": "更新说明"}' % version.VERSION,
                parent=self,
            )
            return

        def task():
            return version.check_update(url)

        def done(result):
            if not result.get("available"):
                messagebox.showinfo(
                    "检查更新",
                    "当前已是最新版本 v%s。" % version.VERSION,
                    parent=self,
                )
                return
            msg = "发现新版本 v%s\n\n%s\n\n是否打开下载地址？" % (
                result.get("version", ""), result.get("notes", "") or "（无更新说明）")
            if messagebox.askyesno("发现新版本", msg, parent=self) and result.get("url"):
                import webbrowser
                webbrowser.open(result["url"])

        self._async(task, "正在检查更新…", done)

    # ---------- 草稿箱 ----------
    def show_drafts(self):
        self._clear()
        top = ttk.Frame(self)
        top.pack(fill="x", padx=28, pady=(22, 10))
        ttk.Label(top, text="草稿箱", style="Title.TLabel").pack(side="left")
        ttk.Button(top, text="返回首页", command=self.show_home).pack(side="right")

        card = self._card(self, padx=28, pady=4, fill="both", expand=True)
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="both", expand=True, padx=24, pady=20)
        columns = ("name", "theme", "step", "updated")
        tree = ttk.Treeview(inner, columns=columns, show="headings", height=16)
        for col, title, width in [
            ("name", "方案文件夹", 330), ("theme", "主题", 220),
            ("step", "当前步骤", 140), ("updated", "更新时间", 170),
        ]:
            tree.heading(col, text=title)
            tree.column(col, width=width, anchor="w")
        scroll = ttk.Scrollbar(inner, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        def refresh():
            for item in tree.get_children():
                tree.delete(item)
            for p in storage.list_projects():
                step_index = min(int(p.get("current_step", 0)), len(STEP_LABELS) - 1)
                tree.insert("", "end", values=(
                    p["name"], p.get("theme", ""), STEP_LABELS[step_index], p.get("updated_at", "")))
        refresh()

        def selected_name():
            item = tree.focus()
            if not item:
                return None
            return tree.item(item, "values")[0]

        def open_project():
            name = selected_name()
            if name:
                self.open_project(name)

        def delete_project():
            name = selected_name()
            if not name:
                return
            if messagebox.askyesno("确认删除", "确定删除“%s”及其全部模板文件吗？此操作不可恢复。" % name,
                                   parent=self):
                storage.delete_project(name)
                refresh()

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=28, pady=12)
        ttk.Button(btns, text="继续编辑", command=open_project).pack(side="left")
        ttk.Button(btns, text="删除", command=delete_project).pack(side="left", padx=8)
        ttk.Button(btns, text="刷新", command=refresh).pack(side="left", padx=8)
        ttk.Button(btns, text="返回首页", command=self.show_home).pack(side="right")
        self._status_bar()

    # ---------- 向导 ----------
    def new_project(self):
        if not self.cfg.get("platform"):
            messagebox.showinfo("提示", "请先在首页选择平台。", parent=self)
            return
        raw = simpledialog.askstring("新建辅助方案", "请输入视频主题：", parent=self)
        if not raw or not raw.strip():
            return
        try:
            name = storage.create_project(raw.strip(), self.cfg.get("platform", "剪映"))
        except Exception as exc:
            messagebox.showerror("创建失败", str(exc), parent=self)
            return
        self._open_wizard(name)

    def open_project(self, name):
        self._open_wizard(name)

    def _open_wizard(self, name):
        meta = storage.read_meta(name)
        self.wizard = {
            "name": name,
            "index": max(0, min(int(meta.get("current_step", 0)), 6)),
        }
        self.build_wizard()

    def build_wizard(self):
        self._clear()
        if not self.wizard:
            self.show_home()
            return
        name = self.wizard["name"]
        index = self.wizard["index"]
        key, label = STEPS[index]
        meta = storage.read_meta(name)

        top = ttk.Frame(self)
        top.pack(fill="x", padx=24, pady=(18, 6))
        ttk.Label(top, text=name, style="Sub.TLabel").pack(side="left")
        ttk.Button(top, text="返回首页", command=self._back_home).pack(side="right")

        step_frame = ttk.Frame(self)
        step_frame.pack(fill="x", padx=24, pady=(4, 10))
        for i, (_k, text) in enumerate(STEPS):
            done = i < index or (_k in (meta.get("completed") or []) and i != index)
            color = "#DFF3E9" if done else ("#DDE9FF" if i == index else "#ECEEF1")
            fg = "#0F6E56" if done else ("#1D4ED8" if i == index else MUTED)
            btn = tk.Button(step_frame, text="%d. %s" % (i + 1, text), bg=color, fg=fg,
                            font=FONT, relief="flat", padx=10, pady=5,
                            command=lambda j=i: self._goto_step(j))
            btn.pack(side="left", padx=(0, 6))

        hint = ttk.Frame(self)
        hint.pack(side="top", fill="x", padx=24)
        ttk.Label(hint, text=STEP_HINTS[key], style="Muted.TLabel").pack(anchor="w")

        # 底部按钮和状态栏先固定，避免被编辑区挤出窗口
        self._status_bar()
        btns = ttk.Frame(self)
        btns.pack(side="bottom", fill="x", padx=24, pady=(6, 8))
        if key != "final":
            ttk.Button(btns, text="重新生成" if storage.read_step(name, key) else "生成方案",
                       command=self._generate).pack(side="left")
        else:
            ttk.Button(btns, text="汇总预览", command=self._preview_final).pack(side="left")
            ttk.Button(btns, text="导出到桌面", command=self._export_final).pack(side="left", padx=8)
        if index < 6:
            ttk.Button(btns, text="下一步 →", command=self._next_step).pack(side="left", padx=8)
        ttk.Button(btns, text="保存", command=self._save_current).pack(side="right")
        ttk.Button(btns, text="取消", command=self._cancel_dialog).pack(side="right", padx=8)

        card = self._card(self, padx=24, pady=10, side="top", fill="both", expand=True)
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="both", expand=True, padx=22, pady=18)

        # 输入区
        input_frame = tk.Frame(inner, bg=CARD)
        input_frame.pack(fill="x")
        input_var = tk.StringVar()
        if key == "theme":
            tk.Label(input_frame, text="主题", bg=CARD, fg=TEXT, font=FONT).pack(anchor="w")
            input_var.set(meta.get("theme", ""))
            ttk.Entry(input_frame, textvariable=input_var, width=100).pack(fill="x", pady=(4, 8))
        elif key in ("effect", "audio", "material", "text", "fx"):
            tk.Label(input_frame, text="补充要求（可留空）", bg=CARD, fg=TEXT, font=FONT).pack(anchor="w")
            box = tk.Text(input_frame, height=3, wrap="word", font=FONT,
                          relief="solid", bd=1)
            box.pack(fill="x", pady=(4, 8))
            if key == "effect":
                box.insert("1.0", "例如：节奏快一点，前 3 秒抓人，情绪温暖")
        elif key == "final":
            tk.Label(input_frame, text="确认无误后导出到桌面", bg=CARD, fg=TEXT, font=FONT).pack(anchor="w")

        # 素材操作区
        if key in ("material", "audio"):
            op = tk.Frame(inner, bg=CARD)
            op.pack(fill="x", pady=(0, 8))
            if key == "material":
                ttk.Button(op, text="导入视频/照片", command=self._import_media).pack(side="left")
            else:
                ttk.Button(op, text="上传自己的音乐", command=self._import_music).pack(side="left")
                tk.Label(op, text="（可替代模型推荐曲目，方案会按上传音乐对齐卡点）",
                         bg=CARD, fg=MUTED, font=FONT).pack(side="left", padx=10)
            items = meta.get("music" if key == "audio" else "media", [])
            if items:
                tk.Label(op, text="已导入：" + "、".join(i["name"] for i in items),
                         bg=CARD, fg="#0F6E56", font=FONT).pack(side="left", padx=10)

        # 结果区
        tk.Label(inner, text="方案内容（可直接编辑，编辑后点保存）", bg=CARD, fg=TEXT,
                 font=FONT).pack(anchor="w", pady=(6, 4))
        result = tk.Text(inner, wrap="word", font=FONT, relief="solid", bd=1,
                         undo=True, height=10)
        result.pack(fill="both", expand=True)
        result.insert("1.0", storage.read_step(name, key))
        self.result_text = result
        self.input_box = box if key in ("effect", "audio", "material", "text", "fx") else None
        self.input_var = input_var

    # ---------- 向导动作 ----------
    def _current(self):
        key, label = STEPS[self.wizard["index"]]
        return key, label

    def _extra_input(self):
        if self.input_box is not None:
            return self.input_box.get("1.0", "end").strip()
        if self.input_var is not None:
            return self.input_var.get().strip()
        return ""

    def _save_current(self, silent=False):
        if not self.wizard:
            return False
        key, _label = self._current()
        content = self.result_text.get("1.0", "end").strip()
        try:
            storage.save_step(self.wizard["name"], key, content, self.wizard["index"])
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            return False
        if not silent:
            messagebox.showinfo("已保存", "本步骤已保存到草稿箱。", parent=self)
        return True

    def _back_home(self):
        self._save_current(silent=True)
        self.show_home()

    def _generate(self):
        if self.busy:
            return
        if not self._save_current(silent=True):
            return
        name = self.wizard["name"]
        index = self.wizard["index"]
        key, _label = STEPS[index]
        theme = storage.read_step(name, "theme")
        effect = storage.read_step(name, "effect")
        audio = storage.read_step(name, "audio")
        material = storage.read_step(name, "material")
        text_doc = storage.read_step(name, "text")
        extra = self._extra_input()
        meta = storage.read_meta(name)

        def task():
            if key == "theme":
                raw = extra or meta.get("theme", "")
                if not raw:
                    raise ValueError("请先输入主题")
                storage.update_meta(name, theme=raw)
                return generator.gen_theme(raw, self.cfg)
            if key == "effect":
                return generator.gen_effect(theme, extra, self.cfg)
            if key == "audio":
                return generator.gen_audio(theme, effect, self.cfg)
            if key == "material":
                def progress(msg):
                    self.after(0, lambda: self.status_var.set(msg))
                return generator.analyze_materials(name, theme, effect, audio, self.cfg, progress)
            if key == "text":
                return generator.gen_text(theme, effect, material, audio, self.cfg)
            if key == "fx":
                return generator.gen_fx(theme, effect, material, audio, text_doc, self.cfg, project_name=name)
            return ""

        def done(result):
            self.busy = False
            self.status_var.set(self._status_text())
            self.result_text.delete("1.0", "end")
            self.result_text.insert("1.0", result)
            self._save_current(silent=True)
            messagebox.showinfo("生成完成", "已生成方案，可直接在下方编辑；不满意可点“重新生成”。", parent=self)

        self._async(task, "模型正在生成，请稍候…", done)

    def _preview_final(self):
        name = self.wizard["name"]
        self._save_current(silent=True)
        content = storage.compose_final(name)
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", content)
        storage.save_step(name, "final", content, 6)

    def _export_final(self):
        name = self.wizard["name"]
        content = self.result_text.get("1.0", "end").strip()
        if not content:
            messagebox.showinfo("提示", "请先点“汇总预览”。", parent=self)
            return
        storage.save_step(name, "final", content, 6)
        try:
            target = storage.export_final(name, content)
        except Exception as exc:
            messagebox.showerror("导出失败", str(exc), parent=self)
            return
        txt = storage.read_meta(name).get("final_export_txt", "")
        messagebox.showinfo(
            "导出成功",
            "文档已生成到桌面：\n%s\n%s" % (target, txt),
            parent=self,
        )

    def _next_step(self):
        if not self._save_current(silent=True):
            return
        if self.wizard["index"] < 6:
            self.wizard["index"] += 1
            storage.update_meta(self.wizard["name"], current_step=self.wizard["index"])
            self.build_wizard()

    def _goto_step(self, index):
        name = self.wizard["name"]
        current = self.wizard["index"]
        meta = storage.read_meta(name)
        completed = meta.get("completed") or []
        if index > current and STEPS[index][0] not in completed:
            messagebox.showinfo("提示", "请先完成前面的步骤。", parent=self)
            return
        if index != current:
            if not messagebox.askokcancel(
                    "修改步骤", "修改该步骤后，其后续步骤内容会被清空，是否继续？", parent=self):
                return
            self._save_current(silent=True)
            storage.clear_steps_after(name, index)
            storage.update_meta(name, current_step=index)
            self.wizard["index"] = index
            self.build_wizard()

    def _cancel_dialog(self):
        win = tk.Toplevel(self)
        win.title("取消")
        win.geometry("400x180")
        win.transient(self)
        win.grab_set()
        tk.Label(win, text="请选择取消方式：", font=FONT, bg="#FFFFFF").pack(pady=(22, 14))

        def all_cancel():
            self._save_current(silent=True)
            win.destroy()
            self.show_home()
            messagebox.showinfo("已保留", "当前进度已保留到草稿箱。", parent=self)

        def step_cancel():
            name = self.wizard["name"]
            index = self.wizard["index"]
            win.destroy()
            storage.clear_current_and_after(name, index)
            self.wizard["index"] = max(0, index - 1)
            self.build_wizard()

        frame = tk.Frame(win, bg="#FFFFFF")
        frame.pack()
        tk.Button(frame, text="全部取消（保留草稿）", font=FONT, bg=PRIMARY, fg="white",
                  relief="flat", command=all_cancel, padx=12, pady=6).pack(side="left", padx=6)
        tk.Button(frame, text="取消该步骤", font=FONT, relief="flat",
                  command=step_cancel, padx=12, pady=6).pack(side="left", padx=6)
        tk.Button(frame, text="返回", font=FONT, relief="flat",
                  command=win.destroy, padx=12, pady=6).pack(side="left", padx=6)

    def _import_media(self):
        files = filedialog.askopenfilenames(
            title="选择视频或照片",
            filetypes=[("媒体文件", "*.mp4 *.mov *.avi *.mkv *.flv *.wmv *.jpg *.jpeg *.png *.webp *.bmp *.gif")],
        )
        if not files:
            return
        name = self.wizard["name"]
        for path in files:
            kind = "image" if media.kind_of(path) == "image" else "video"
            storage.add_media(name, path, kind)
        self.build_wizard()

    def _import_music(self):
        files = filedialog.askopenfilenames(
            title="选择音乐文件",
            filetypes=[("音频文件", "*.mp3 *.wav *.m4a *.flac *.aac *.ogg")],
        )
        if not files:
            return
        name = self.wizard["name"]
        for path in files:
            storage.add_media(name, path, "music")
        self.build_wizard()


def main():
    app = App()
    app.mainloop()
