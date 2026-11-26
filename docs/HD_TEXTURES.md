# 可选 4× 高清字库与独立高清图字包

> [!NOTE]
> **与外部整包的关系**：如果你正在使用外部 `20055_HD_Textures` 完整高清包，请优先查阅现行的 **195 源同稿高清汉化流程** [HD_LOCALIZATION.md](HD_LOCALIZATION.md)（基包来源见 [EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md)）。本页文档说明独立可重建的 8 页 4× 高清主字库、独立高清图字包及其 PCSX2 v2.9.155 兼容细节。

## 存档字码兼容更新（2026-11-08）

主字库现固定旧版 1,433 个分配并追加“喂”字，共 **1,434 字**；新版 8 页高清字库位于 `build/full-text/hd-font/`。195 个图字源与其他材质保持原字节，现有 8,986 个替换文件全部保留，新增 5 个字库哈希键（另 3 页沿用原键）。若重新安装旧外部整包，须最后覆盖安装当前 8 页高清字库。详见 [SAVE_LABEL_COMPATIBILITY.md](SAVE_LABEL_COMPATIBILITY.md)。

## 用途与边界

单纯提高 PCSX2 内部 3D 渲染分辨率不会让原本约 13px 的位图正文变清晰。本项目提供两套独立可重建的 4× PNG 替换包：

- **`hd-font/`（8 页主字库）**：对全部映射中文字形与 95 个可打印 ASCII 从锁定 Noto 轮廓以 48ppem（4×）重新栅格，清理所有 FNT 实际 UV 之外的留白 alpha（防止双线性滤波带出残墨），1,011 个保留字形实际 UV 逐像素不变，原 FNT/字码/字宽/基线不动。详见 [HD_FONT_SAMPLING.md](HD_FONT_SAMPLING.md)。
- **`hd-artwork/`（独立高清图字包）**：随着历次反馈迭代从 1 张扩至 9 张、11 张，至运行反馈版共 **15 张**（含 13、14、15、37、38、46、56、58、59、61、154 及补入的 686、693、748、749，其中 693 为经核对的 CLUT16 显式 TEXA 键，详见 [RUNTIME_IMAGE_FEEDBACK.md](RUNTIME_IMAGE_FEEDBACK.md) 与 [HD_PALETTE_PROFILES.md](HD_PALETTE_PROFILES.md)）。

独立包仅生成受支持的单 mip 精确源 CLUT 键，不覆盖网络 PF 字体、未覆盖图字或影片，也不会自动合并外部高清包。真实 GS 加载与画面效果仍由玩家实机验收。

## 从源码重建

先按 [BUILDING.md](../BUILDING.md) 构建原生 ISO，再在独立目录安装可选锁定依赖（不影响基础构建）：

```powershell
python -m pip install --no-deps --target build/hd-deps -r requirements-hd.txt
$env:PYTHONPATH=(Resolve-Path build/hd-deps).Path
python -X utf8 tools/build_hd_font.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --font build/fonts/NotoSansCJKsc-Regular.otf --output build/hd-font
python -X utf8 tools/build_hd_artwork.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --recipe locales/zh-CN/hd-artwork.json --output build/hd-artwork
```

输出目录须尚不存在。两套包各自持有一个清单，切勿混放后安装；配方仅含源绑定差分与自创前景字形 RLE，不提交完整原贴图或依赖本机创作 PNG。

## 安装与可逆撤销

```powershell
python -X utf8 tools/install_texture_pack.py --package build/hd-font --data-dir "PCSX2用户目录" --receipt build/hd-font-install
python -X utf8 tools/install_texture_pack.py --package build/hd-artwork --data-dir "PCSX2用户目录" --receipt build/hd-artwork-install
python -X utf8 tools/install_texture_pack.py --rollback --receipt build/hd-artwork-install
python -X utf8 tools/install_texture_pack.py --rollback --receipt build/hd-font-install
```

安装器读取现有 `inis/PCSX2.ini` 的 `[Folders] Textures`，输出至 `SCKA-20055/replacements/`（按 **SERIAL**，非 CRC），拒绝符号链接/重解析点，并保存逐字节备份与收据。不会修改全局 INI、其他游戏、BIOS、记忆卡或存档，也不会强行覆盖玩家后续手动改过的文件。

## PCSX2 v2.9.155 兼容细节（Verified）

依据 PCSX2 **v2.9.155** 公开实现独立编写（[GSTextureReplacements.cpp](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/Renderers/HW/GSTextureReplacements.cpp)、[GSTextureCache.cpp](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/Renderers/HW/GSTextureCache.cpp)、[GSTables.cpp](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/GSTables.cpp)）：

- **PSMT8 块内排列**：按 `GSTables.cpp` 的 256 项 `columnTable8` 排列，XXH3-64（默认 secret）输入为逻辑块行序的 256 字节块，而非 TIM2 线性像素序。
- **精确 CLUT 键**：文件名须含精确 CLUT 哈希（`CLUT-less` 可被解析不代表支持通配替换）；256×256 字库 packed bits 为 `00002213`，512×256 菜单为 `00002253`。
- **原始 PS2 RGBA**：PNG 保留原始 PS2 alpha（`0..128`），不乘 2；主字体白色峰值为页 1..7 的 `(148, 148, 148, 106)` 与页 8 的 `(170, 170, 170, 110)`。仅在离线预览合成时转换为显示 alpha。

## 历史菜单键变更记录

以下均为已退休的历史主菜单高清精确键（供旧收据追溯）：

- 完整内床修正版：`794c4ae416f3c9ef`（替代 `66c8052abf7573ce`）
- 意见 `c7` 版：`169a7046184c6930-28b27f92b46f3d61-00002253.png`
- 意见 `e004` 版：`de1430d7758e480-28b27f92b46f3d61-00002253.png`
- 意见 `17e7` 版（9 张图字包）：`411ded3ef93c39c7-28b27f92b46f3d61-00002253.png`
- 意见 `e97f` 版（11 张图字包）：新增 61、154，57（CLUT16）仅修原生
