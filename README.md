# 《诡秘之夜》简体中文汉化

PlayStation 2 恐怖游戏《Mystic Nights》（韩文名：미스틱 나이츠）的简体中文汉化工程，面向韩版 **SCKA-20055**。全部汉化只以韩文原盘为输入，不依赖英文补丁或外部高清贴图包。

> [!NOTE]
> **当前状态：测试版（尚未正式发布）。**
> 已提取的全部正文、联网文本及可读图片文字均已完成翻译、原风格重绘与离线写入，正在等待完整的游戏内实机/模拟器验收。

## 汉化内容与已知范围

- **剧情与界面文本**：已覆盖全部已提取的剧情对话、场景房间名、系统提示、菜单、道具名称与说明、文档、服务协议及联网设置；已加入中文禁行首标点折行支持。
- **图片文字**：界面、场景标牌、门卡与画廊中的可读图片文字均已按原图风格重绘；原画中过于模糊、无法可靠辨认的手写注释与极小微字保持原貌，不作猜译。
- **可选增强（默认不写入 ISO）**：16:9 宽屏补丁与三项独立金手指，以及显式启用的即时演算过场字幕（目前含 5 个场景 10 条已听审字幕，其余场景待补充）。
- **不提供高清贴图**：自 2026-12-21 起移除 PCSX2 高清字库与高清贴图替换包，只维护原生分辨率汉化，详见 [移除高清贴图记录](docs/DROP_HD_TEXTURES.md)。

更多详情请查阅：

- [手动测试说明](docs/TESTING.md)
- [开发状态](docs/STATUS.md) · [已知问题](docs/KNOWN_ISSUES.md)
- [GitHub Releases](https://github.com/jyh9521/Mystic-Nights-CN/releases)

## 从源码构建

构建前请准备匹配的韩版原盘 ISO、Python 3.11+，并通过脚本下载按哈希锁定的开源字体（Noto Sans CJK SC Regular）。

在仓库根目录执行（PowerShell）：

```powershell
python -m pip install -r requirements.txt
python -X utf8 tools/fetch_font.py
python -X utf8 tools/build_locale.py --iso "原版游戏.iso" --locale zh-CN
```

构建产物默认输出到 `build/full-text/`，不会修改原版 ISO，也不会启动模拟器或改动任何 PCSX2 配置与存档。完整的输入校验、运行时补丁安装及可逆回滚步骤见 [BUILDING.md](BUILDING.md)。

## 项目文档

| 主题 | 文档 |
|---|---|
| 构建、验证与回滚 | [BUILDING.md](BUILDING.md) · [构建规范](docs/BUILD_STANDARD.md) · [安装与恢复规范](docs/INSTALLATION_STANDARD.md) |
| 翻译与中文风格 | [TRANSLATING.md](TRANSLATING.md) · [简体中文风格](locales/zh-CN/STYLE.md) · [全文进度](docs/TRANSLATION_PROGRESS.md) |
| 逆向与文件格式 | [TECHNICAL.md](TECHNICAL.md) · [文件格式](docs/FILE_FORMATS.md) · [技术陷阱](docs/PITFALLS.md) |
| 图片文字 | [图像文字调查](docs/GRAPHICS_TEXT.md) · [原风格重绘](docs/ARTWORK_REVIEW.md) · [移除高清贴图记录](docs/DROP_HD_TEXTURES.md) |
| 过场字幕与补丁 | [即时演算字幕](docs/CUTSCENE_SUBTITLES.md) · [过场语音](docs/CUTSCENE_AUDIO.md) · [宽屏与金手指](docs/RUNTIME_PATCHES.md) |
| 存档兼容与审计 | [存档地名兼容](docs/SAVE_LABEL_COMPATIBILITY.md) · [旧存档复核](docs/SAVE_TEXT_AUDIT.md) |

## 来源与许可

感谢 **Jeremy DeCola** 的 [Mystic Nights 英文化项目](https://github.com/jeremydecola/Mystic-Nights-Translation) 在资源定位与道具关联研究上提供的参考，也感谢 Google Noto 字体项目。

- 本项目自编代码与工具采用 **MIT** 许可（见 `LICENSE`）。
- 原创简体中文译文采用 **CC BY-SA 4.0** 许可（见 [LICENSE-translations.md](LICENSE-translations.md)）。
- 原版游戏文件、韩文原文及第三方组件均归各自权利人所有，详见 [LICENSING.md](LICENSING.md)。

## 维护入口

本项目已接入汉化工程基准 **2.1**（纯文档规范迁移，不影响既有补丁版本或验证状态）。参与维护前请先阅读 [AGENTS.md](AGENTS.md) 与 [规范迁移记录](docs/MIGRATION.md)，并按需查阅 [工程主规范](docs/LOCALIZATION_STANDARD.md)、[验收标准](docs/ACCEPTANCE.md) 与 [README 写作规范](docs/README_STANDARD.md)。
