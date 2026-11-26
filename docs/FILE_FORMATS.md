# 文件格式说明

> [!NOTE]
> 新增格式记录请遵循 [研究与格式规范](RESEARCH_STANDARD.md)。本页中标注为 **Verified** / **Verified offline** 的结论均限定于 `assets/game-version.json` 锁定的韩版 PS2 原盘 **SCKA-20055**。

## 专题格式入口

- **即时演算过场脚本与相机**：CRLF 行命令、6 字节统一节点、24 字节 `CAPTION`、camera BIN 头与同尺寸注入见 [CUTSCENE_SUBTITLES.md](CUTSCENE_SUBTITLES.md)；过场 `SOUND`（8 字节，reader 明确忽略 `POSITION` token `0x151`）及七处 ELF 守卫见 [SUBTITLE_LISTENING_20261106.md](SUBTITLE_LISTENING_20261106.md)。
- **过场音频（VAG / MIH / MIB）**：48 字节 big-endian VAG 头、64 字节 little-endian MIH 头与 MIB 交错布局见 [CUTSCENE_AUDIO.md](CUTSCENE_AUDIO.md)。
- **网络字体（Sony `libpfont` PF）**：完整头、子字体、位图与调色板布局见 [NETWORK_FONT.md](NETWORK_FONT.md)。
- **CLUT16 显式 TEXA 与高清键**：RGB5 左移、显式 TEXA 与精确替换键见 [HD_PALETTE_PROFILES.md](HD_PALETTE_PROFILES.md)。

## 光盘与原生游戏容器

### ISO9660（Verified）

2,048 字节扇区，Primary Volume 标识 `MN`；共 724 个文件、51 个目录（含根目录）。目录记录中的 LBA、长度和卷号双端副本须一致；解析器拒绝越界、多 extent、交错文件、重复路径、目录环和文件/元数据重叠。

构建仅将同长度 payload 写回原 LBA，整盘目录、日期与路径表不变（实现见 `src/mysticnights/iso9660.py`）：

| 文件 | LBA | 字节长度 |
|---|---:|---:|
| `SCKA_200.55` | `826685` | `3428048` |
| `RES/SYSTEM.RES` | `798908` | `2363779` |

### RES 1.30（Verified）

文件头为 12 字节 `31 2e 33 30 00 00 00 00 42 75 69 6c`（`1.30\0\0\0\0Buil`），随后恰有 8 组（代码从 0 起算）。每组以 `u32LE` 成员数开头，紧接各成员（无成员间对齐）：

| 相对成员头偏移 | 长度 | 字段 |
|---|---:|---|
| `0x00` | 32 | CP949/ASCII 名称，NUL 终止 |
| `0x20` | 4 | payload 字节数（`u32LE`） |
| `0x24` | 同上 | 原样 payload |

原盘全部 209 个 RES 均按此结构恰好消耗到文件末尾。第 5 组存放 SCR，已调查场景的第 7 组存放 SCN，其他组语义不猜测。注意：源盘中存在重复的 GEO 成员名，逐成员比对须使用带 `offset` / `size` 的成员记录，不可假定所有成员名唯一。

| 资源 / 成员 | payload 文件偏移 | 长度 |
|---|---|---:|
| `SUBSYS / EVENT.SCR` | `0x22BE34` | `237606` |
| `SUBSYS / ITEM.SCR` | `0x265E7E` | `33754` |
| `SUBSYS / VAMPIRE.SCR` | `0x26E27C` | `10034` |
| `UI/ITEM / DOCUMENT.SCR` | `0x18D2E0` | `28777` |
| `UI/DOCUMENT / DOCUMENT.SCR` | `0x71B04` | `28777` |
| `NETSUB / ITEM.SCR` | `0x7F93E` | `6324` |

工具：`src/mysticnights/resources.py`（仅接受等长替换，保留未知字段与未改字节）。

### SCR 脚本与场景房间名（Verified）

以 `SCR_TYPE ` 开头，ASCII 命令与 CP949 引号字段混排，引号外 `;` 起为注释，字段容量不含两侧引号。稳定 ID 格式为 `MEMBER.SCR@成员内8位十六进制偏移`（跨容器前加 `RES/path:`），如 PoC 剧情 `EVENT.SCR@00000c77`（17 字节，`EVENT_ID=10`，第 133 行，`처음 있는 일이다.` → `这还是头一回。`）。

- `TEXT`、提示与描述为显示字段；`NAME` 等兼作内部查找键的字段独立分类，默认禁止修改；`<BR>`、按键符号与 `printf` 占位符按顺序保护。无改动提取/回填在全部 179 个 SCR 上逐字节一致。
- **SCENEDEF 房间显示名**：`ROOM_SPECIFIC` 段形如 `ALIAS ROOM03 "극나노 세포 연구실"`，`ROOM03` 为键，引号内 CP949 字符串可翻译（共 142 个字段，存入 `text/other.json`）；非 SCENEDEF 或非 `ROOM` 键的 `ALIAS` 保持原样。

### SCN 局部道具结构（Verified 模式，完整格式未验证）

已识别 99 个 `68 00 + name[32] + GEO名称[32]` 局部模式，名称全部落入 113 个规范道具名中。匹配核对完整 NUL 终止名称、前缀与后继 GEO 字段；原 NUL 后的旧填充保持不变，可写容量以原字符串长度为准，不扩展至 32 字节。

### FONT.FNT 与字体 TIM2（Verified，仅限字体）

`FONT.FNT` 位于 `RES/SYSTEM.RES` 的 payload 起点 `0x19fc18`、长度 `35550` 字节。开头 `u32LE = 2539`，随后 2,539 条 14 字节记录（95 ASCII、94 Jamo `A4A1..A4FE`、2,350 韩文音节）：

| 相对记录偏移 | 类型 | 含义 |
|---|---|---|
| `0x00` | `u32LE` | 纹理文件名 djb2 哈希 |
| `0x04` | `u16LE` | 字形键（按数值严格递增） |
| `0x06` | `u16LE` | `x` |
| `0x08` | `u16LE` | `y` |
| `0x0A` | `u16LE` | `width` |
| `0x0C` | `u16LE` | `height` |

非 ASCII 单元宽 13、高 14，`LoadFont` 运行时执行 `Y + 1`、`H - 1`，可见高度为 13；查找代码写死 2,539 条上限。

8 张字体纹理 `FONT_1.TM2`..`FONT_8.TM2` 各 66,624 字节（256×256、8-bit 索引、单图）：

- Magic/版本：`TIM2 04 00 01 00`，16 字节文件头 + 48 字节图片头，像素自 `0x40` 起共 65,536 字节线性排列，其后 1,024 字节 256 色 RGBA CLUT（`clut type = 3` 需交换 bit 3 与 bit 4，PS2 alpha 为 `0..128`）。
- 字体编号与字码顺序相反：`FONT_8` 含 ASCII 与早期字码，`FONT_1` 含末尾韩文。工具：`font.py`、`tools/inspect_font.py`。

### 主字体禁行首标点 lookahead（Verified offline）

原指令 VA `0x155EB0..0x155F40`（文件偏移 `0x55F30` 起，144 字节）替换为标准标量 MIPS 就地查表块：按原规则将下一非 ASCII 字符合成为大端双字节键，查表项为小端 `u16`、以 `0` 结束，不破坏 `v0` glyph 指针及保存寄存器。表写入一条源绑定已译 C 字符串首个 NUL 后的对齐余量（总槽 154 字节，译文超长占用余量时拒绝构建）。

### 辅助文本、NETGUI PF 与 `icon.sys`（Verified）

- **辅助文本**：`NETGUICD.ELF` 含 270 个 UTF-8 NUL 韩文槽（配套 `NETGUI/KOREAN.PF`）；`DATA/AGREE.TXT` 为 8,180 字节 CP949 纯文本（`CR CR LF` 行尾、`<END>` 终止）。`assets/auxiliary-text-sources.json` 锁定主 ELF 38 个补充槽（其中 6 个角色名配方显式声明 1 或 2 字节经核对为零的最小 `padding_bytes`）。
- **NETGUI PF**：`KOREAN.PF`（4,251,264 字节，47 子字体）为 Sony `libpfont` 位图字体，韩文单元 26×26、4bpp、stride 352（低半字节先出），原 16 色调色板与 metrics 不变。详见 [NETWORK_FONT.md](NETWORK_FONT.md)。
- **PS2 `icon.sys`**：`CNF/ICON_EN.SYS`（964 字节，`PS2D` 标识），`u16LE@0x06` 为标题换行字节偏移，CP932 标题位于 `0xC0`（容量 68 字节含 NUL），三个图标文件名在 `0x104` / `0x144` / `0x184`。网络标题译为“通信配置”（换行偏移 `24 → 8`）；主游戏存档标题 `Mystic Nights` 走 `CopyIconFile` → `AsciiString2Sjis` 固件路径，保留原 ASCII（配方见 `assets/save-metadata-slots.json`）。

### PS2 记忆卡只读结构与存档文本布局（Verified offline）

`ps2_memory_card.py` 依据 [Ross Ridge / mymc 研究（PCSX2 v2.9.155 保留版）](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/Reference/PS2-MemoryCardFileSystem.htm) 独立实现，利用 superblock 几何、双重间接 FAT 与 512 字节目录项区分在用文件、删除项与保留备份块，校验纯数据与数据+spare 镜像长度、环/交叉链与越界（不做 ECC 纠错或介质健康断言）。

`assets/save-data-layout.json` 绑定原盘 ELF 9 个锚点：目录 `BKSCKA-20055MN`；`_SAVE_HEADER_DATA` 长 400 字节（`iPlayTimeSec[10]` 占前 80 字节，`strPosition[10][32]` 自 `0x50` 起）；`GetGameDataSize` 返回 8,064（对应 `SAVEDATE00..09`）；`_NETWORK_MACRO_DATA` 长 4,800 字节（`strMacro[20][80]` 自 `0x000` 起，`iMacroByteCount[20][80]` 双字节元素自 `0x640` 起）。

### 图像文字载体与 `NETGUI/BG.RGB`（Verified）

- **TIM2 贴图**：本盘使用三种单图线性 TIM2 配置——RGBA32、8-bit 索引 + 16-bit CLUT、8-bit 索引 + 32-bit CLUT；`graphics.py` 仅对配方声明的支持配置做等长写回，保留原头、CLUT 与允许区域外像素（见 [GRAPHICS_TEXT.md](GRAPHICS_TEXT.md)）。
- **无头 RGB24**：`NETGUI/BG.RGB` 为 640×448 线性 RGB24（无文件头，860,160 字节，原 SHA-256 `b23b8757334972d171fac4bc49d0550003150dca177322d8400007a754536eb8`），像素 `(x, y)` 位于 `(y * 640 + x) * 3`，标题区 `[7, 195, 225, 29]`。配置在 `assets/raw-image-slots.json`，译文与差分在 `locales/<locale>/raw-images.json`。

---

## 项目自定义数据与校验格式

| 格式标识 | 用途与关键字段 |
|---|---|
| `persistent-font-mapping` v1 | `locales/<locale>/font-mapping.json`，绑定 `locale`、`original_iso_sha256` 与 Unicode→双字节字码映射，固定跨版本存档 ABI |
| `persisted-text-history` v1 | 历史持久化文本/字节表，含 `compatibility_baseline` 构建门禁基准，区分真实卡槽与 `controlled-test-fixture` |
| `mystic-nights-linked-names` v1 | 113 组道具名与 698 处引用闭包（`capacity` 为写入 span，`max_encoded_bytes` 不含终止符） |
| `localization-catalogue` v1 | 正文目录索引，绑定源 ID/偏移/容量/控制符/强制文档镜像（`mirrored_resources`） |
| `indexed-artwork-delta` v1 | 源绑定 TIM2 像素差分，支持可选 `index_reference_sha256`（增量同色别名保留）、`state_checks`（含 `horizontal_runs`、`max_center_error_twice`、`center_twice`）、`size_groups`（含 `exclude_points`）、`shape_pairs`、`clear_regions`（`min_alpha`/`max_alpha`）、`palette_constraints`（归一化 `0..255` alpha 限制原 CLUT 候选）及 `anchor_gap_groups`（含 `max_cross_axis_center_error_twice`） |
| `rgb24-artwork-delta` v1 | 无头 RGB24 稀疏字节差分，含 `profile=[width,height,3]`、译文绑定与升序不重叠 `byte_offset/before/after` |
| `整盘稀疏补丁` v1（`.mnp.zip`） | 固定时间戳 ZIP，内含 `manifest.json` 与各段 before/after；`patch.py` / `tools/apply_patch.py` 支持正反向哈希校验，拒绝路径穿越与重叠 |
| `disc-image-review` v1 / `disc-image-feedback` v1 | 离线左右对照筛查清单（1,141 载体，稳定 ID `tim2:<原SHA>` / `rgb24:<原SHA>`，顺序由 `assets/image-review-order.json` 锁定）与意见交换 JSON/CSV；质量清单 `material_regressions` 支持 `expectation: preserved \| changed` |
| `runtime-install-receipt` v1 | 可选 PNACH 安装收据（profile、目录、CRC 文件名、备份与前后哈希）；`assets/runtime-patches.json` 记录 EE VA 与原/新指令字 |
| `hd-artwork-recipe` v1 | 独立高清图字配方（`scale`/`serial`/`textures`、`base_delta`、`allowed_hd_rectangles`、不重叠 `layers` RLE，支持 `replace-region`、`rgb-mask-keep-alpha`、`rgba-mask`） |
| `hd-image-localization-catalogue` / `hd-localized-artwork-guide` v1 | 同稿高清 195 源区域配方，绑定 `graphics.json` 原 SHA、4× 几何、display 域 RGBA RLE（输出按完整原生 CLUT 转换，不默认再乘 2）及可选显式 HD donor；支持 `encoding=gzip-json`（`mtime=0`、声明 `decoded_size`、上限 64 MiB） |
| `pcsx2-hd-main-font-pack` / `pcsx2-hd-artwork-pack` v1 | 精确 `texture-clut-bits` 键清单与 PNG 校验元数据 |
| `pcsx2-source-bound-texture-port` v1 / `texture-pack-port-diff` v1 / `external-hd-material-review` v1 / `texture-bundle-install-receipt` v1 | 外部高清包整组分类清单、退役差分、材质视觉排除配方与流式事务安装收据（状态机：`prepared` / `installed` / `rolling-back` / `rolled-back` / `aborted-restored` / `recovery-blocked`），详见 [EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md) 与 [HD_LOCALIZATION.md](HD_LOCALIZATION.md) |
