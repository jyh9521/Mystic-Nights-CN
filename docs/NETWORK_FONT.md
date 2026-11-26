# NETGUI 网络字体

## 结论与证据等级

**Verified（静态文件、指令与回读）**：网络模块使用独立的 Sony `libpfont` 位图字体，而非主程序的 `FONT.FNT` / TIM2 字库或 TrueType/OpenType 文件。`NETGUICD.ELF` 的 UTF-8 回调解码 Unicode 码点后查询 PF 的范围表和字形索引。中文汉化无需改动该回调或 PF 结构，只需将中文字符经显式映射编码到保留的 Hangul 码位，并替换对应码位的像素。

相关模块：

- `src/mysticnights/network_font.py`：严格解析、码位分配、编解码、字形生成与回读。
- `tools/inspect_network_font.py`：校验原盘、两个 PF 与 8 处指令锚点，可生成独立字体副本与字形预览。
- `tests/test_network_font.py`：无游戏资产依赖的合成 PF/TTF、物理别名保护与完整构建测试。

> [!NOTE]
> 本页结论属于静态分析与离线回读验证，网络界面排版、输入法、用户名与服务器连通性仍需游戏内实测。

## 原始资源身份

支持原盘 SHA-256 为 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`（`1,696,530,432` 字节）：

| ISO 路径 | 字节数 | SHA-256 |
|---|---:|---|
| `NETGUI/KOREAN.PF` | `4251264` | `845cf99db8ae8df6b475ad8cc3e7f52cbba2d59a316b9c01d04142001613415a` |
| `NETGUI/EUROPEAN.PF` | `637456` | `d5457e8df9ab75d406eca52c2e07adaad06ecbef4cbc7dc29026296193562bae` |
| `NETGUICD.ELF` | `4080440` | `ca08a4638d883d8f3216a04a3b1fc28ad14c58643671407420de03f5264ea5d1` |
| `NETGUI/JIS2UCS.BIN` | `131072` | `d1c0f65ac91bc52cb58dcba7d5d7b21452301b18106ecb2e10f8c26e88f3bdfb` |
| `NETGUI/UCS2JIS.BIN` | `131072` | `349e34b8841c6429a4c973c43545ac32496a50cf08a5ad5fd03b3cd27c1e11b0` |

- 两份转换表各含 65,536 个小端 `u16`（ASCII 范围恒等映射），当前字形覆盖不改动这两张表。`NETGUI/BG.RGB` 为背景数据，`EFF.BD` / `EFF.HD` 为音频资源。
- `NETGUICD.ELF` 文件偏移 `0x3b37a8` 处为 16 字节 `PsIIlibpfont1200`（后无 NUL）；`0x3b37b8` 起回调表前三项小端 `u32` 为 `0x11c7f0`（UTF-8 解码）、`0x11c890`、`0x11b690`（字形绘制）。文件偏移 `0x3cd098` 处路径为 `cdrom0:\NETGUI\KOREAN.PF;1`，调用方含 `scePFontAttachData(sw.fd,pfont_data) failed`。

## PF 外层头

所有整数为小端，偏移相对整个 PF 文件（解析器仅支持两原文件实际配置）：

| 偏移 | 类型 / 长度 | 已确认内容 |
|---|---|---|
| `0x00` | `u32` | `0`（版本字段） |
| `0x04` | `u32` | `0`（版本字段） |
| `0x08` | `u32` | PF 总字节数（须等于实际文件长度） |
| `0x0c` | `u32` | `0` |
| `0x10` | 32 字节 | ASCII 名称，NUL 终止，余下为零 |
| `0x30` | 32 字节 | ASCII 样式名，NUL 终止，余下为零 |
| `0x50` | `4 × s16` | `ascent`、`descent`、最大 `advance`、`0` |
| `0x58` | `u32` | 子字体数量 |
| `0x5c` | `数量 × u32` | 各子字体相对 PF 起点的偏移 |

子字体偏移表后对齐至 16 字节（补零）。查找按文件顺序首次命中生效，后续重复码点被遮蔽：

| 文件 | 名称 / 样式 | 全局 metrics | 子字体 | 物理字形 | 有效码点键 | 被遮蔽键 |
|---|---|---|---:|---:|---:|---:|
| `KOREAN.PF` | `unknown` / `unknown` | `25, -2, 25, 0` | 47 | 11,965 | 11,964 | 1 |
| `EUROPEAN.PF` | `Adachi font ver0.1` / 空 | `33, -7, 30, 0` | 4 | 1,322 | 1,104 | 218 |

`KOREAN.PF` 前三块含 95、63、635 字形，随后 44 块覆盖 `U+AC00..U+D7A3` 全部 11,172 个 Hangul 音节（`43 × 256 + 164`），单元均为 26×26。`EUROPEAN.PF` 首块为 529 个 32×40 字形，其余三块对应 95/63/635 配置。

## 子字体头、Unicode 查找与 metrics

每块头长 `0x60` 字节，下表偏移均**相对该子字体起点**：

| 偏移 | 类型 / 长度 | 内容 |
|---|---|---|
| `0x00..0x0f` | `4 × u32` | `0, 0, 子字体总字节数, 0` |
| `0x10` | `u32` | `flags`（原盘仅 `0` 或 `8`；低三位为 `0` 表示 4bpp，bit 3 为 `1` 表示逐字 metrics、`0` 表示共享 metrics） |
| `0x14` / `0x18` | `float32` | 横/纵缩放（均为 `1.0`） |
| `0x1c` / `0x1e` | `u16` | 单元宽 / 高 |
| `0x20..0x27` | `4 × s16` | `ascent`、`descent`、最大 `advance`、`0` |
| `0x28` / `0x2c` | `u32` / `u32` | 字形数 / 位图偏移（`0x60`） |
| `0x30` / `0x34` | `u32` / `u32` | Unicode 范围记录数 / 范围表偏移 |
| `0x38` / `0x3c` | `u32` / `u32` | `u16` 映射项数 / 映射表偏移 |
| `0x40` / `0x44` | `u32` / `u32` | metrics 记录数 / metrics 表偏移 |
| `0x48` / `0x4c` | `u32` / `u32` | 未解释辅助表数量 `0` / 偏移与调色板起点相同 |
| `0x50` / `0x54` | `u32` / `u32` | 调色板项数 `16` / 调色板偏移 |
| `0x58` / `0x5c` | `u32` / `u32` | 均为 `0` |

范围记录为 16 字节（`first, last, map_base, glyph_base`，升序不重叠，闭区间 UCS-2）：

```text
relative = u16_map[map_base + code_unit - first]
relative == 0xffff  → 本子字体缺字，继续查后续子字体
glyph_index = glyph_base + relative
```

布局顺序：位图 → 范围表 → 映射表（尾补零至 16 字节对齐） → metrics → 16 项 RGBA 调色板。原盘含落在 surrogate 区的自定义符号键，解析器原样保留，但目标 UTF-8 编码器拒绝 surrogate 与非 BMP 字符。

每条 metrics 为 16 字节（8 × `s16`），已确认 `+0x0c` 为 `advance`（Hangul 通常为 `(1, 24, -1, 26, 24, -2, 25, 0x4001)`，末块末字段为 `0`），中文覆盖保持整张 metrics 表不变。

## 位图与调色板

每个字形为独立线性 4bpp 单元，每字节**低 nibble 先出、高 nibble 后出**，单元向上对齐至 16 字节：

- `26 × 26`：338 字节像素 + 14 字节对齐区，`stride = 352`（覆盖仅写 338 字节有效像素）。
- `32 × 40`：640 字节像素，`stride = 640`。

原盘 16 项 RGBA 调色板（PS2 alpha `0..128`，实际最大 `125`）：

```text
00000000 00000019 00000032 0000004b
00000064 33333332 3333334b 33333364
3333337d 6666664b 66666664 6666667d
99999964 9999997d cccccc7d ffffff7d
```

生成器使用锁定 Noto 按 23px、4× 超采样量化到原调色板（白笔画 + 黑外缘），不改动调色板或 metrics。

## ELF 指令锚点

文件偏移换算：`file_offset = VA - 0xff000`。工具校验完整 ELF 哈希与以下 8 处原始机器字节：

| 名称 / VA | 原始字节（hex） | 核对结论 |
|---|---|---|
| AttachData `0x11c3ec` | `0000a28c040040140000bfff0400a28c03004010` | 拒绝 PF `+0/+4` 非零版本字段（函数入口 `0x11c3e8`） |
| 子字体 `0x11c438` | `5800828c0800e0032d1000002a10a200fcff401080180500211883005c00628c0800e003` | PF `+0x58` 数量、`+0x5c` 相对偏移表（入口 `0x11c430`） |
| Unicode 查找 `0x11a4b4` | `0000e48c0800e28c232024013c00038e2110440021180302401002002110430000004394250065102d2000020c00e28cda71040c21884300` | 范围首值/`map_base`、subfont `+0x3c` `u16` 索引、`FFFF` 缺字及 `glyph_base`（函数 `0x11a3f8`） |
| metrics 模式 `0x11a534` | `1000028ec21002000100423005004010001911004400028e2110020203000010211043004400028e21100202` | `flags` bit 3 选择逐字 metrics 或共享记录 |
| 像素深度 `0x11c768` | `1000828c0400032407004230c01002000800e0030a106200` | `flags` 低三位为 `0` 对应 4bpp |
| UTF-8 三字节 `0x11c830` | `f000a22c030040100f00a3300700001002000724` | `E0..EF` 取低 4 位并读取两续字节（回调入口 `0x11c7f0`） |
| UTF-8 续字节 `0x11c85c` | `800008240000c590c000a230f9ff48140100c624801903003f00a230ffffe724f8ffe01425186200` | 检查 `80..BF`，左移 6 位并合入低 6 位 |
| advance `0x11bcd8` | `0c00438406004684002883446029804608004484` | 从 metrics `+0x0c` 读取 `s16` 转浮点计算 advance |

## 中文映射、保护与容量

- `collect_protected_codepoints` 扫描 `NETGUICD.ELF` 所有 `PT_LOAD` 段的完整可打印 NUL 终止 UTF-8 字符串，保护 **579 个非 ASCII 码点**（含 257 个 Hangul，覆盖全部 270 条源文的 259 个非 ASCII 字符）。
- 2026-11-04 版本的 270 条中文目标需 **293 个非 ASCII 字符**：9 个原生符号保持原码位与像素（`U+201C`、`U+201D`、`U+25B3`、`U+3002`、`U+FF08`、`U+FF09`、`U+FF0C`、`U+FF1A`、`U+FF1F`），其余 284 字分配到未保护的 Hangul 码位并生成 Noto 字形（物理共享槽受保护）。
- 网络目标须经 `network_font.encode_text(target, mapping)` 编码（非 ASCII 均为 3 字节 UTF-8），不得直接写入原始中文 UTF-8；静态未引用不排除用户名、昵称或输入法等动态输入命中相应 Hangul 码位。

## 重建与局部验证

在仓库根目录执行（输出目录须尚不存在）：

```powershell
python -X utf8 -m unittest discover -s tests -p test_network_font.py -v
python -X utf8 tools/inspect_network_font.py --iso '[full2]미스틱 나이츠(K).iso' --catalogue locales/zh-CN/network.json --output build/network-font-inspection
```

以下脚本可针对生成的 `MODIFIED_FILE.PF` 验证局部差分与可逆回滚：

```powershell
@'
from pathlib import Path
import sys, tempfile
sys.path.insert(0, "src")
from mysticnights.versions import load_version, verify_original
from mysticnights.patch import build_patch, apply_patch
out = Path("build/network-font-inspection")
image = verify_original(Path("[full2]미스틱 나이츠(K).iso"), load_version(Path("assets/game-version.json")))
raw = image.read("NETGUI/KOREAN.PF")
with tempfile.TemporaryDirectory(prefix=".pf-check-", dir=out) as directory:
    work = Path(directory)
    source, applied, restored = (work / name for name in ("source.pf", "applied.pf", "restored.pf"))
    source.write_bytes(raw)
    build_patch(source, out / "MODIFIED_FILE.PF", out / "DIFF_FILE.zip")
    apply_patch(source, out / "DIFF_FILE.zip", applied)
    assert applied.read_bytes() == (out / "MODIFIED_FILE.PF").read_bytes()
    result = apply_patch(applied, out / "DIFF_FILE.zip", restored, reverse=True)
    assert restored.read_bytes() == raw
    print("PF ROLLBACK PASS", result["sha256"])
'@ | python -X utf8 -
```

### 局部构建与回滚基线记录（2026-11-04）

绑定当时 `network.json`（SHA-256 `c347d9b69335e0e0b3bc17a0c682a992ed4ccfee0643c07541cb9ffaf19af2e1`）与 Noto（SHA-256 `2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b`）：

- **BASELINE**：47 子字体、11,964 有效键、579 保护码点。
- **MODIFIED**：270 字段、293 字符、284 覆盖；长度 `4,251,264`，SHA-256 `5e2610ab0970b2c8d937d1890f9fc19a078d90cfef54e1f43417f081d647f6f0`（两次独立重建逐字节一致）。
- **差分与回滚**：局部差分 `99,773` 字节 / 24 ranges（SHA-256 `ff12078d3a45bd786f03a3319b267198b61400e124a38f923ae9f1393ef7d896`）；Git Bash 执行 `ROLLBACK.sh` 恢复原 SHA-256 `845cf99db8ae8df6b475ad8cc3e7f52cbba2d59a316b9c01d04142001613415a`；20 项无原盘合成测试通过。
