# 构建《诡秘之夜》汉化测试版

> [!NOTE]
> 通用的构建、安装与验收要求见 [构建规范](docs/BUILD_STANDARD.md)、[安装与恢复规范](docs/INSTALLATION_STANDARD.md) 和 [验收标准](docs/ACCEPTANCE.md)。本页记录本作实际使用的输入、命令、输出与可逆回滚步骤。

## 近期关键变更与专题入口

- **存档字码兼容与全量审计（2026-11-08）**：主字码由 `locales/<locale>/font-mapping.json` 固定，普通构建不再按字符集重新排序，新字须显式追加。当前码本保留旧版 1,433 个分配并追加“喂”，共 1,434 字；镜像与可选 HD 字库须配套重建，记忆卡不自动修改。全量审计工具 `tools/audit_save_labels.py` 覆盖 142 个房间字段、固定基线旧字节、32 字节房名容量及卡槽/备份块；`save_text_history` 门禁独立校验 162 个旧文本/字节对。卡内另发现 20 条原文快捷语显示问题，仍在开放清单中。详见 [SAVE_LABEL_COMPATIBILITY.md](docs/SAVE_LABEL_COMPATIBILITY.md) 和 [SAVE_TEXT_AUDIT.md](docs/SAVE_TEXT_AUDIT.md)。
- **运行画面反馈与 HD 字库修正**：九张玩家截图涉及的取样边界、按钮 UV、同图异名漏译及待查 GS 接缝见 [RUNTIME_IMAGE_FEEDBACK.md](docs/RUNTIME_IMAGE_FEEDBACK.md)。当前已实装 **195 张 TIM2 / 365 个物理成员 / 512 个图字字段**、15 张既有高清图字及 8 页高清主字库（下文 `e97f` 的 191 / 359 / 505 / 11 为历史记录）。高清 ASCII 与字形留白取样修正见 [HD_FONT_SAMPLING.md](docs/HD_FONT_SAMPLING.md)。
- **即时演算过场字幕（可选）**：仅在显式传入 `--subtitle-catalog locales/zh-CN/subtitles.json` 时启用，普通构建默认关闭。当前目录含玩家听审回填的 10 条字幕（覆盖 5 个场景，其中 C012 称呼为基于剧情上下文的消歧推断），并非全部 47 个场景。接口、草稿拒绝、验证与听审网页见 [CUTSCENE_SUBTITLES.md](docs/CUTSCENE_SUBTITLES.md)、[CUTSCENE_AUDIO.md](docs/CUTSCENE_AUDIO.md) 与 [听审回填记录](docs/SUBTITLE_LISTENING_20261106.md)。

## 输入与环境要求

- **支持原盘**：韩版 PS2 **SCKA-20055**，精确大小 `1,696,530,432` 字节，SHA-256：
  `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`
  完整版本清单位于 `assets/game-version.json`，未知版本会被拒绝写入。
- **运行环境**：Python 3.11+，基础构建与核心测试依赖锁定在 `requirements.txt`（未安装可选 `requirements-hd.txt` 时，区域掩码、调色板与对比面板测试仍以纯 Python/Pillow 实跑，仅重度 4× 矩阵投影测试自动 `skipped`；安装 `requirements-hd.txt` 后全部实跑）。
- **字体来源**：按 revision、URL 和 SHA-256 锁定的 Noto Sans CJK SC Regular（通过 `tools/fetch_font.py` 获取，不依赖本机系统字体）。正文构建不依赖上游英文资源。

## 标准构建与验证步骤

在仓库根目录执行（PowerShell）：

```powershell
python -m pip install -r requirements.txt
python -X utf8 tools/fetch_font.py
$env:PYTHONPATH = 'src'
python -X utf8 -m unittest discover -s tests
python -X utf8 tools/verify_build.py --kind baseline --iso "[full2]미스틱 나이츠(K).iso"
python -X utf8 tools/validate_translations.py --iso "[full2]미스틱 나이츠(K).iso"
python -X utf8 tools/build_locale.py --iso "[full2]미스틱 나이츠(K).iso" --locale zh-CN --output build/full-text
python -X utf8 tools/verify_build.py --kind modified --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json
python -X utf8 tools/verify_artwork_states.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --catalogue locales/zh-CN/graphics.json
python -X utf8 tools/verify_runtime_patches.py --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json
```

> [!TIP]
> 输出目录（如 `build/full-text`）必须尚不存在。构建会在同级临时事务目录完成后再发布，绝不覆盖已有镜像。构建与修改版验证均支持通过 `--font` 指定同哈希字体文件，省略时默认读取 `build/fonts/` 下的锁定字体。

历次图片反馈修订详见 [IMAGE_FEEDBACK_E97F.md](docs/IMAGE_FEEDBACK_E97F.md)（8 张重绘）、[IMAGE_FEEDBACK_17E7.md](docs/IMAGE_FEEDBACK_17E7.md)（29 项）、[IMAGE_FEEDBACK_E004.md](docs/IMAGE_FEEDBACK_E004.md)（28 项）和 [IMAGE_FEEDBACK_C7.md](docs/IMAGE_FEEDBACK_C7.md)（91 项）。本地左右对照筛查网页的生成与意见回传流程见 [IMAGE_REVIEW.md](docs/IMAGE_REVIEW.md)（由 `tools/build_image_review.py` 直接从最终 ISO 重建，生成的完整图片不提交 Git）。

## 当前配置与构建产物

- **正文与关联文本**：`full-text` 模式要求全部非空正文均有译文——2,176 条逻辑正文（含 142 个场景房间显示名）、2 条原始空白；文档镜像展开后为 2,268 槽，加上 38 个补充 ELF 槽共 2,306 槽。113 个道具名称的 698 处静态引用同步原子回填；270 条网络设置、完整服务协议和网络记忆卡标题一并构建。
- **字库与折行**：主字库当前使用 1,434 个字形（保留文本保护 379 个码位，从 2,065 个候选槽分配），采用 4× 栅格、正面积 BOX 缩小与覆盖阈值，原 metrics、CLUT 与 ASCII 保持不变；网络 PF 为独立字体域。ELF 同时构建源绑定的中文禁行首标点 lookahead（144 字节原指令块 + 46 字节只读表，写入一条已译 C 字符串首个 NUL 后的余量，不扩展 ELF）。
- **图片文字**：全部图像均通过绑定原文字节的可逆像素差分重放，普通构建不需要图像生成服务、OpenCV 或本机创作中间文件。全盘 1,140 张唯一 TIM2 / 2,634 个物理成员均在 `assets/graphics-source-review.json` 中闭合分类；`NETGUI/BG.RGB` 标题使用独立 RGB24 差分。历史上 `e97f` 阶段为 191 张 TIM2 / 359 成员 / 505 字段（另有 2 张按意见恢复原图，保留 2 个 D.I.A 标识与模糊微字），最新运行反馈补充后为 195 张 TIM2 / 365 成员 / 512 字段。旧方块覆盖方案已废弃。`--release` 开关保持关闭，待完整游戏内验收后再发布正式版。

构建输出目录 `build/full-text/` 包含以下文件：

| 文件 | 说明 |
|---|---|
| `Mystic-Nights-zh-CN-full-text.iso` | 独立测试镜像，保持原盘总长度与全部文件 LBA 不变 |
| `DIFF_FILE.mnp.zip` | 本项目可逆稀疏补丁（非 xdelta 格式） |
| `manifest.json` | 源/目标哈希、文本字段、字码映射、名称闭包与图片像素差分清单 |
| `font-preview.png` | 主字库实际 TIM2 回读预览 |
| `network-font-preview.png` | 网络 PF 实际字形回读预览 |
| `ROLLBACK.sh` | Git Bash 反向恢复脚本 |
| `runtime/original/` | 按本盘原 ELF CRC 生成的可选宽屏补丁与金手指 |
| `runtime/localized/` | 按本次汉化 ELF CRC 生成的可选宽屏补丁与金手指 |

### 可选运行补丁的安装

宽屏与三项金手指不烘焙进 ISO，也不会自动安装，各自输出为独立 PNACH 文件（详见 [RUNTIME_PATCHES.md](docs/RUNTIME_PATCHES.md)）。如需通过工具安装，可显式运行：

```powershell
python -X utf8 tools/install_runtime_patches.py --package build/full-text/runtime --data-dir "PCSX2用户目录" --receipt "新的收据目录"
```

安装器会读取现有 `inis/PCSX2.ini` 的 `Folders/Patches` 与 `Folders/Cheats`（不假定程序目录就是用户目录），可选创建本游戏 CRC 专属 INI（拒绝覆盖不同的既有游戏设置），并保留原 PNACH 的逐字节备份与可验证撤销记录。使用 `--settings-from` 可显式将同 profile、同 serial 的旧 CRC 游戏 INI 迁移到新 CRC（与新建偏好标志互斥）。构建与安装工具均不启动模拟器，也不修改 `pcsx2/`、BIOS、记忆卡或存档。

## 补丁应用与可逆回滚

所有输出路径必须指向尚不存在的新文件：

```powershell
python -X utf8 tools/apply_patch.py --input "[full2]미스틱 나이츠(K).iso" --patch build/full-text/DIFF_FILE.mnp.zip --output build/full-verification/applied.iso
```

```bash
build/full-text/ROLLBACK.sh build/full-verification/applied.iso build/full-verification/restored.iso
```

在 Windows PowerShell 中，如果 `bash` 被系统解析为 WSL 入口，请直接调用 Git Bash：

```powershell
& 'C:\Program Files\Git\bin\bash.exe' build/full-text/ROLLBACK.sh build/full-verification/applied.iso build/full-verification/restored.iso
```

反向应用会校验全文件哈希、各段原/新字节及最终恢复哈希，恢复后的镜像与原盘逐字节一致，测试镜像本身保持修改状态。也可以直接使用 `tools/apply_patch.py --reverse`。注意：游戏存档不会随镜像一起回滚。

## 可重放调查与美术导入

```powershell
python -X utf8 tools/prepare_translation.py --iso "原版.iso" --output build/text-template
python -X utf8 tools/extract_auxiliary_text.py --iso "原版.iso" --output build/auxiliary
python -X utf8 tools/inspect_name_links.py --iso "原版.iso" --output build/name-links
python -X utf8 tools/inspect_graphics_text.py --iso "原版.iso" --output build/image-inventory
python -X utf8 tools/inspect_graphics_text.py --iso "原版.iso" --preview-only --manifest assets/graphics-text-slots.json --locale locales/zh-CN/graphics.json --font build/fonts/NotoSansCJKsc-Regular.otf --output build/art-review
```

字体与格式细节见 [TECHNICAL.md](TECHNICAL.md)、[FILE_FORMATS.md](docs/FILE_FORMATS.md) 与 [NETWORK_FONT.md](docs/NETWORK_FONT.md)。

- **TIM2 图片导入**：已完成原分辨率排版与美术复核的 RGBA PNG，可通过 `tools/import_artwork.py` 转为可逆像素差分（`--source` 原 TIM2、`--source-sha256` 原哈希、`--recipe` 提供 `allowed_rectangles` 与 `targets`、`--output` 新 JSON 路径）。导入器只量化到原 CLUT 并立即执行正反向验证，未改像素保持原索引；用法示例见 [ARTWORK_REVIEW.md](docs/ARTWORK_REVIEW.md)。
- **状态与边界回归检查**：配方中可声明 `state_checks`（检查成对状态的笔画核心尺寸与禁止出现的连续横线）和 `clear_regions`（`id`、`rect`、`max_alpha`，如 START 提示四条透明槽边要求 alpha 全为 0）。这些参数归属 locale 美术数据，在导入、普通构建和最终 ISO 回读时自动执行。`ROLLBACK.sh` 在构建时自动设为可执行。
- **无头 RGB24 图片导入**：使用 `tools/import_raw_artwork.py`（recipe 额外声明 `profile=[width,height,3]`，PNG 须为原尺寸 RGB），清单位于 `assets/raw-image-slots.json`，译文与差分位于 `locales/<locale>/raw-images.json` 及 `artwork/`，独立验证源哈希、允许区域、译文绑定与反向恢复。

## 验证记录与本地存储清理

本地交付目录附带 `VERIFICATION.txt`，保存完整命令、输入、输出、退出码与回滚结果。磁盘清理策略与归档记录见 [BUILD_STORAGE.md](docs/BUILD_STORAGE.md)（仅保留原盘与最新测试 ISO 两份镜像，完整游戏文件与原始贴图不提交 Git）。

## 可选高清贴图与高清字库

原生 ISO 与可选 PCSX2 高清替换包相互独立：

- **同稿高清图字（现行 195 源流程）**：先用 `tools/port_texture_pack.py` 从外部 `20055_HD_Textures` 生成经过来源/材质筛选的基包，再用 `tools/build_hd_localization.py` 在高清底图上直接绘制全部 195 个中文 TIM2 源（早期的“15 高清 + 180 原生回退”仅作为历史兼容基线）。详见 [HD_LOCALIZATION.md](docs/HD_LOCALIZATION.md) 和 [EXTERNAL_HD_PORT.md](docs/EXTERNAL_HD_PORT.md)。
- **4× 高清主字库与独立高清图字包**：主字库从锁定轮廓以 4× 重新栅格，独立重建、安装到真实 `Textures` 目录及回滚步骤见 [HD_TEXTURES.md](docs/HD_TEXTURES.md)。
