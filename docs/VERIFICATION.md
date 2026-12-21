# 离线构建与验证台账

> [!NOTE]
> 本页按时间倒序保留 2026-11-04 至 2026-11-06 期间各里程碑的离线构建、独立回滚与干净源码重建记录（均未启动模拟器或游戏，完整原始命令与绝对路径日志保存在本地 `build/full-text/VERIFICATION.txt`）。
> 2026-11-06 听审字幕版、2026-11-07 同稿高清汉化及 2026-11-08 存档字码兼容修复的最新镜像身份（当前标准 ISO SHA-256 `07729d5461291d94ac85b49e6f9b71b87c1292cc7083570579bc35af33c01c80`），请分别查阅 [SUBTITLE_LISTENING_20261106.md](SUBTITLE_LISTENING_20261106.md)、[DROP_HD_TEXTURES.md](DROP_HD_TEXTURES.md)（高清功能已移除）、[SAVE_LABEL_COMPATIBILITY.md](SAVE_LABEL_COMPATIBILITY.md) 和 [BUILD_STORAGE.md](BUILD_STORAGE.md)。

## 2026-11-06：运行截图、HD 字库与异名漏译修正

- **可重建源码提交**：`ea8e4290b79ec3cdfa4888c5a613881e6dd3ce5a`
- **标准 ISO**：`820af76e83fdeddf79d067f53b604f0c67c08178bcec0a10afc564c01d2fd89a`（`1,696,530,432` 字节，25,942 个可逆区间；原盘保持 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`）。详情见 [RUNTIME_IMAGE_FEEDBACK.md](RUNTIME_IMAGE_FEEDBACK.md)。
- **增量与测试**：相对 `d8db7a92` 仅改 5 RES / 12 物理 TIM2 / 8 张唯一图（新增 4 张异名场景载体、7 字段，合计 195 TIM2 / 365 成员 / 512 字段 + RGB24）。Python 单测由 385 增至 435 项、3 组 JS、18 对状态、123 透明/恒 alpha 区、264 块源材质（195 保留 / 69 改变）与 18 锚点组通过；主字库 1,433 映射字 + 95 ASCII 重栅格且未引用留白 alpha 清零。
- **重建、回滚与安装**：17 个 JSON 规范 LF 后干净归档重建 1,387 件输出（40 核心/HD + 1,347 筛查）逐字节一致；独立副本正向一致、标准 `ROLLBACK.sh` 恢复全部 `1,696,530,432` 原盘字节并复验通过；Textures 目录更新为 15 图字 + 8 字库（退休 4 个旧键，隔离验证 `旧19 → 新23 → 旧19` 恢复）。筛查页 1,141 稳定编号（默认 198、8 修复待复查、164 旧认可继承）。

## 2026-11-06：定稿冻结重建与存储清理

- 从提交 `324c36471ab801d18082098ebc55d584199e76d5` 干净重建，ISO 保持 `d8db7a92b894bc6c20a4e6f5dcf1e9ec08fc066c321fa5d8edb1e8377f4cec0e`（385 项 Python、2 套 JS、1,379 件交付与筛查文件逐字节一致，独立回滚复验通过）。
- 清理 13,141 件旧文件（`7,375,899,949` 字节），2,628 份技术资料归档为 `87,328,642` 字节，净回收 `7,288,571,307` 字节（详情与记录器文件名修正见 [BUILD_STORAGE.md](BUILD_STORAGE.md) 与 [PITFALLS.md](PITFALLS.md)）。

## 2026-11-06：e97f 八张完整重绘交付

- **源码提交**：`50eef7b0714cd8e4acbb07842926bc804c78d942`；**ISO**：`d8db7a92b894bc6c20a4e6f5dcf1e9ec08fc066c321fa5d8edb1e8377f4cec0e`（相对前版增量 8 张 / 9 成员 / 5 RES，719 盘文件不变）。详情见 [IMAGE_FEEDBACK_E97F.md](IMAGE_FEEDBACK_E97F.md)。
- 基线 378 / 修改后 385 项 Python、两组 JS 与真实 HTML 165 条意见往返通过；1,379 件干净源码重建一致；17 对状态、196 源材质样本、11 图字 + 8 字库 PNG 及独立 `9 → 11 → 9` 恢复与 ISO 完整回滚通过；清理 3,275 件临时文件（`7,017,345,233` 字节）。

## 2026-11-06：意见 17e7 二十九项修订交付

- **ISO**：`e97f16be5996953d86820b5f7d8f6e5a719cb025b736c1645578ef290a7d7a79`（增量 29 张 / 60 成员 / 32 RES，164 项同哈希认可继承）。详情见 [IMAGE_FEEDBACK_17E7.md](IMAGE_FEEDBACK_17E7.md)。
- 基线 369 / 修改后 378 项 Python、两组 JS 与真实 HTML 165 条往返通过；1,377 件重建一致；156 源材质样本、9 图字 + 8 字库 PNG 与独立回滚通过；清理 4,637 件临时文件（`10,550,959,207` 字节）。

## 2026-11-06：意见 e004 二十八项修订交付

- **ISO**：`17e7dc6d9e2f4138493975f0b8697744f4347fdd71af46284e94b173b4e2a44d`（24,504 区间，差分 SHA-256 `7fadfe9d5d5d6b03556fddfb868e9b21872ddcbc5d69bfe60c736c1fbf9c7b05`；反馈文件 104,717 字节，SHA-256 `576aa60d674aea1568b23be75d23f29c9711aea9025968c27311888a445573d0`）。详情见 [IMAGE_FEEDBACK_E004.md](IMAGE_FEEDBACK_E004.md)。
- 相对 `e004382f` 仅改 28 TIM2 / 70 成员 / 34 RES（相对原盘仍 77 文件）；Python 由 365 增至 369 项、两组 JS、13 对胶囊、4 组控制器、130 源材质样本（66 保留 / 64 改变）通过。
- 筛查页 1,339 PNG / 1,343 文件一致；菜单高清键更新为 `de1430d7758e480-28b27f92b46f3d61-00002253.png`；提交 `625552aabe5da3f10589fac1f8ae82f34e96a8bb` 干净归档重建 1,369 件输出一致，独立回滚通过。

## 2026-11-05：意见 c7 九十一张图修订

- **ISO**：`e004382f45ae9c9a5a4d2b076db16e819102946aa53cba3b157e3a112aebfce3`（24,593 区间；相对 `c7c2d8c2` 改 47 盘文件 / 193 成员 / 91 源图，89 修订 + 2 恢复原图，累计 191 TIM2 / 359 引用 / 502 字段 + RGB24）。详情见 [IMAGE_FEEDBACK_C7.md](IMAGE_FEEDBACK_C7.md)。
- 365 项 Python 与两组 JS 测试通过；页脚不等距基线 `8/8` 降至 `0/8`；29 锚点组、18 状态对、28 尺寸组、9 透明边界及 52 保留 / 12 改变材质校验通过；真实浏览器 94 条导入导出验证通过；菜单键更新为 `169a7046184c6930`。
- 提交 `9d74a5f17cb777f8681e57d32b95ee72aad0f628` 干净归档重建 1,369 件一致，Git Bash 独立回滚通过；清理 4,535 件临时文件（`10,487,913,753` 字节）。

## 2026-11-05：全量图像复核与反馈网页

- **ISO**：`c7c2d8c2e33f809e27927ce815e2c9ab3748ac8df9cb1bc839403c0157931f1b`（24,160 区间；相对 `8e2277f3` 修复 8 图 / 20 成员 / 15 盘文件，64 块旧样本 `64/64 → 0/64`）。
- 357 项 Python、两组 JS、18 状态对 / 21 透明边界 / 49 尺寸组通过；筛查页 1,341 PNG + 4 入口文件回环 HTTP 200 且浏览器导入导出通过；补回 PCSX2 缺失的 9 张 PNG。
- 提交 `6ca1fbcb4151e4b680e16c35d22435c190b1f1bf` 干净归档重建 1,371 件（26 核心 + 1,345 网页）一致，正反向副本一致；清理 1,841 件临时文件（`8,725,286,608` 字节）。

## 2026-11-05：完整主菜单无字内床

- **ISO**：`8e2277f33d3d9bb68ad8b0ff74504636e69ad8cece0b2161e7a22fe5d4738b68`（相对 `f4e6bfbc` 仅改 `RES/LOGO.RES:L001_004.TM2` 的 4,815 索引，新主图 `99ebe95b`，8 块旧暗纹样块 `8/8 → 0/8`，12 个高清前景 RLE 不变，菜单键更新为 `794c4ae416f3c9ef`）。
- 提交 `bddc245dc5d1fe10580d3ec4c5dd7ae451a1a05d` 干净归档重建 26 件一致，350 项测试与隔离正反向通过；清理 463 件临时文件（`6,914,795,017` 字节）。

## 2026-11-05：恢复既有字稿与八项反馈修正

- **分支与原盘**：`master`，原盘 SHA-256 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`，差分 24,021 区间。

| 文件 | SHA-256 |
|---|---|
| `Mystic-Nights-zh-CN-full-text.iso` | `f4e6bfbcf6e5153a09818199388af792e639923b8613e0bc7c012acd73c250bf` |
| `DIFF_FILE.mnp.zip` | `2b5e3839c49a048acc37cd8bf113de03b39b66b10a960df759a962591792f22e` |
| `manifest.json` | `3cff2f6722f4493785779cfe2fd817a637229e0db5d42f72b9fb7853ed9d419f` |
| `ROLLBACK.sh` | `307d0f2e92a2ce94a8697b5d2cc08ff99f291c817271488c7cb5e08a598044ae` |

- 源绑定 18 图 / 54 引用独立回读（主菜单恢复 `5722e343…` 彩色字稿，193 纹理 / 361 成员 / 504 字段），全量 2,487 字段移除 25 处多余句号；新 ELF SHA `20de884f0728dc3303932a1622cc5de351e983469b45bb94b7cde19b0f7cbf27`（CRC 仍 `634DBCA7`），13 可选指令与 10,752 纵轴夹具通过。
- 提交 `7ec6ecd27a0ed9887f0ad70562d445a271210831` 干净归档重建 26 件一致，清理 842 件临时文件（`8,629,791,866` 字节）。

```text
python -X utf8 tools/verify_build.py --kind baseline --iso "[full2]미스틱 나이츠(K).iso"
BASELINE PASS files=724 resources=209 scripts=179 source_slots=2306
SHA256 4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b
EXIT_STATUS 0
python -X utf8 -m unittest discover -s tests
Ran 350 tests
OK
EXIT_STATUS 0
python -X utf8 tools/verify_build.py --kind modified --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --font build/fonts/NotoSansCJKsc-Regular.otf
MODIFIED PASS strings=2306 glyphs=1433 changed_files=77 unchanged_files=647 lba=unchanged
SHA256 f4e6bfbcf6e5153a09818199388af792e639923b8613e0bc7c012acd73c250bf
EXIT_STATUS 0
```

## 2026-11-05：START 外缘修正与 PCSX2 运行补丁安装

- 完整替换 `L001_004.TM2` 的 `[0, 225, 214, 31]`（相对 `aae84a…` 仅改 2,813 索引，上沿非透明像素由 `781` 降至 `0`，新 `L001_004` SHA `0427965abaf88f9b58601b06cc52b9cb6f7238d5542cf8c2513529ffc27fb82a`）；差分 `10,444,679` 字节 / 23,772 区间。
- 显式安装器将 `patches/SCKA-20055_634DBCA7.pnach`、`cheats/SCKA-20055_634DBCA7.pnach` 与 `gamesettings/SCKA-20055_634DBCA7.ini` 安装至用户目录（16:9 预选、金手指总开关开启、三项默认不选，收据保存于 `build/start-prompt-fix/runtime-installed/`）。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| ISO | `9e166e6f9aec5574ee72a2219691cde500d3d6e07239c006c166ea8298b3c858` |
| `DIFF_FILE.mnp.zip` | `9f26fe50384ab49d239f862c1ef62a1f8cb6c351a8543c491abb13a1bd74749d` |
| `manifest.json` | `cf6cb3bd010c2ebe2c6daf452fd6b1cee4bb0bfc4e42374a1ef80df29bd02818` |
| `ROLLBACK.sh` | `307d0f2e92a2ce94a8697b5d2cc08ff99f291c817271488c7cb5e08a598044ae` |

```text
python -X utf8 tools/verify_build.py --kind baseline --iso "[full2]미스틱 나이츠(K).iso"
BASELINE PASS files=724 resources=209 scripts=179 source_slots=2306
SHA256 4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b
EXIT_STATUS 0
python -X utf8 tools/verify_build.py --kind modified --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --font build/fonts/NotoSansCJKsc-Regular.otf
MODIFIED PASS strings=2306 glyphs=1433 changed_files=77 unchanged_files=647 lba=unchanged
SHA256 9e166e6f9aec5574ee72a2219691cde500d3d6e07239c006c166ea8298b3c858
EXIT_STATUS 0
python -X utf8 tools/apply_patch.py --input "[full2]미스틱 나이츠(K).iso" --patch build/full-text/DIFF_FILE.mnp.zip --output build/start-prompt-fix/applied.iso
{"mode": "apply", "output": "build/start-prompt-fix/applied.iso", "ranges": 23772, "sha256": "9e166e6f9aec5574ee72a2219691cde500d3d6e07239c006c166ea8298b3c858", "size": 1696530432}
EXIT_STATUS 0
"C:/Program Files/Git/bin/bash.exe" -c "test -x build/full-text/ROLLBACK.sh && build/full-text/ROLLBACK.sh build/start-prompt-fix/applied.iso build/start-prompt-fix/restored.iso"
{"mode": "rollback", "output": "build/start-prompt-fix/restored.iso", "ranges": 23772, "sha256": "4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b", "size": 1696530432}
EXIT_STATUS 0
python -X utf8 tools/verify_build.py --kind baseline --iso build/start-prompt-fix/restored.iso
BASELINE PASS files=724 resources=209 scripts=179 source_slots=2306
SHA256 4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b
EXIT_STATUS 0
BYTE_COMPARE PASS forward=identical rollback=identical original=preserved modified=retained
EXIT_STATUS 0
```

提交 `d1f1ac2e05e1f7628b413a4748264a82a2ee75c3` 干净归档重建 11 件输出一致（297 项单测通过），清理 388 件临时文件（`6,853,855,575` 字节）：

```text
python -X utf8 tools/install_runtime_patches.py --package build/full-text/runtime --data-dir "C:/Users/noway/Documents/PCSX2" --receipt build/start-prompt-fix/runtime-installed --enable-patch 16比9宽屏 --allow-cheats
RUNTIME INSTALL PASS files=3 crc=634DBCA7 state=installed
EXIT_STATUS 0
REBUILD PASS files=11 iso=identical patch=identical manifest=identical previews=identical rollback_script=identical runtime=identical
EXIT_STATUS 0
INSTALLED READBACK PASS pnach=2 game_ini=1 crc=634DBCA7 wide=selected cheat_groups=0 global_ini=unchanged emulator=not-started
EXIT_STATUS 0
CLEANUP PASS files=388 bytes=6853855575 original=preserved modified=retained runtime_receipt=retained
EXIT_STATUS 0
```

## 2026-11-05：全盘图字复核、禁行首标点与可选运行补丁

- 完成 1,140 TIM2 / 2,634 引用全盘分类（187 汉化纹理 / 343 成员 / 492 图字，见 [ARTWORK_AUDIT.md](ARTWORK_AUDIT.md)）、142 房间 ALIAS、91 条括号单句、144 字节 `RenderString` 禁行首 lookahead、1,433 BOX 字形与 4 组可选 PNACH（原版 CRC `2383B74A`，中文 CRC `634DBCA7`）。差分 `10,442,604` 字节 / 23,767 区间。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| `Mystic-Nights-zh-CN-full-text.iso` | `aae84a054389d481f1bf735038b532f9d81bb4558d49f3adc28696ed59ff4746` |
| `DIFF_FILE.mnp.zip` | `6292198955a1e501650b67d7b69199f63f3192b2e7ad04bd96ece81cb417244b` |
| `manifest.json` | `d34f50d62785f88695bc7839955d6585f7647f4a81f574d41d4b08e6841280e5` |
| `ROLLBACK.sh` | `307d0f2e92a2ce94a8697b5d2cc08ff99f291c817271488c7cb5e08a598044ae` |

```text
python -X utf8 tools/verify_build.py --kind baseline --iso "[full2]미스틱 나이츠(K).iso"
BASELINE PASS files=724 resources=209 scripts=179 source_slots=2306
SHA256 4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b
EXIT_STATUS 0
python -X utf8 tools/verify_build.py --kind modified --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --font build/fonts/NotoSansCJKsc-Regular.otf
TEXT_LAYOUT_REPLAY PASS glyph_keys=1561 explicit_breaks=804 no_line_head_punctuation=pass
TEXT_LAYOUT PASS punctuation_codes=22 code_bytes=144 owner=SCKA_200.55@001522a0
GRAPHICS_SOURCE_REVIEW PASS unique=1140 physical=2634 member_name_variant_closure=complete
GRAPHICS PASS translated=494 installed=492 pending=0 texture_members=343 save_metadata=1
RAW_IMAGES PASS installed=1 resources=1
FULL_PATHS PASS names=113 references=698 network_strings=270 network_glyphs=293 agreement=1 extra_interface=38
FONT_RASTER PASS glyphs=1433 policy={'filter': 'box', 'edge_floor': 24, 'edge_ceiling': 224} original_metrics_cluts=unchanged
MODIFIED PASS strings=2306 glyphs=1433 changed_files=77 unchanged_files=647 lba=unchanged
SHA256 aae84a054389d481f1bf735038b532f9d81bb4558d49f3adc28696ed59ff4746
RUNTIME_PATCHES PASS files=5 groups=4 crc=634DBCA7 disc_features=optional
EXIT_STATUS 0
```

提交 `3cde79e4cc38bb767046aa5cad58cfd3d47c34ee` 干净归档重建 11 件一致（286 项单测、18 对状态回读、16 组合运行夹具与隔离回滚通过），清理 1,825 件临时文件（`13,920,222,726` 字节）：

```text
python -X utf8 tools/apply_patch.py --input "[full2]미스틱 나이츠(K).iso" --patch build/full-audit/delivery/DIFF_FILE.mnp.zip --output build/full-audit/applied.iso
{"mode": "apply", "output": "build/full-audit/applied.iso", "ranges": 23767, "sha256": "aae84a054389d481f1bf735038b532f9d81bb4558d49f3adc28696ed59ff4746", "size": 1696530432}
EXIT_STATUS 0
"C:/Program Files/Git/bin/bash.exe" -c "test -x build/full-text/ROLLBACK.sh && build/full-text/ROLLBACK.sh build/full-audit/applied.iso build/full-audit/release-restored.iso"
{"mode": "rollback", "output": "build/full-audit/release-restored.iso", "ranges": 23767, "sha256": "4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b", "size": 1696530432}
EXIT_STATUS 0
python -X utf8 -m unittest discover -s tests
Ran 286 tests in 4.147s
OK
EXIT_STATUS 0
REBUILD PASS files=11 iso=identical patch=identical manifest=identical previews=identical rollback_script=identical runtime=identical
EXIT_STATUS 0
CLEANUP PASS files=1825 bytes=13920222726 original=preserved modified=retained evidence=preserved
EXIT_STATUS 0
```

## 2026-11-05：主菜单两态字号与白线修正

- **源码提交**：`f018cdbe58b1c365e9cca8db831d09c8dc56c5d0`；仅改 `L001_004.TM2` 四个选中区域 3,119 个索引（原始 SHA `076f1530ee2a270274761a58ee122416255f3215a6e69f22a07694acf6bf39cc` → 修正后 `46209d66a054791c2dda965c8e5846118a0cb146127134bc024d55ed34e889c6`），普通/高亮核心高 `14/14`、`12/13`、`13/13`、`13/13`，四条 59px 白线清零；差分 `8,928,361` 字节 / 20,049 区间。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| `Mystic-Nights-zh-CN-full-text.iso` | `58aa0dd720a0265d5962f23cca812d066365d296c81b8296ef4419d4ededa90e` |
| `DIFF_FILE.mnp.zip` | `f026bf2c7ff3935be459cb9f5921f5915e49eb126af444bea2035ed2d4ded9d0` |
| `manifest.json` | `4a4b41f22fdbf90843ac243b77c9cda8303a4ce11076b0800bcdc75bf1c3f259` |
| `ROLLBACK.sh` | `307d0f2e92a2ce94a8697b5d2cc08ff99f291c817271488c7cb5e08a598044ae` |

```text
python -X utf8 tools/verify_build.py --kind modified --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --font build/fonts/NotoSansCJKsc-Regular.otf
GRAPHICS PASS translated=404 installed=402 pending=0 texture_members=246 save_metadata=1
RAW_IMAGES PASS installed=1 resources=1
FULL_PATHS PASS names=113 references=698 network_strings=270 network_glyphs=293 agreement=1 extra_interface=38
MODIFIED PASS strings=2164 glyphs=1422 changed_files=77 unchanged_files=647 lba=unchanged
SHA256 58aa0dd720a0265d5962f23cca812d066365d296c81b8296ef4419d4ededa90e
EXIT_STATUS 0
"C:/Program Files/Git/bin/bash.exe" -c "test -x build/full-text/ROLLBACK.sh && build/full-text/ROLLBACK.sh build/menu-state-fix/applied.iso build/menu-state-fix/restored.iso"
{"mode": "rollback", "output": "build/menu-state-fix/restored.iso", "ranges": 20049, "sha256": "4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b", "size": 1696530432}
EXIT_STATUS 0
```

268 项测试、`MENU LAYOUT PASS vertical=equal horizontal_difference=1.46% steady_state_only`、`ARTWORK STATES PASS members=1 pairs=4 installed=identical` 与 6 件干净重建一致，清理 320 件临时文件（`6,895,617,398` 字节）。

## 2026-11-05：全部可读文本与图片（136 TIM2 + RGB24）

- **源码提交**：`165bffdbc4bb4c09bc5324799e6c192ec38abbc7`；新增 99 张场景/物品/画廊重绘与 `NETGUI/BG.RGB` RGB24 路径，累计 136 TIM2 / 402 项 / 246 成员 + 1 RGB24；差分 `8,928,251` 字节 / 20,049 区间。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| 测试 ISO | `dd107d508af30b61f0b1a9c98edb7a8659b1c517ffaf014c858138427e03f5d9` |
| 可逆差分 | `c3407a4a38ef9d350f710f9085205b368fe93d911f66f83a9e8df26819f2e68d` |
| `manifest.json` | `1769d16ec9df939d38fc88206a3879abd622ec5c42b1ac0f36f86c316deba1a5` |
| `ROLLBACK.sh` | `307d0f2e92a2ce94a8697b5d2cc08ff99f291c817271488c7cb5e08a598044ae` |

260 项测试、6 件干净重建与隔离回滚复验通过，清理 4 份重复 ISO 等临时文件（`6,788,126,977` 字节）。

## 2026-11-04：界面续批与职员表（37 TIM2）

- **源码提交**：`9f06afab6aae6b3f01fd0fe8ec3466c147c6d8a8`；新增 30 张界面图 / 146 项 / 70 成员（累计 37 张 / 189 项 / 77 成员）；差分 `6,260,043` 字节 / 13,825 区间。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| 测试 ISO | `b6631d64f19363bb90e916ad71fcfb3f6515ebda495e1f36f08f5ed22d4c3948` |
| 可逆差分 | `1bac6066d46be0b48cf51d50baea912140117015e646a485a1db74f7250961ac` |
| `manifest.json` | `c9d6bda4b7d4ccdb8f7f5a4fd728ee8bef76dfd6958249449ca4fe1ca5294e3a` |
| `ROLLBACK.sh` | `307d0f2e92a2ce94a8697b5d2cc08ff99f291c817271488c7cb5e08a598044ae` |

254 项测试、6 件干净重建与隔离回滚通过，清理 6 件临时文件（`6,789,551,696` 字节）。

## 2026-11-04：全文与首批七图重绘

- **源码提交**：`9ae133001157535350df15d81fe0311e7312b880`；2,164 物理正文槽、1,422 主字形、113 名称 / 698 引用、270 网络字段 / 293 映射、完整协议及 7 张原风格界面图（43 项）；差分 `2,330,553` 字节 / 4,648 区间。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| 测试 ISO | `452d2779b858572a05b4bf3478f7a12b8502eec9971912b9676dabb649e66412` |
| 可逆差分 | `f4608b824e23e0e7e59faeb9121142ddc84c686704954a9dfa85dad10743d333` |
| `manifest.json` | `17d5e650f98a09397c9278d0b269ad51514954b1a5ee04c55441fb685fdb27b3` |

248 项测试、6 件干净重建与隔离回滚通过，清理 7 件旧生成文件（`8,485,456,551` 字节）。

## 2026-11-04：首批正文版（`partial`）

- **源码提交**：`90bcd55bf58e00dc626e8e98ee4c60e505e0f101`；装入 340 个物理正文槽（328 逻辑译文）、646 字形，保护 1,356 码位；差分 `1,364,389` 字节 / 3,367 区间。

| 对象 | SHA-256 |
|---|---|
| 原盘 / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| 首批 ISO | `a40878eac2a5645b810d13ed69c8f8d8317ca8d3652f584765e120ced2907e95` |
| 差分 | `b8fde390baeb53bbce8cf592dc4a88a87efe064bd2c9d215d04bcb5967af5ff6` |
| 图集预览 | `a0ed8c21e0fa04ba8a4a77f3a2c90716d3624f06278914239565346d95bb63ce` |

142 项测试、4 件干净重建与隔离回滚通过。

## 2026-11-04：14 条 PoC 里程碑

- **源码提交**：`44c303f7393c49de8f9946b2f75459d36d445f2d`；修改 13 个 ELF 槽、`EVENT.SCR@00000c77` 与 `FONT_8.TM2` 的 47 个中文字形；差分 `22,194` 字节 / 40 区间。

### 输出身份

| 对象 | SHA-256 |
|---|---|
| 原版 ISO / 隔离回滚结果 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| 中文 PoC ISO | `9a36ef04077eed6c492a86184a72eac488d6f7bd021d29f66c50c84d1f2a7d8d` |
| `DIFF_FILE.mnp.zip` | `0b2a4b369b48d4d3bfc973635d225de5cab9450b89e9b6f071f20b1c5d12347b` |
| `font-preview.png` | `9b37fdfd0f505134f621dfaa073e73aabc7f5e0e5384dcc4be629ad449980326` |

### 实测结果

```text
python -X utf8 -m unittest discover -s tests
Ran 97 tests
OK

BASELINE PASS files=724 resources=209 scripts=179 source_slots=14
MODIFIED PASS strings=14 glyphs=47 changed_files=3 unchanged_files=721 lba=unchanged
FONT_INSPECTION glyphs=2539 ascii=95 jamo=94 hangul=2350 textures=8 overlaps=0 anchors=9 dwarf_functions=4
```

原文 SCR 提取/回填逐字节一致，仅改 3 个 ISO 文件，其余 721 文件与全部 LBA/长度不变，干净源码重建与隔离回滚通过。完整重建命令见 [BUILDING.md](../BUILDING.md)，手动测试说明见 [TESTING.md](TESTING.md)。
