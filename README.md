# 剪辑辅助（视频剪辑方案生成器）

一个本地桌面端的「文字辅助剪辑」工具：输入视频主题和简短想法，调用大模型自动扩写成一套可直接照做的剪辑方案（主题 / 效果 / 音频 / 素材 / 文本 / 特效转场 / 最终文档），面向剪映等剪辑软件。

> 当前版本：**v1.3.2**（版本唯一来源 `core/version.py`）
> 纯 Python + tkinter，无第三方 GUI 依赖；发布版用 PyInstaller 打包为单文件 exe（内置 ffmpeg）。

## 功能

- **七步创作向导**：主题 → 效果 → 音频 → 素材 → 文本 → 特效转场 → 最终文档，逐步填写、可回看修改、支持草稿箱保存。
- **大模型驱动**：OpenAI 兼容接口，内置三种服务商预设——
  - Google Gemini（`gemini-2.5-flash`，免费层，推荐）
  - 阿里云百炼通义千问（`qwen-vl-max-latest`，新用户免费额度）
  - DeepSeek（`deepseek-chat`，自备 Key，按量计费）
- **画面分析**：可导入视频/照片，模型给出保留区间、排放顺序、音乐卡点对齐建议。
- **音乐方案**：推荐具体歌曲/版本/来源，给出音量、淡入淡出、变速、卡点参数，也支持自主上传。
- **离线演示模式**：未配置 API Key 时，基于真实输入生成标注「演示模式」的示例模板，不会用写死的无关文案冒充生成结果。
- **更新检查**：应用内可读取更新清单（`release/version.json` 模板）检查新版本。

## 安全说明（重要）

- **本项目不内置任何 API Key**。程序在「设置」里由使用者自行填写 Key，保存在本机 `%APPDATA%\JianjiAssistant\config.json`。
- **请勿把 `config.json` 或任何 `key.txt` 提交到仓库**。`.gitignore` 已排除这些文件。
- 免费层服务的数据使用政策请以各服务商官方说明为准。

## 目录结构

```
main.py              程序入口
build_release.py     一键打包发布版（需 ffmpeg，见下）
core/
  config.py          配置管理、服务商预设、草稿箱路径
  llm.py             大模型调用（OpenAI 兼容，含重试/错误分类）
  generator.py       七步方案生成逻辑
  media.py           素材/图片/视频处理
  storage.py         草稿箱与步骤状态
  variety.py         多样化模板
  version.py         版本号与更新检查
ui/
  app.py             tkinter 桌面界面
assets/
  app_icon.ico       应用图标
release/
  version.json       更新清单模板
```

## 本地运行

```bash
# Python 3.13；tkinter 为标准库
python main.py
```

首次运行请在「设置」里选择服务商并填写自己的 API Key。

## 打包发布

```bash
# 需先安装 PyInstaller，并设置 ffmpeg 路径（环境变量 FFMPEG_PATH 或在 PATH 中）
python build_release.py
```

产物在 `release/剪辑辅助_v<版本>.exe`，同时生成 `version.json` 更新清单模板。

## License

MIT
