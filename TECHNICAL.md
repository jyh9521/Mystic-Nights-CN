# 技术说明

> 新增研究记录按[研究与格式规范](docs/RESEARCH_STANDARD.md)组织；本页既有技术事实、版本身份、置信度及历史结果保留。规范迁移不提升现有验证层级。

## 外部高清材质兼容包

2026-11-07新增源绑定整组分类：核对全部1,140 TIM2／2,634引用，7,754未改材质保留原DDS；基包的原图字／字体捕获组先整体退役，再由当前字体与实际同稿高清图字取得所有权。现行流程恢复完整CLUT，并把4组共享旧索引正确分裂为新键，不再保留180张原生文字回退。见[HD_LOCALIZATION.md](docs/HD_LOCALIZATION.md)；PSMCT32的8个匹配键和旧兼容基线见[EXTERNAL_HD_PORT.md](docs/EXTERNAL_HD_PORT.md)。

## 当前图片修订

最新e97f意见重做8张完整汉化构图，采用新字稿/完整物理印字面和原CLUT候选alpha约束，包含3个淡色实验室重复铭文字段。源绑定数据、字号/中心、原几何保护和证据等级见 [IMAGE_FEEDBACK_E97F.md](docs/IMAGE_FEEDBACK_E97F.md)。下文此前字稿恢复和局部修床为历史方法，不代表当前8张的实现。

## 证据和边界

2026-11-08 后续 **Verified offline**：已从在用目录/FAT 确认本地本作 `SAVEHEADER` 为 400 字节、10 槽；同一个旧地名的另一字节命中在保留备份块。142 个实装 ALIAS 与固定旧字节回放全部通过，原位图/CLUT/FNT 与高清页回读也通过；宏文件中 20 条原 CP949 默认值仍有显示风险。400/8064/4800 三种结构/返回大小与 9 个原 ELF 锚点已落入 `assets/save-data-layout.json`，具体类型与复核结果见 [SAVE_TEXT_AUDIT.md](docs/SAVE_TEXT_AUDIT.md)。

2026-11-08 **Verified offline**：玩家截图中的“敬换保算客”与只读记忆卡样本 `b7dab7a7b0e6bbcbb4cf` 完全对应；同一字节在前版 1433 字码表中为“数据保管室”。随后新增“喂”时按 Unicode 重新排序分配，导致 1108 个既有字符换码。修复复用 `allocate_codes(existing_mapping=...)`，将旧 1433 分配固定为存档 ABI，新字显式追加，普通构建拒绝未入码本的新字；没有修改保存/读取代码或记忆卡。原生/HD 字库仍需同步重建。证据与运行复查边界见 [SAVE_LABEL_COMPATIBILITY.md](docs/SAVE_LABEL_COMPATIBILITY.md)。

基线为韩版PS2 SCKA-20055，完整身份见`assets/game-version.json`。下述**Verified**指文件/指令静态验证，不自动代表游戏内行为已经验收。PoC已有菜单中文反馈；工具没有启动游戏，全文版测试见`docs/TESTING.md`。

## 全文构建 — Verified 静态证据

- 结构化目录2178条逻辑正文：2176条非空正文全部有译文，2条原始空白保留。1324条对白/事件、189条道具说明/提示、92页文档、429个主ELF字段及142个场景 ALIAS 显示名；文档镜像展开后2268个物理字段，加38个补充主ELF槽共2306。
- `full-text`在仍有`untranslated`时拒绝构建；每次从原盘重提取并核对全部源ID、偏移、容量、上下文、原文及hash。图片、辅助文本和关联名称独立记数。
- 全文字体策略`retained-display-text`只释放实际被本次译文替换的字节范围；每个范围绑定原盘hash、原字节、目标hash和名称引用闭包。未替换的SCR显示字段、纯文本及主ELF严格CP949 NUL整串/后缀仍受保护，含主ELF机器码巧合，不通过排除代码段增加容量。
- 原主字体2444双字节槽中保护379码位，候选2065；候选集合按大端双字节拼接的SHA-256为`e25919ff4bbe60893fd59f397a8bc380c078a8b127aabd4f5b2028925de3ca3b`。具体译文绑定和实际字符集合由每次构建重算。
- `source-text-survey`旧partial策略保持原状：保护1356、候选1088，旧首批646字形与340物理槽的记录见`docs/VERIFICATION.md`。

字体候选仅意味着未见于上述保留文本调查；不证明动态构字、用户输入、压缩资源和未知显示路径全局无引用。数值GEO/ANI/BIN/SCN中的严格CP949串也会误报2428/2444字形，任意相邻字节更命中全部2444，因此诊断与真实文本证据分开，不能把字节巧合当渲染引用。字体索引、尺寸、metrics、CLUT、ASCII不变；只覆盖所选槽像素。

`linked_names.py`把113名闭合到698字段（560 SCR / 99 SCN / 39 ELF），NETSUB 14名与148掉落引用无新增/缺失定义。ELF只取PT_LOAD内完整NUL边界，排除12个高级武器名后缀。后缀地址未见4字节对齐指针或ADDIU/ORI/DADDIU低位候选；此负面范围不排除GP-relative/计算地址。全文构建原子回填全部698处；与正文相交的39个ELF名称必须字节一致。通用合并器拒绝同一原字节的冲突改动，验证器独立重建全部引用并回读。

`auxiliary.py`按版本重新提取NETGUICD的270个UTF-8韩文槽、8180字节CP949协议和主ELF38个明确附加槽。辅助译文全部回填；网络模块使用独立PF别名映射，主程序使用双字节字码。协议保持CR CR LF行结束、唯一`<END>`终止标记和原文件长度；正文后的余量补NUL。网络对话逐条保留原换行数量、printf顺序和原NUL槽容量。

PF结构、原机器字节锚点和映射方案见`docs/NETWORK_FONT.md`；图像文字清单与重建范围见`docs/GRAPHICS_TEXT.md`。固件存档标题属于另一显示域，须单独按CP932/ASCII转换链处理，不使用游戏FNT字码。

## 中文折行与锐利栅格 — Verified offline

`RenderString` 原 `0x155EB0..0x155F40` 的 144 字节 lookahead 识别 ASCII 字母、数字和部分标点，高位双字节路径直接允许折行。它不识别映射后的中文句号，是孤立句号换到下一行的直接静态原因。新块就地解码下一字码，保留 ASCII 单词规则，并查询 locale 提供的禁行首集合。当前 22 个实际码值加终止项共 46 字节，放在 `SCKA_200.55@001522a0` 已译 C 字符串第一个 NUL 后的对齐余量；原文哈希、容量、空余量、144 字节锚点均强校验。既有缓冲、查找记录、字宽、控制码、ELF 段及文件大小不变。验证器执行标准标量 MIPS 的有界指令夹具，不启动游戏；屏幕边缘、滚动与停顿由玩家验收。

正文原生位图不是 JPEG。原 4 倍 LANCZOS 缩小会留下低覆盖边缘采样；现在采用正面积 BOX 和 24/224 覆盖阈值。统一基线，保持 12ppem、13 像素可见字格、全部 FNT metrics 和原 CLUT。修改版验证从锁定字体独立生成 1434 字形，逐字节对照八页实际 ISO 图集；小分辨率本身及模拟器滤波的观感仍需玩家复查。

## 场景 ALIAS 与图像变体 — Verified / High-confidence deduction

已验证：场景 `ROOM_SPECIFIC` 段的 `ALIAS ROOMxx "韩文"` 共 142 个显示字段；`ReadSceneDef` 于 `0x160DC4` 调用 `ReadRoomSpecific`，后者解析房间键和紧随的引号字符串，而非把它当资源路径。此前工具错误地把所有 ALIAS 都归为标识，留下未译韩文；字库替换后这些字可显示成混乱字形。引号内容属于截图中房间标签来源的判断为高置信推断，显示位置的最终对应仍由玩家确认；不把 `RenderUiPlay` 的玩家名绘制调用误当成房间名证据。

全部1140张源TIM2、2634个引用已分类。当前191张汉化TIM2的505个字段写入359个物理成员，另有RGB24图片、2张原图保留及保留的D.I.A标识。全盘审查与locale安装清单分离，同名、多光照及`_C`家族必须闭合。每一处成稿保持原TIM2结构和CLUT，反向差分逐字节复原；允许修改区域之外的变化由验证器拒绝。见 [ARTWORK_AUDIT.md](docs/ARTWORK_AUDIT.md)。

## 可选宽屏与金手指

独立配方 `assets/runtime-patches.json`，实现与界面译名分离。原盘 ELF 的 PCSX2 XOR 标识实际为 `2383B74A`，不是上游参考文件的 `83B9AE36`；中文 ELF 也必须重算，不能照抄文件名。三项宽屏系数沿用 Arapapa 的已公开地址/数值并逐条核对本盘原指令；其余三组根据本盘函数独立定位。十处写入仅用于生成可选 PNACH，不改默认镜像的玩法/比例。16 种组合均做内存副本回滚；右摇杆 1792 个轴值/角度夹具、五处消耗/受伤存储的 50 个夹具及投影比例通过。不把这些离线夹具说成游戏内无限生命或通关验收，详见 [RUNTIME_PATCHES.md](docs/RUNTIME_PATCHES.md)。

## 上游参考

Jeremy DeCola 的 [Mystic Nights Translation](https://github.com/jeremydecola/Mystic-Nights-Translation)，锁定 `d58734cccf29b702330d131ea981de45512d3b76`。

参考了其对白、道具、文档资源定位与历史故障说明；独立验证了 RES 成员结构、韩文字节编码、文档镜像、道具引用和字体实现。英文目录只用于对照，构建直接从韩版原盘生成；没有套用上游完整 ELF、网络服务器修改或全资源覆盖。

## 显示资源图 — Verified

| 资源 | 内容 | 当前处理 |
|---|---|---|
| `SCKA_200.55` | 系统提示、菜单标签、武器/道具镜像等 | 主目录429槽及附加38槽全部翻译 |
| `RES/SUBSYS.RES:EVENT.SCR` | 剧情/事件文本 | 全部1324条非空显示字段，包括后续楼层与结局 |
| `RES/SUBSYS.RES:ITEM.SCR` | 113个道具定义及说明 | 正文与关联名同步回填 |
| `RES/NETSUB.RES` | 网络道具和掉落表 | 同一译名与对应正文同步回填 |
| `RES/UI/ITEM.RES:DOCUMENT.SCR` | 道具栏阅读文档 | 原版与下一项完全镜像 |
| `RES/UI/DOCUMENT.RES:DOCUMENT.SCR` | 取得文档时阅读 | 两份应由同一译文生成 |
| `RES/SCENE/**/*.RES` | 地图/物品引用、场景对象 | 已识别SCN和SCR名称引用同步回填 |
| `RES/SYSTEM.RES` | 字体、UI资源 | 只覆盖所需字形像素 |
| `NETGUICD.ELF`、`NETGUI/KOREAN.PF` | 网络设置 | 270字段与所需PF中文字形同步生成 |
| `DATA/AGREE.TXT` | 服务协议 | 全部5章17条及结束标记 |
| TIM2图片文字 | 贴图显示路径 | 独立图像清单，不混入正文条数 |
| `NETGUI/BG.RGB` | 640×448 RGB24 联网背景 | 独立 raw-image 配方和可逆像素差分，标题已写入 |

原盘有724个文件，其中209个 RES 严格解析到文件末尾；179个 SCR 的显示原文提取后原样回填可做到逐字节一致。

脚本共2879个物理引号字段：1699显示、227显示兼查找键、333道具引用、611其他标识、9密码。1699并非独立译文数，包含92页文档的双份镜像；脚本之外的贴图文字不计入。合并429个 ELF 槽，提取目录共3308字段，不作为汉化完成率。

## 字体与双字节解码 — Verified 静态证据

`FONT.FNT` 有2539条14字节记录，包含95 ASCII、94 Jamo与2350韩文音节。它通过纹理名哈希定位8张256×256的索引 TIM2。细节见 `docs/FILE_FORMATS.md`。

原 ELF 保留 DWARF1 函数名和范围。加载段地址换算：`file_offset = VA - 0x100000 + 0x80`。

| 函数/位置（VA） | 独立核对的行为 |
|---|---|
| `GetHashCode`，`0x1488b0..0x14890c` | seed=5381、乘33加有符号字节；ASCII字体名全部匹配FNT哈希 |
| 字形查找，`0x155850..0x1558e4` | 二分查找，`0x155858` 写死上限2539 |
| `RenderString`，`0x155c70..0x15663c` | `0x155dd0..0x155df0` 检测lead高位，组成`(lead<<8)|trail`字形键 |
| `LoadFont`，`0x156640..0x156820` | 读取14字节记录后Y加1、高度减1；13×14槽实际可见区13×13 |

`tools/inspect_font.py` 从原盘重新验证9处小段机器字节、4个DWARF函数范围、所有字形边界/零重叠和纹理结构，不依赖旧反汇编目录。REA Windows分析配置未支持本次MIPS反编译，未把该失败当作成功证据；结论来自原ELF的DWARF及独立指令检查。

中文无需改解码器：将Unicode目标字符分配到已有双字节键，再覆盖对应字形像素。历史PoC用47个未使用Jamo槽，保留原文仍用的`A4F6`（ㆆ）以及全部韩文音节、ASCII、FNT坐标/宽度、调色板和其他字形。首批保护/分配方式见上节。

Noto Sans CJK SC Regular按哈希锁定。历史partial用13px；全文出现全角分号后，完整字集的共同上下界超出13×13可见区，全文改用12px、4倍超采样，并统一平移整套字形的基线以完整容纳上升部/下伸部；不单独居中标点、不裁切。FNT的13×14单元及运行时13×13可见区保持。PF采用23px轮廓放入26×26单元。预览均从实际生成的位图解码，最终屏幕混色与可读性由玩家观察。

## 定长回填 — Verified

- ELF槽核对完整原文和NUL，脚本槽核对原字节SHA、引号边界、容量与ID。
- 所有替换只在原容量内补NUL，资源尺寸和成员顺序不变。
- ISO仅在新副本的原LBA处写入同长度成员，不重建目录或移动扇区。
- `verify_build.py`逐文件比较全部724文件，逐区间核对正文、名称引用、协议、网络槽、字体像素及独立图片/元数据配方；实际改动文件清单写入manifest。
- 差分包包含改动范围的before/after、段哈希与原/新全镜像哈希；反向应用输出新文件。

## 道具与文档关联 — Verified 有限调查

`NAME`同时供显示和查找使用；关联包括ITEM定义、两份DOCUMENT、EVENT ITEM_LIST/DOCUMENT、VAMPIRE掉落、场景SCR MAP_ITEM、SCN和ELF镜像。RES调查发现113个规范名称、99个完整SCN键（72种名称），均映射到已知定义。

SCN的已识别局部模式是`68 00 + name[32] + GEO文件名[32]`。某些NUL后的填充含旧数据，因此可改范围只到原终止符，不扩成32字节。完整SCN语法仍是 **Unverified**。最终容量由`linked_names.py`合并SCR、SCN和ELF后取所有引用的最小值；旧`inspect_links.py`的RES容量仅作研究参考。

## 尖括号内的自然语言 — Verified 静态链

`RenderString`只对精确按钮/换行标记分支，未知尖括号按普通字形绘制。`ReadItemDoc`在VA `0x154508..0x154554`经`GetNextWord`、长度分配、`strcpy`保存整条引号文本；`GetNextWord`在`0x153070..0x1530c8`逐字节复制至下一双引号。`RenderUiDoc`经`PrintItemDocDescription`在`0x14d698`直接调用`RenderString`，没有`Skip`预处理。因此文档的`<Skip>`为显示省略标记，译为`<略>`；`<GATE OPEN>`和韩文标题同样属于显示文本。

这不是放开全部标签：`assets/literal-text-fields.json`按原ISO hash、字段ID、源hash及原token序列逐项放行。locale只提供对应译文；`<BR>`、按钮、printf、未知标签的默认保护不变。乱序、额外标签、换源和伪造例外均报错。

原文文档有92个TEXT，英文版扩为107个；同槽英文配对只适用于保持字段偏移的脚本，文档须按ITEM块配对。此陷阱已有合成测试。

## 主菜单两态缩放 — Verified 静态稳态路径

`RenderLogo` 位于 VA `0x137720..0x137c7c`。未选中分支 `0x137c1c..0x137c48` 调用 `RenderImage`：UV 为 `[53,128+24*i,126,23]`，目标为 `[226,290+28*i,186,30]`。`0x137a8c/0x137a90` 核对两种 Y 起点；参数立即数与调用字节由 `tools/inspect_menu_layout.py` 重新绑定原盘验证。

`SetupLogo` 在 `0x13871c/0x138730/0x138744/0x138758` 创建四个 `LOGO_*_ACTIVE` 精灵；`RES/SYSTEM.RES:UIDEF.SCR` 的这四个定义均使用 `[231,128+24*i,229,23]`，显示为 `[147,290+28*i,343,30]`。UIDEF SHA-256 为 `af6925c14d5b29107d16af22e2a3145a381f7e6acad1763cde29245db8c86c0f`。

所以两态 Y 缩放都为 `30/23`，高亮 X 缩放 `(343/229)/(186/126)` 仅高约 1.46%，不是此前中文高亮字缩水约三成的原因。原生图集中原英文字形两态近似等大；修复不更改代码或 UID 矩形。转换动画另有宽高更新分支，此结论限定稳态布局，不声称已执行动画或游戏。

```powershell
python -X utf8 tools/inspect_menu_layout.py --iso "[full2]미스틱 나이츠(K).iso"
```

## 后续验收与实施

全文源数据和离线构建验收与玩家验收分开。菜单中文反馈不替代对白推进、文档分页、名称查找、网络输入和存读档兼容。正式发布须有完整流程和发行包验证记录；构建命令保持测试版身份，不自动启动游戏。

## 反馈复核：字体与原材质（2026-11-05）

**Verified**：MEMCARD 的 U204/U208 以相同 UV 比例渲染两词；原盘核心高度 13/13，旧中文字图 9/14。8 张相关图、27 引用及阴影态已成对注册，保留 O/X 和其他图文。主菜单恢复原先已采用的字稿（SHA `5722e3435eb105fcf4b05b69a0b15b1d48b39b4ac8dcaeee684503f72aadf826`），只调整字格、共用游/戏字形、透明旧字床与实际量化后中心；没有采用粗块二值化否定稿。完整 16px 字格共用抗锯齿 alpha；RGBA 阈值下的核心可能相差 1px，不把阈值测量冒充美术验收。

**Verified**：NoSignal 的两个照明变体和 G329 的蓝色矩形来自旧汉化，不是原图。新稿从各自原图恢复连续照明，仅在原字/新字笔画联合掩码内改索引。另两类原本有黑标签的门保留其原标签。6 张被错误分类的 EXIT 变体补入 18 引用（不按同文件名假定闭包）；模糊小字仍保留。

正文高清与菜单高清按固定 PCSX2 v2.9.155 源码行为独立实现，文件键、原始 alpha 与实际加载边界见 [HD_TEXTURES.md](docs/HD_TEXTURES.md)。

## 主菜单完整内床恢复（后续修正）

此前前景字稿恢复后，仍保留左右原材质内嵌的字形状暗纹。该结果没有满足玩家的无残留要求。当前采用四块完整119×16无字内床，而不是原[299,129,98,21]里的亮字面遮罩。四床之外的索引与前版逐字节一致，原端帽、边框、外部火光、标题、普通态、START保持。高清配方的12个彩色前景RLE图层不变，只更新base_delta及来源键；因此“只修背景”有独立字节证据。
# 运行画面反馈补充

本次已核实实际 `RenderLogo` 和 `RenderTexture` UV：START `[2,226,194,30]`、胶囊蓝/橙中心 X57/166，人物中心 Y110.5+30i。旧布局错误、原始暗影、同名扫描漏项及保护样本见 [RUNTIME_IMAGE_FEEDBACK.md](docs/RUNTIME_IMAGE_FEEDBACK.md)。HD 字库实际取样框和 CLUT16 显式 TEXA 分别见 [HD_FONT_SAMPLING.md](docs/HD_FONT_SAMPLING.md)、[HD_PALETTE_PROFILES.md](docs/HD_PALETTE_PROFILES.md)。

原生过场已有未完成 CAPTION 读取脚手架，但缺执行/绘制；可选同尺寸脚本编译和守卫式绘制钩子的源锚点、回放边界及草稿门控见 [CUTSCENE_SUBTITLES.md](docs/CUTSCENE_SUBTITLES.md)。最新听审回填及C005容量守卫见[本次记录](docs/SUBTITLE_LISTENING_20261106.md)：显式构建5场景10条字幕，实际同步尚待玩家检查。
# 高清图字完整调色板与精确采样

`hd_palette_variants.py`独立恢复捕获文件名中的完整CLUT，CLUT16按真实1024B hash验证搜索到的TEXA候选，不能从旧图已用颜色拟合调色板；共享旧索引在汉化后可分裂。`hd_image_localization.py`将实际高分字稿投影到有界RGBA单元，16样本和严格等于当前原生汉化值×16，编辑区外HD像素保持。该合同不等于双线性/GS实际运行验收。异版英文UI必须提供显式来源映射而非只按palette配对。详见[HD_LOCALIZATION.md](docs/HD_LOCALIZATION.md)。
