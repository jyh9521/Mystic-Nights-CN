# 来源与许可

> [!NOTE]
> 组件清单与归属记录规范见 [许可清单规范](docs/LICENSING_STANDARD.md)。本页与根目录的正式许可文件决定实际授权与署名边界。

## 项目自编内容

- `src/`、`tools/`、`tests/` 中本项目编写的代码与工具：**MIT** 许可，见 `LICENSE`。
- 本项目原创的简体中文译文：**CC BY-SA 4.0** 许可，见 [LICENSE-translations.md](LICENSE-translations.md)。
- 译文表中包含的韩文原文、原游戏文本与资产仍归原权利人所有，译文许可不覆盖原游戏内容或商标。

## 上游研究参考

| 项目 / 来源 | 作者 | 参考版本 | 使用方式与边界 |
|---|---|---|---|
| [Mystic Nights Translation](https://github.com/jeremydecola/Mystic-Nights-Translation) | Jeremy DeCola 及其翻译协作者 | `d58734cccf29b702330d131ea981de45512d3b76` | 参考资源定位、原英对照、道具关联与文档分页陷阱；不将完整英文资源作为构建输入 |
| [PS2 Memory Card File System](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/Reference/PS2-MemoryCardFileSystem.htm) | Ross Ridge（mymc 研究，PCSX2 保存版） | PCSX2 `v2.9.155` | 依据公开结构定义独立实现只读记忆卡解析器，未复制 PCSX2 或 mymc 源码 |
| [PCSX2 宽屏补丁参考](https://github.com/PCSX2/pcsx2_patches/blob/93300862caa6498bfbadcd21a5857e458828360d/patches/SCKA-20055_83B9AE36.pnach) | Arapapa | `93300862caa6498bfbadcd21a5857e458828360d` | 参考 16:9 的三个地址/常量并逐条核对本盘原指令；分组工具、版本校验、CRC 计算与三项金手指均独立编写 |
| [PCSX2 Elfheader.cpp](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/Elfheader.cpp) | PCSX2 团队 | 公开参考 | 依据公开的 ELF XOR CRC 行为独立实现，未复制源码 |

> [!NOTE]
> 上述 `Mystic-Nights-Translation` 与 `pcsx2_patches` 仓库根目录未见覆盖全部内容的显式开源许可证，本项目不将上游商业二进制、图片、补丁合集或第三方工具重标为 MIT。当前代码均独立实现，所有关键格式与指令结论均已基于本地韩版原盘字节重新核验；仓库已清理完整游戏二进制与旧工具打包材料，本地参考提取物与存档快照均留在被 Git 忽略的 `build/` 目录中。

## 字体与依赖组件

| 组件 | 许可与来源 | 分发方式 |
|---|---|---|
| Noto Sans CJK SC Regular | SIL OFL 1.1 · [noto-cjk](https://github.com/notofonts/noto-cjk) | 按 `assets/font-source.json` 下载并校验，保留原许可 |
| Pillow | HPND · [Pillow](https://github.com/python-pillow/Pillow) | 通过锁定依赖安装，不捆绑二进制 |
| fontTools | MIT · [fonttools](https://github.com/fonttools/fonttools) | 通过锁定依赖安装，不捆绑二进制 |
| `xxhash==3.6.0`（可选高清依赖） | BSD-2-Clause（Python 包与底层 xxHash） | 通过锁定依赖安装，不捆绑二进制 |
| NumPy 2.5.1（可选高清采样依赖） | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` | 通过锁定依赖安装，不捆绑二进制 |

构建生成的字体图集仍遵循对应字体许可，未修改像素来自玩家本地原盘；仓库仅发布重建方法与稀疏差分，不提交完整图集或 RES。

## 可选高清显示与外部高清包

- **PCSX2 高清替换接口**：PSMT8 地址/哈希、精确 CLUT 文件名及 PNG 原始 alpha 行为依据 PCSX2 **v2.9.155** 的 `GSTables.cpp`、`GSTextureCache.cpp`、`GSTextureReplacements.cpp` 与 `GSXXH.cpp` 公开行为独立实现，未提交或复制任何 GPL 模拟器源码。
- **本地外部高清包适配**：2026-11-07 玩家指定的本地 `20055_HD_Textures` 包含 9,207 个 DDS，其作者、发布版本与再分发许可均未判定。本项目的适配与同稿高清工具均独立编写，不将外部素材标为 MIT 或本项目原创；完整输入、兼容包与纹理仅保留在被 Git 忽略的 `build/` 及本地安装目录，仓库只保存受源绑定的编辑区域差分/细节配方。详见 [EXTERNAL_HD_PORT.md](docs/EXTERNAL_HD_PORT.md) 与 [HD_LOCALIZATION.md](docs/HD_LOCALIZATION.md)。

## 原版游戏资源

《Mystic Nights》原版游戏由 **N-Log Soft** 开发、**Sony Computer Entertainment Korea** 发行。游戏 ISO、ELF、RES、视频、音频、模型与原字体均归原权利人所有，不作为本项目自有内容授权。原始镜像、测试镜像、提取目录以及 PCSX2 程序、BIOS、配置和玩家存档均不纳入仓库。
