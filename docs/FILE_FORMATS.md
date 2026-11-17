# 文件格式

> 新增格式记录按[研究与格式规范](RESEARCH_STANDARD.md)补齐边界、偏移基准和往返证据；以下项目专属格式与历史结论保留。

## PS2 卡只读目录与持久显示字段 — Verified offline

只读实现 `ps2_memory_card.py` 根据 [Ross Ridge/mymc 格式研究（PCSX2 v2.9.155 保留版）](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/Reference/PS2-MemoryCardFileSystem.htm) 独立编写。使用 superblock 几何、双重间接 FAT 和 512 字节目录项区分在用文件、删除项和保留备份块；数据＋spare 镜像与纯数据镜像分别按长度验证，循环/交叉链、越界、目录长度和文件长度错误均报错。spare 字节保留在输入快照中，检查结果未包含 ECC 纠错/介质健康断言。

本盘 ELF 的原始 DWARF/函数字节已绑定到 `assets/save-data-layout.json` 的 9 个锚点：`_SAVE_HEADER_DATA` 长 400，`iPlayTimeSec[10]` 占前 80 字节，`strPosition[10][32]` 从 `0x50` 开始；`GetGameDataSize` 返回 8064，对应 `SAVEDATE00..09`。`_NETWORK_MACRO_DATA` 长 4800，`strMacro[20][80]` 在 `0x000`，`iMacroByteCount[20][80]` 的双字节元素从 `0x640` 开始。目录为 `BKSCKA-20055MN`，`SAVEHEADER`、`MACRO` 和存档体分别读取。

`persisted-text-history` v1 属项目格式，保存 locale、原盘身份、历史字段 ID、实际旧字节、当时可读文本及源 manifest/字码表哈希。未被旧构建选择的字段保留原 CP949；独立的 `compatibility_baseline` 为构建门禁基准。测试夹具来源另有 `controlled-test-fixture` 标记，集合成员与真实卡内有效槽分开统计。

## 外部高清迁移与流式安装收据

`pcsx2-source-bound-texture-port` v1记录serial/scale、原/汉化ISO身份、`textures[]`的文件名、角色、`file={size,sha256,width,height}`及原生来源。仅支持已验证的完整PSMT8带CLUT键和PSMCT32无CLUT键，DDS/PNG不能重复同一个loader key。`texture-pack-port-diff` v1保留全部输入、退役分组与原／新原生绑定。

`external-hd-material-review` v1用原盘SHA与外包逐文件inventory的规范JSON SHA绑定`native_exclusions`（源SHA、成员名、视觉差异理由）。迁移清单内嵌该配方，包manifest持有其文件SHA；验证器独立重算全组分类，并核对`native_preserved_materials`与未覆盖闭包。原图／微字保留类别始终退役完整外部源组，不依赖文件名推测。

`texture-bundle-install-receipt` v1为大包逐文件事务：每项记录path/target、before/after身份、相对before备份；状态为prepared/installed/rolling-back/rolled-back（普通异常可到aborted-restored或recovery-blocked）。恢复先检查完整manifest和全部路径／文件／备份，prepared/rolling-back只接受before或after两态。它与旧PNG收据并存，不改旧格式。详见[EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md)。

## 可选材质alpha与字面中心约束

`import_artwork.py`的配方可含`palette_constraints`，元素为`{"rect":[x,y,w,h],"min_alpha":209,"max_alpha":209}`。取值为`decode_tim2`显示归一化后的0..255 alpha；只限制原CLUT候选，不创建/改动调色板。区域必须位于允许修改范围且彼此不重叠，区间中没有候选即失败。未声明时维持既有量化行为；即使原像素RGBA未改变，也必须满足显式候选约束。

`clear_regions`可附`min_alpha`（默认0），与原`max_alpha`组成区间，用来检测低于材质下限的旧透明字影。`state_checks`可附`max_center_error_twice`，并在normal/selected选择器中声明`center_twice:[2*cx,2*cy]`；依据测得字面bbox的像素边坐标计算，不等同于字形OCR。1表示半个原生像素容差。所有规则可由其他locale复用。

## 离线图片审查/意见交换 — 本项目定义

`disc-image-review` v1 包含原/汉化 ISO SHA、1141 个载体条目及逐 PNG 文件/解码 RGBA 哈希。`id=tim2:<原成员SHA>` 或 `rgb24:<原文件SHA>` 保持跨修订稳定；编号仅用于浏览。`disc-image-feedback` v1 的条目携带 ID、源/成稿 SHA、资源路径、`comment` 和 `status=unreviewed|ok|issue`。空白不是认可；旧成稿意见保留文字并重置认可；未知、重复 ID 或来源不符整批拒绝。CSV 携带相同逐图身份并正确引用中文、多行和双引号。

RES 读取不可假定所有成员名唯一：源盘中可有重复 GEO 名称。已验证布局相同的逐成员比较须使用带 offset/size 的成员记录，按名称读取仅适用于已确认唯一的目标；不能将 GEO 重名误报为改图损坏。

本文件的 Verified 均限定于 `assets/game-version.json` 中的韩版原盘。

## SCENEDEF 房间显示名 — Verified

`ROOM_SPECIFIC` 段形如 `ALIAS ROOM03 "극나노 세포 연구실"`。`ROOM03` 是键，后面的 CP949 引号内容可翻译；不是把整条 ALIAS 视作资源标识。当前 142 个引号字段用原成员偏移、原字节 hash 和原容量锁定，单独存入 locale 的 `text/other.json`。非 SCENEDEF 或非 ROOM 键的 ALIAS 仍按标识保留。

## 主字体标点 lookahead — Verified offline

原指令虚拟地址 `0x155EB0..0x155F40`（文件偏移 `0x55F30` 起，144 字节）改为标准标量 MIPS 就地查表块。下一非 ASCII 字符按原游戏规则合成大端两字节键；查表自身采用小端 u16，以 0 结束。原有 v0 glyph 指针及保存寄存器不被临时计算覆盖。

表容量由一条源绑定 C 字符串的译后余量确定：所有可见目标字节、首个 NUL、对齐及现有 154 字节槽总长保持合法，表位于 NUL 之后。源字码分配改变时重算表；译文变长占用余量时构建拒绝，不挪用其他字符串/机器码。整盘验证对该唯一 owner 显式覆盖表字节，并验证首个 NUL 前的译文；不把所有 ELF 字符串的非零 padding 一概放行。

## 可选 PNACH — Verified offline

`assets/runtime-patches.json` 记录十个 EE 虚拟地址及原/新 32 位指令。生成器从受支持 ELF 的 PT_LOAD 算文件偏移，同时核验中文 ELF 头、加载映射和各处原指令。补丁与金手指分目录，按实际 ELF 全文件小端 u32 XOR 命名。配置、描述译文在 `locales/<locale>/runtime-patches.json`；十处指令不写入默认 ISO。来源、开关及人工验收步骤见 [RUNTIME_PATCHES.md](RUNTIME_PATCHES.md)。

`runtime-install-receipt` v1 是显式文件安装的本地记录，包含 profile、已解析的 patches/cheats/gamesettings 目录、CRC 文件名、安装前备份和前后 hash。它不是模拟器格式，也不放入正常构建包或 Git。只有目标仍匹配安装后 hash、备份仍匹配安装前 hash 才撤销。

## 透明精灵槽边 — Verified offline

`indexed-artwork-delta` 可选 `clear_regions` 为 `{id,rect:[x,y,w,h],max_alpha}` 列表。检测作用于原 CLUT 解码得到的 alpha，不是 RGB 颜色阈值；alpha 为 0 的隐藏 RGB 不当作可见残留。START 的四条槽边设 max_alpha=0，新增暗色/低透明阴影也会被拒绝。该检查不判断文字语义或代替美术验收。

## ISO9660 — Verified

2048字节扇区，Primary Volume标识`MN`；724文件、51目录（含根）。目录记录中的LBA、长度和卷号双端副本须一致。解析器拒绝越界、多extent、交错文件、重复路径、目录环和文件/元数据重叠。

构建仅把同长度payload写入原LBA，整盘目录/日期/路径表不变。

| 文件 | LBA | 字节长度 |
|---|---:|---:|
| SCKA_200.55 | 826685 | 3428048 |
| RES/SYSTEM.RES | 798908 | 2363779 |

工具：`src/mysticnights/iso9660.py`。

## RES 1.30 — Verified

Header：12字节`31 2e 33 30 00 00 00 00 42 75 69 6c`（`1.30\0\0\0\0Buil`）。随后恰有8组，组号在代码中从0起算。

每组：u32LE成员数；每成员：

| 相对成员头偏移 | 长度 | 字段 |
|---|---:|---|
| 0x00 | 32 | CP949/ASCII名称，NUL终止 |
| 0x20 | 4 | payload字节数，u32LE |
| 0x24 | 上述字节数 | 原样payload |

成员之间不加对齐。209个原版RES均按此结构恰好消耗到文件末尾。第5组包含SCR；已调查场景的第7组包含SCN，其他组语义不猜测。

| 资源/成员 | payload文件偏移 | 长度 |
|---|---|---:|
| SUBSYS / EVENT.SCR | 0x22BE34 | 237606 |
| SUBSYS / ITEM.SCR | 0x265E7E | 33754 |
| SUBSYS / VAMPIRE.SCR | 0x26E27C | 10034 |
| UI/ITEM / DOCUMENT.SCR | 0x18D2E0 | 28777 |
| UI/DOCUMENT / DOCUMENT.SCR | 0x71B04 | 28777 |
| NETSUB / ITEM.SCR | 0x7F93E | 6324 |

工具：`resources.py`；只接受等长度替换，保留未知字段和所有未改字节。

## SCR — Verified

以`SCR_TYPE `开头，ASCII命令与CP949引号字段混排。引号外`;`开始注释。字段容量不含两侧引号。上游存在字段内NUL补齐；原版当前提取的字段不含NUL。解析器容许已确认的NUL后NUL/空格填充，不容许NUL后任意新文本。

稳定ID为`MEMBER.SCR@成员内8位十六进制偏移`；跨容器前加`RES/path:`。PoC剧情：`EVENT.SCR@00000c77`，17字节，EVENT_ID=10，第133行，`처음 있는 일이다.`→`这还是头一回。`。

`TEXT`/提示/描述是显示字段；`NAME`等同时作键的字段独立分类，默认禁止写。标签`<BR>`、按键符号、printf等按顺序保护。无改动提取/回填在全部179个SCR上逐字节一致。

## FONT.FNT — Verified

`locales/<locale>/font-mapping.json` 是项目自定义 `persistent-font-mapping` v1：包含 `locale`、`original_iso_sha256` 与 Unicode 单字符到原有双字节字形键的 `mapping`。码本不改变 FNT 格式；它固定跨版本分配，保留已不在本次译文中的旧字。构建 manifest 嵌入该文档及规范 JSON SHA-256，验证器检查码本绑定和全部分配完全一致。缺字、重复 JSON 键/码值、非法码值、越界路径、错误 locale/原盘身份均拒绝。实际原字体成员、允许范围和保留源码码位由字体构建再次验证。

在SYSTEM.RES中的payload起点`0x19fc18`，长度35550。开头u32LE=2539，之后2539条14字节记录：

| 相对记录偏移 | 类型 | 含义 |
|---|---|---|
| 0x00 | u32LE | 纹理文件名djb2哈希 |
| 0x04 | u16LE | 字形键，按数值严格递增 |
| 0x06 | u16LE | x |
| 0x08 | u16LE | y |
| 0x0A | u16LE | width |
| 0x0C | u16LE | height |

95 ASCII、94 Jamo（A4A1..A4FE）、2350韩文音节。非ASCII宽13、高14；LoadFont运行逻辑Y+1/H-1，可见高度13。查找代码写死2539条，扩FNT不是独立可用的方案。

## 字体TIM2配置 — Verified，仅限字体

8张`FONT_1.TM2`..`FONT_8.TM2`，各66624字节，256×256、8bit索引、单图。通用图片TIM2可能采用其他格式，当前解析器不声称支持所有纹理。

- Magic/版本：`TIM2 04 00 01 00`。
- 文件头16字节，picture header48字节；pixels从0x40开始，共65536字节，线性布局。
- 后接1024字节RGBA CLUT，共256色；clut type=3使用CSM1的bit3/bit4交换。
- PS2 alpha范围按0..128解读；生成器保留原CLUT，只量化字形覆盖率。
- 字体名顺序与字符顺序相反：FONT_8含ASCII/早期字码，FONT_1含末尾韩文。

工具：`font.py`、`tools/inspect_font.py`。

## SCN局部道具结构 — Verified模式，完整格式未验证

已发现99个`68 00 + name[32] + GEO名称[32]`模式，名称均在113个规范道具名中。匹配必须核对完整NUL终止名称、前缀及后继GEO字段；原NUL后的旧填充值保持。最小可改容量以原字符串长度为准，不扩成32字节。

## 关联名清单与正文目录 — 本项目定义

`mystic-nights-linked-names` v1保存源范围hash、113组规范ID和698引用；字段`capacity`是写入span，SCN/ELF含原NUL，SCR不含引号；`max_encoded_bytes`统一不含终止符。核心清单重建后必须完全相同，删掉一处引用也会拒绝修改。脚本/SCN/ELF的引用数组是静态闭包，不意味着所有计算型引用已证实。

`localization-catalogue` v1索引引用同一目录下的JSON文件。源ID、偏移、容量、控制符和上下文不可变；仅`draft`/`reviewed`进入构建。`partial`允许显式未译项，`full-text`要求全部非空字段有译文。文档逻辑页携带强制镜像声明，同一target生成两份资源；原版92页与英文107页不按偏移混配。

## 辅助文本 — Verified

NETGUICD.ELF有270个UTF-8 NUL韩文槽，另有多语言段，配套NETGUI/KOREAN.PF。DATA/AGREE.TXT为8180字节CP949纯文本，行尾是CR CR LF，`<END>`终止读取。辅助目录的`source_bytes`/`source_sha256`不含NUL，主ELF构建行的`capacity`/`source_sha256`包含完整写入span。

`assets/auxiliary-text-sources.json`锁定主ELF38个补充槽：通关/商标两个漏项，以及渲染调用链核实的36个原始英文界面/角色名。默认只用原字符串+NUL；6个角色名配方显式增加最小`padding_bytes`，表示原终止符后已核对为零的对齐字节（1或2）。提取/构建验证原文、全部NUL、原盘hash；未声明padding时仍按原长度拒绝溢出。每项静态引用扫描证据记录在该配方中，不代表可任意借用其他对齐空间。

## NETGUI PF — Verified 只读结构与等长字形覆盖

PF不是TTF。KOREAN.PF为4,251,264字节，47个子字体；韩文部分为26×26、4bpp、352字节字形步长，低半字节先出，原16色调色板不变。中文用显式Unicode别名映射到未被已调查原文使用的韩文字形槽，再按该映射编码为UTF-8。ASCII、原生符号、范围表、索引、metrics和对齐填充保持。完整偏移表、源hash和8组读取器锚点见[网络字体格式](NETWORK_FONT.md)。

## PS2 icon.sys — Verified 网络配置元数据

`CNF/ICON_EN.SYS`为964字节、`PS2D`标识。`u16LE@0x06`是标题内的换行**字节偏移**；CP932标题在`0xC0`，容量68字节含NUL填充，后继三个图标文件名在`0x104/0x144/0x184`。网络标题译为“通信配置”，换行偏移24→8，其他字节保持。`SYS_NET.ICO`、网络配置目录和协议键不变。

主游戏存档标题`Mystic Nights`走`CopyIconFile`→`AsciiString2Sjis`，保留该ASCII品牌字符串。它是固件字体路径，不使用游戏中文图集；直接写入游戏别名字码会被错误再次转换。源锚点与配方见`assets/save-metadata-slots.json`。

## 图像文字 — Verified 配方限定

`indexed-artwork-delta`的可选`index_reference_sha256`是创作阶段的前版索引身份记录，不是普通构建的新输入。增量导入可显式提供同头/同CLUT、hash锁定的reference，仅保留允许区域内与输出量化RGBA完全相同的前版索引别名。最终差分仍完整绑定原盘source/modified哈希和正反向区间，不依赖reference文件来构建或恢复。

游戏贴图由三种已观察到的单图、线性TIM2配置组成：RGBA32，以及8bit索引配16bit/32bit CLUT。`graphics.py`只对配方明确支持的配置回填；每张原纹理和每个编辑矩形均绑定hash。清单保存所有物理副本，等长重建保留原尺寸、头部、调色板及矩形外像素。完整图像覆盖与背景处理方式见[图像文字](GRAPHICS_TEXT.md)。

`indexed-artwork-delta` v1 可选 `state_checks` 是本项目的离线回归数据，不写入游戏。每项有唯一 `id`、`normal/selected` 两个选择器（`rect=[x,y,w,h]`、含边界的 `rgba_min/rgba_max`），`min_row_pixels/min_column_pixels` 排除孤立高光，`max_width_difference/max_height_difference` 限定核心外接矩形差。可选 `horizontal_runs` 在独立矩形内检查符合 RGBA 条件的最长连续横线，不能超过 `maximum`。正向差分先验证输出 hash，再执行这些规则；反向恢复只验证原字节与原 hash，不要求原文符合译文字形规则。

## NETGUI 原始背景与 RGB24 图像差分 — Verified / 本项目定义

`NETGUI/BG.RGB` 为 640×448、逐行 RGB24，无文件头，860160 字节；原 SHA-256 为 `b23b8757334972d171fac4bc49d0550003150dca177322d8400007a754536eb8`。像素 `(x,y)` 的 RGB 位于 `(y*640+x)*3`。离线按该布局解码得到完整联网背景；标题位置 `[7,195,225,29]`，不是 TIM2，也不经过 CLUT。

`assets/raw-image-slots.json` 保存来源、尺寸、文字 ID 与允许矩形；`locales/<locale>/raw-images.json` 保存目标文字和差分文件。`rgb24-artwork-delta` v1 保存完整源/新 SHA、长度、`profile=[width,height,3]`、译文绑定和升序不重叠的 `byte_offset/before/after` 数组。工具拒绝改写矩形外字节、未知来源、越界/重叠、译文漂移、空差分和错误输出哈希。反向交换 before/after 并复验原哈希。

普通构建重放已提交差分，不读取本机创作 PNG；修改版验证从原盘独立重放，并检查所有其他像素、文件长度及 ISO LBA。与 U508 系列图像的亮度/缩放关系仅为近似观察，不作为精确背景重建依据。

## 整盘稀疏补丁 v1 — 本项目定义

ZIP内包含`manifest.json`与各区间before/after内容；不执行或解压其中任何路径。清单记录format/version、原/新全文件size及SHA-256、升序不重叠offset/size、before/after成员名和SHA-256。

应用前检查原盘和所有段，应用后检查新盘全哈希；reverse交换before/after角色。生成ZIP时间戳固定，源码相同输入产生相同补丁。拒绝路径穿越、未知ZIP成员、重复JSON键、重叠和越界。工具：`patch.py`、`tools/apply_patch.py`。

## 图像检查扩展与高清配方 — 本项目定义

`indexed-artwork-delta` 的 `size_groups` 持有多个选择器、`min_row_pixels/min_column_pixels`、`max_height_difference` 以及可选 `expected_height`；跨行比较而非只比较同一行两态。选择器可有 `exclude_points`：限定在矩形内、不重复的 `[x,y]`，只用于已核对的原材质高光，不用于删除不满意的字形。`shape_pairs` 可检查两态归一化后的像素集合相同和 `center_twice`（像素边界中心乘二）误差；这不是 OCR 或风格验收。

`hd-artwork-recipe` v1 持有 `scale/serial/textures`。每纹理以最终原生 member SHA 和实际 RES offset/size 绑定；`base_delta` 是从最终原生字图到无字原材质的标准可逆索引差分。`allowed_hd_rectangles` 是输出坐标。`layers` 的 `rect` 不重叠，`pixels_rle` 为 `[count,[r,g,b,a]]`，严格等于矩形像素数：

- `replace-region`：贴入自创图层的原始 RGBA。
- `rgb-mask-keep-alpha`：A 仅为覆盖率，混合 RGB、保留原 A。
- `rgba-mask`：A 为覆盖率，同时按 `alpha_peak` 混合原始 A；覆盖255时精确返回 alpha_peak，不把 PS2 原始 A 当普通255制不透明度再次合成。

构建验证最终 ISO、原生 member、base 差分、受保护像素、PNG 和完整清单。`pcsx2-hd-main-font-pack` / `pcsx2-hd-artwork-pack` v1 的 `textures[]` 逐项记录精确 texture/CLUT/bits 文件名、源 SHA 和 PNG size/hash/dimensions。安装器只接受一个匹配格式的清单，按所有权列表预检和可逆替换。

## 图片审查稳定顺序与源材质预期

`assets/image-review-order.json`以原盘SHA绑定1140个唯一TIM2源hash；必须与闭合源清单完全相等且无重复。恢复原图只改变分类，不改变编号。筛查构建器按成员序号读写重复名称，避免同名成员错误回读。

图片质量清单的`material_regressions`可声明`expectation: preserved|changed`，默认保留旧`changed`语义；源样本hash始终先验。页脚/复选框差分可声明`anchor_gap_groups`：轴、源图图标矩形、字面RGBA选择器、前后关系、最小间距和差异容差；正向构建及最终ISO回读均检查，反向恢复仍按源/新hash和范围验证。
## 图片锚点的跨轴对齐补充

`anchor_gap_groups` 可选 `max_cross_axis_center_error_twice`，为非负整数，单位是半像素。每项既按 `axis` 检查文字与原图标边缘间距，也比较另一轴的文字实测边界中心与 `anchor=[x,y,w,h]` 中心。省略此字段保持旧配方行为；显式 null、布尔和越界值拒绝。锚点坐标来自源图，非 OCR 推测，不改变图标像素。此规则属于通用像素核验，文字颜色、区域、允许误差仍归 locale 美术数据。
# 新增格式研究入口

- 原生过场脚本的 CRLF 行命令、6 字节统一节点、24 字节 CAPTION、camera BIN 头及同尺寸注入：见 [CUTSCENE_SUBTITLES.md](CUTSCENE_SUBTITLES.md)。原盘 47 场景未使用 CAPTION；存在读取函数不代表原游戏已会显示字幕。
- 过场SOUND记录为8字节；其reader明确忽略POSITION token `0x151`。受支持ELF的七处守卫与仅针对BGM/VOICE的精确零POSITION容量省略见[听审回填](SUBTITLE_LISTENING_20261106.md)。CAPTION/OBJECT等其他块的POSITION有各自语义，不适用此省略规则。
- VAG 的 48 字节 big-endian 头、MIH 的 64 字节 little-endian 布局、MIB 交错及末块有效长度：见 [CUTSCENE_AUDIO.md](CUTSCENE_AUDIO.md)。音频秒数不直接等同于游戏 FRAME。
- CLUT16 的 RGB5 左移、显式 TEXA 和精确替换键：见 [HD_PALETTE_PROFILES.md](HD_PALETTE_PROFILES.md)。拒绝未知状态，不用 CLUT32 解释套入 16 位调色板。
# 同稿高清区域配方 v1

`hd-image-localization-catalogue`绑定当前locale graphics.json原字节SHA及每个区域recipe SHA。`hd-localized-artwork-guide`含原/新TIM2 SHA、原生配方SHA、译文字段、4×几何、非重叠区域RGBA RLE及可选显式HD donor。每个run为`[像素数,[R,G,B,A]]`，区域总数、顺序、长度、像素SHA必须完全闭合；guide alpha是display域，输出alpha按完整原生CLUT处理，绝不默认再乘2。外层可声明`encoding=gzip-json`与精确`decoded_size`，gzip mtime=0、单配方上限64MiB，目录绑定压缩文件全SHA。配方不是可直接安装的PNG。见[HD_LOCALIZATION.md](HD_LOCALIZATION.md)。
