# 技术说明

> [!NOTE]
> 新增研究记录请遵循 [研究与格式规范](docs/RESEARCH_STANDARD.md)。本页汇总本作已核实的技术事实、内存/文件偏移与工程实现；文中标注的 **Verified** / **Verified offline** 均指静态文件、指令或离线回读验证，不自动代表已完成实机/模拟器通关验收。

基线版本为韩版 PS2 **SCKA-20055**（完整身份见 `assets/game-version.json`）。早期 PoC 阶段已收到玩家关于菜单中文显示的实机反馈，全文版测试说明见 [TESTING.md](docs/TESTING.md)。

## 显示资源总览（Verified）

| 资源 | 内容 | 当前处理方式 |
|---|---|---|
| `SCKA_200.55` | 系统提示、菜单标签、武器/道具镜像等 | 主目录 429 槽及附加 38 槽全部翻译 |
| `RES/SUBSYS.RES:EVENT.SCR` | 剧情与事件文本 | 全部 1,324 条非空显示字段（含后续楼层与结局） |
| `RES/SUBSYS.RES:ITEM.SCR` | 113 个道具定义及说明 | 正文与关联名称同步回填 |
| `RES/NETSUB.RES` | 网络道具和掉落表 | 同一译名与对应正文同步回填 |
| `RES/UI/ITEM.RES:DOCUMENT.SCR` | 道具栏阅读文档 | 与下一项完全镜像 |
| `RES/UI/DOCUMENT.RES:DOCUMENT.SCR` | 取得文档时阅读 | 两份由同一译文同步生成 |
| `RES/SCENE/**/*.RES` | 地图/物品引用、场景对象与房间名 | 已识别 SCN/SCR 名称引用与 142 个房间 ALIAS 同步回填 |
| `RES/SYSTEM.RES` | 字体、UI 资源 | 仅覆盖所需字形像素 |
| `NETGUICD.ELF`、`NETGUI/KOREAN.PF` | 网络设置 | 270 字段与所需 PF 中文字形同步生成 |
| `DATA/AGREE.TXT` | 服务协议 | 全部 5 章 17 条及 `<END>` 终止标记 |
| TIM2 图片文字 | 贴图显示路径 | 独立图像清单，不混入正文条数 |
| `NETGUI/BG.RGB` | 640×448 RGB24 联网背景 | 独立 raw-image 配方和可逆像素差分，标题已写入 |

原盘共 724 个文件，其中 209 个 RES 可严格解析到文件末尾；179 个 SCR 的显示原文提取后原样回填可做到逐字节一致。

脚本共包含 2,879 个物理引号字段：1,699 显示、227 显示兼查找键、333 道具引用、611 其他标识、9 密码（其中 1,699 包含 92 页文档的双份镜像，且不含贴图文字）。合并 429 个 ELF 槽后，提取目录共 3,308 个字段。

## 全文构建与字码保护（Verified 静态证据）

- **逻辑与物理槽位**：结构化目录共 2,178 条逻辑正文——2,176 条非空正文全部已译，2 条原始空白保留（1,324 条对白/事件、189 条道具说明/提示、92 页文档、429 个主 ELF 字段、142 个场景 ALIAS 显示名）。文档镜像展开后为 2,268 个物理字段，加上 38 个补充主 ELF 槽共 2,306 槽。`full-text` 模式遇到 `untranslated` 会拒绝构建；每次构建都会从原盘重提取并核对全部源 ID、偏移、容量、上下文、原文与哈希。
- **字库保护策略**：全文策略 `retained-display-text` 仅释放实际被译文替换的字节范围（绑定原盘哈希、原字节、目标哈希和名称引用闭包）。未替换的 SCR 显示字段、纯文本及主 ELF 严格 CP949 NUL 整串/后缀仍受保护（包括主 ELF 机器码中的巧合字节）。
- **候选字码空间**：原主字体 2,444 个双字节槽中保护 379 个码位，剩余 2,065 个候选码位（候选集合按大端双字节拼接的 SHA-256 为 `e25919ff4bbe60893fd59f397a8bc380c078a8b127aabd4f5b2028925de3ca3b`）。早期的 `source-text-survey` partial 策略保护 1,356、候选 1,088（首批 646 字形 / 340 物理槽记录见 [VERIFICATION.md](docs/VERIFICATION.md)）。
- **保护边界**：静态候选集不代表动态构字、玩家输入或压缩资源全局无引用；同时数值文件（GEO/ANI/BIN/SCN）中的严格 CP949 串会误报 2,428/2,444 字形，任意相邻字节更会命中全部 2,444，因此字节巧合不作为渲染引用依据。字体索引、尺寸、metrics、CLUT 和 ASCII 均保持不变，仅覆盖所选槽像素。
- **道具关联闭包**：`linked_names.py` 将 113 个规范名称闭合到 698 个字段（560 SCR / 99 SCN / 39 ELF），NETSUB 14 名与 148 处掉落引用无新增或缺失。ELF 仅取 `PT_LOAD` 内完整 NUL 边界，排除 12 个高级武器名后缀（后缀地址未见 4 字节对齐指针或 ADDIU/ORI/DADDIU 低位候选，但不排除 GP-relative 或计算地址）。全文构建原子回填全部 698 处，与正文相交的 39 个 ELF 名称须字节一致。
- **辅助文本与网络模块**：`auxiliary.py` 按版本重新提取 `NETGUICD.ELF` 的 270 个 UTF-8 韩文槽、8,180 字节 CP949 协议和主 ELF 38 个附加槽。网络模块使用独立 PF 别名映射，主程序使用双字节字码；协议保留 `CR CR LF` 行尾、唯一 `<END>` 标记及原文件长度（余量补 NUL）；网络对话保留原换行数量、printf 顺序与原 NUL 槽容量。PF 结构见 [NETWORK_FONT.md](docs/NETWORK_FONT.md)，图像文字见 [GRAPHICS_TEXT.md](docs/GRAPHICS_TEXT.md)。固件存档标题属于独立显示域，须走 CP932/ASCII 转换链，不使用游戏 FNT 字码。

## 字体与双字节解码（Verified 静态证据）

`FONT.FNT` 共有 2,539 条 14 字节记录（95 ASCII、94 Jamo、2,350 韩文音节），通过纹理名 djb2 哈希定位 8 张 256×256 的 8-bit 索引 TIM2，细节见 [FILE_FORMATS.md](docs/FILE_FORMATS.md)。

原 ELF 保留 DWARF1 函数名与范围，加载段地址换算公式为 `file_offset = VA - 0x100000 + 0x80`：

| 函数 / 位置（VA） | 独立核对的行为 |
|---|---|
| `GetHashCode`（`0x1488b0..0x14890c`） | `seed = 5381`，乘 33 加有符号字节；ASCII 字体名全部匹配 FNT 哈希 |
| 字形查找（`0x155850..0x1558e4`） | 二分查找，`0x155858` 硬编码上限 `2539` |
| `RenderString`（`0x155c70..0x15663c`） | `0x155dd0..0x155df0` 检测 lead 高位，组成 `(lead << 8) | trail` 字形键 |
| `LoadFont`（`0x156640..0x156820`） | 读取 14 字节记录后 `Y + 1`、`H - 1`；13×14 槽的实际可见区为 13×13 |

`tools/inspect_font.py` 直接从原盘重新验证 9 处机器字节、4 个 DWARF 函数范围、全部字形边界/零重叠及纹理结构（当时 Windows REA 配置不支持本次 MIPS 反编译，所有结论均基于原 ELF DWARF 与独立指令检查）。

中文汉化无需修改解码器：将 Unicode 字符映射到已有双字节键并覆盖对应字形像素即可（早期 PoC 使用 47 个未用 Jamo 槽，保留原文仍在使用的 `A4F6`（ㆆ））。

字体采用按哈希锁定的 Noto Sans CJK SC Regular。历史 partial 版采用 13px；全文引入全角分号后，完整字集联合上下界超出 13×13 可见区，故全文版改为 12px、4× 超采样并统一平移基线，以完整容纳上升部与下伸部（不单独居中标点、不裁切）。PF 字库采用 23px 轮廓放入 26×26 单元。

### 中文禁行首折行与锐利栅格（Verified offline）

- **禁行首标点 lookahead**：`RenderString` 原 `0x155EB0..0x155F40` 的 144 字节 lookahead 仅识别 ASCII 字母、数字和部分标点，双字节路径直接允许折行，导致中文句号可能孤立出现在行首。新指令块就地解码下一字码，保留 ASCII 单词规则并查询 locale 提供的禁行首集合。当前 22 个标点码值加终止项共 46 字节，存放于 `SCKA_200.55@001522a0` 已译 C 字符串首个 NUL 后的对齐余量（强校验原文哈希、容量、空余量及 144 字节锚点，不扩展 ELF 段或改变文件大小）。验证器使用标准标量 MIPS 有界指令夹具回放。
- **锐利栅格**：原 4× LANCZOS 缩小会产生低覆盖边缘毛边；现改用正面积 BOX 缩小与 `24/224` 覆盖阈值，统一基线，保持 12ppem、13px 可见字格、原 FNT metrics 和原 CLUT。修改版验证独立生成全部 1,434 字形并与 8 页 ISO 图集逐字节比对。

## 存档字码兼容与持久文本（Verified offline）

- **存档地名串字根因与修复（2026-11-08）**：玩家截图中的“敬换保算客”与只读记忆卡样本 `b7dab7a7b0e6bbcbb4cf` 完全对应——该字节在前版 1,433 字码表中解码为“数据保管室”，但在后续新增“喂”字时按 Unicode 重排导致 1,108 个既有字符换码。修复方案复用 `allocate_codes(existing_mapping=...)`，将旧 1,433 个分配固定为 `locales/<locale>/font-mapping.json` 存档 ABI，新字显式追加，普通构建拒绝未入码本的新字，不修改保存/读取代码或记忆卡（原生与 HD 字库须同步重建）。详见 [SAVE_LABEL_COMPATIBILITY.md](docs/SAVE_LABEL_COMPATIBILITY.md)。
- **全量存档结构审计（2026-11-08）**：从在用目录与 FAT 确认本作 `SAVEHEADER` 为 400 字节、10 槽（同地名另一字节命中位于保留备份块）。142 个实装 ALIAS 与固定旧字节回放、原位图/CLUT/FNT 及高清页回读均通过；`MACRO` 文件中 20 条原 CP949 默认快捷语仍有显示风险。`400 / 8064 / 4800` 三种结构/返回大小与 9 个原 ELF 锚点已记录于 `assets/save-data-layout.json`，详见 [SAVE_TEXT_AUDIT.md](docs/SAVE_TEXT_AUDIT.md)。

## 定长回填与关联约束（Verified）

- ELF 槽核对完整原文与 NUL，脚本槽核对原字节 SHA、引号边界、容量与 ID。
- 所有替换只在原容量内补 NUL，不改变资源尺寸、成员顺序或 ISO 扇区 LBA。
- `verify_build.py` 逐文件比对全部 724 个文件，并逐区间校验正文、名称引用、协议、网络槽、字体像素和图片配方；实际改动清单写入 `manifest.json`。
- 差分包记录各改动区间的 before/after、段哈希及全镜像哈希，支持独立副本可逆回滚。

### 道具与文档关联（Verified 有限调查）

`NAME` 同时用于显示与内部查找，关联范围涵盖 ITEM 定义、两份 DOCUMENT、EVENT `ITEM_LIST` / `DOCUMENT`、VAMPIRE 掉落、场景 SCR `MAP_ITEM`、SCN 及 ELF 镜像。RES 调查共确认 113 个规范名称与 99 个完整 SCN 键（72 种名称），全部映射到已知定义。

SCN 已识别的局部模式为 `68 00 + name[32] + GEO文件名[32]`（部分 NUL 后残留旧填充，可写范围仅到原终止符，不扩为 32 字节；完整 SCN 语法仍为 **Unverified**）。最终容量由 `linked_names.py` 合并 SCR、SCN 与 ELF 后取最小值。

### 尖括号内的自然语言（Verified 静态链）

`RenderString` 仅对精确按钮/换行标记分支，未知尖括号按普通字形渲染。`ReadItemDoc`（VA `0x154508..0x154554`）经 `GetNextWord`（`0x153070..0x1530c8`）逐字节复制到下一双引号，`RenderUiDoc` 经 `PrintItemDocDescription`（`0x14d698`）直接调用 `RenderString`，无 `Skip` 预处理。因此文档中的 `<Skip>` 是可见省略标记（译为 `<略>`），`<GATE OPEN>` 与韩文标题同理。白名单由 `assets/literal-text-fields.json` 按原 ISO 哈希、字段 ID、源哈希与原 token 序列逐项放行，不放宽 `<BR>`、按钮、printf 等默认保护。

原版文档有 92 个 `TEXT`，上游英文版扩充为 107 个，因此文档须按 ITEM 块配对，不可按字节偏移混配。

## 场景 ALIAS、图片与高清体系

### 场景 ALIAS（Verified / High-confidence deduction）

场景 `ROOM_SPECIFIC` 段中的 `ALIAS ROOMxx "韩文"` 共 142 个显示字段。`ReadSceneDef` 在 `0x160DC4` 调用 `ReadRoomSpecific` 解析房间键与引号字符串（非资源路径）。将其纳入译文可消除字库替换后房间标签乱码；引号内容对应截图中的房间名属于高置信推断（不把 `RenderUiPlay` 的玩家名绘制误作房间名证据）。

### 全盘图片闭包与主菜单两态缩放（Verified 静态稳态路径）

全盘 1,140 张源 TIM2 / 2,634 个物理引用已完成分类，全盘审查与 locale 安装清单分离，同名、多光照及 `_C` 变体闭合校验（详见 [ARTWORK_AUDIT.md](docs/ARTWORK_AUDIT.md)）。

主菜单两态缩放经 `tools/inspect_menu_layout.py` 绑定原盘核对：

- `RenderLogo`（VA `0x137720..0x137c7c`）未选中分支（`0x137c1c..0x137c48`）调用 `RenderImage`：UV `[53, 128+24*i, 126, 23]` → 目标 `[226, 290+28*i, 186, 30]`（`0x137a8c`/`0x137a90` 核对两种 Y 起点）。
- `SetupLogo`（`0x13871c`/`0x138730`/`0x138744`/`0x138758`）创建四个 `LOGO_*_ACTIVE` 精灵，`RES/SYSTEM.RES:UIDEF.SCR`（SHA-256 `af6925c14d5b29107d16af22e2a3145a381f7e6acad1763cde29245db8c86c0f`）定义 UV `[231, 128+24*i, 229, 23]` → 显示 `[147, 290+28*i, 343, 30]`。
- 两态 Y 缩放均为 `30/23`，高亮 X 缩放仅高约 `1.46%`（`(343/229)/(186/126)`），修复无需修改代码或 UID 矩形（结论限定稳态布局）。

```powershell
python -X utf8 tools/inspect_menu_layout.py --iso "[full2]미스틱 나이츠(K).iso"
```

### 历次图片修订与运行画面反馈

- **运行画面反馈（2026-11-06）**：核实 `RenderLogo` 与 `RenderTexture` 实际 UV——START `[2, 226, 194, 30]`、胶囊蓝/橙中心 X 为 `57` / `166`、人物中心 Y 为 `110.5 + 30i`。完整根因、异名漏译补全、HD 字库取样框与 CLUT16 显式 TEXA 分别见 [RUNTIME_IMAGE_FEEDBACK.md](docs/RUNTIME_IMAGE_FEEDBACK.md)、[HD_FONT_SAMPLING.md](docs/HD_FONT_SAMPLING.md) 与 [HD_PALETTE_PROFILES.md](docs/HD_PALETTE_PROFILES.md)。
- **e97f 完整构图重绘**：8 张菜单/门板采用新字稿、完整物理印字面与原 CLUT 候选 alpha 约束（含 3 个淡色实验室重复铭文字段），详见 [IMAGE_FEEDBACK_E97F.md](docs/IMAGE_FEEDBACK_E97F.md)。
- **历史图片修复记录（2026-11-05）**：MEMCARD U204/U208 同 UV 比例（原核心 13/13 vs 旧中文字图 9/14）修正、主菜单字稿恢复（SHA `5722e3435eb105fcf4b05b69a0b15b1d48b39b4ac8dcaeee684503f72aadf826`）及后续四块 119×16 无字内床重建、NoSignal 与 G329 连续照明恢复、6 张 EXIT 变体（18 引用）补入等历史演进，分别记录在 [ARTWORK_REVIEW.md](docs/ARTWORK_REVIEW.md) 与 [HD_TEXTURES.md](docs/HD_TEXTURES.md)。

### 同稿高清图字与外部高清包（2026-11-07）

- **整组分类与同稿重绘**：核对全盘 1,140 TIM2 / 2,634 引用，7,754 个未改材质保留外部原 DDS；外部包中的原图字/字体捕获组先整体退役，再由当前高清字库与 195 源同稿高清图字接管，不再保留早期的 180 张原生文字回退。
- **完整调色板与精确采样**：`hd_palette_variants.py` 独立恢复捕获文件名中的完整 CLUT（CLUT16 按真实 1024B 哈希校验搜索到的 TEXA 候选），并将 4 组共享旧索引在汉化后正确分裂为新键。`hd_image_localization.py` 将高分字稿投影到 4×4 RGBA 单元，使 16 样本之和严格等于当前原生汉化值 × 16，编辑区外高清像素保持原字节。异版英文 UI 需提供显式来源映射而非仅按 palette 配对。详见 [HD_LOCALIZATION.md](docs/HD_LOCALIZATION.md) 与 [EXTERNAL_HD_PORT.md](docs/EXTERNAL_HD_PORT.md)（含 PSMCT32 的 8 个匹配键）。

## 即时演算过场字幕与可选运行补丁

- **过场字幕**：原盘引擎保留了未完成的 `CAPTION` 读取脚手架，但缺少执行与绘制逻辑。可选的同尺寸脚本编译与守卫式绘制钩子详见 [CUTSCENE_SUBTITLES.md](docs/CUTSCENE_SUBTITLES.md)；2026-11-06 听审回填（5 场景 10 条字幕）及 C005 容量守卫见 [SUBTITLE_LISTENING_20261106.md](docs/SUBTITLE_LISTENING_20261106.md)。
- **可选宽屏与金手指**：配方位于 `assets/runtime-patches.json`，实现与译名分离。本盘原 ELF 的 PCSX2 XOR CRC 为 `2383B74A`（不同于上游参考的 `83B9AE36`），中文 ELF 亦须每次重算。三项宽屏系数沿用 Arapapa 公开地址/数值并核对原指令，其余三组金手指（右摇杆反转、无限子弹、无限生命）依据本盘函数独立定位，仅输出为可选 PNACH。16 种开关组合回滚、1,792 个水平轴夹具、10,752 个纵轴夹具、50 个消耗/受伤存储夹具及投影比例均已通过离线测试，详见 [RUNTIME_PATCHES.md](docs/RUNTIME_PATCHES.md)。

## 上游参考

参考了 Jeremy DeCola 的 [Mystic Nights Translation](https://github.com/jeremydecola/Mystic-Nights-Translation)（提交 `d58734cccf29b702330d131ea981de45512d3b76`）的对白/道具/文档资源定位与历史故障说明。本项目独立验证了 RES 结构、韩文字节编码、文档镜像、道具引用与字体实现，构建直接基于韩版原盘，未套用上游完整 ELF、网络服务器修改或全资源覆盖。
