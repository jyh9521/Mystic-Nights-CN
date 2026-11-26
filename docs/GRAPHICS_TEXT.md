# 图像文字与纹理调查

> [!NOTE]
> 本文记录原盘全量 TIM2 与非 TIM2 图像载体的逆向调查、术语约定与模糊字迹保留边界。全盘覆盖已由早期的 136 张逐步扩充至 2026-11-05 的 187 张（见 [ARTWORK_AUDIT.md](ARTWORK_AUDIT.md)）及 2026-11-06 的 **195 张 TIM2 / 365 成员 / 512 字段**（见 [RUNTIME_IMAGE_FEEDBACK.md](RUNTIME_IMAGE_FEEDBACK.md)）；下文早期批次数字保留作历史参考。

## 美术原则

- 所有有可靠原文依据的可见图字均纳入译文与定位清单。
- **模糊文字保持原状，不猜字**：模糊手稿与极小装饰微字保持原像素，与可读标签分别记录。
- **原风格重绘**：已否定黑/红纯色方块遮盖后直贴普通字体的做法（旧 `reviewed-solid-panel` 预览仅作研究证据）；重绘须还原原字底纹并匹配原图描边、发光、阴影、材质、颜色与字重，保持字区外原画、边框与连线不变。

## 原盘纹理普查（Verified）

支持原盘（SHA-256 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`）的 209 个 RES 中共有 **2,634 个 TM2 物理引用、1,140 个唯一 SHA-256 纹理**（其中 UI 范围 230 张），全部解码核验：

| 图像类型 | CLUT 类型 | 唯一纹理数 | 说明 |
|---|---:|---:|---|
| 8-bit indexed (`5`) | RGB5A1 (`1`) | 631 | 已验证 |
| 8-bit indexed (`5`) | RGBA32 (`3`) | 494 | 已验证 |
| RGBA32 (`3`) | 无 (`0`) | 15 | 已验证；文字回填器当前仅写 indexed |

TIM2 为 v4 单图线性格式（16 字节文件头 + 48 字节图片头，`picture_format=0`、`mipmaps=1`）；256 色 CLUT 逻辑索引交换 bit 3 与 bit 4，32-bit CLUT 与 RGBA32 的 PS2 alpha `0..128` 在预览时映射到 `0..255`，RGB5A1 最高位为 alpha。

### 上游英文化对比

对比 `jeremydecola/Mystic-Nights-Translation`（提交 `d58734cccf29b702330d131ea981de45512d3b76`），逐 RES/TM2 字节比较仅发现 6 个修改的纹理 payload：`RES/UI/COMPANY.RES:WARNING.TM2`（对应 `GRAPHICS/COMPANY/0003.tm2`）与 `RES/UI/ITEM.RES:U335.TM2`～`U339.TM2`（对应 `GRAPHICS/ITEM/0011.tm2`～`0015.tm2`）。

## 定位数据与术语约定

- `assets/graphics-text-slots.json`：原纹理/RES 哈希、成员偏移与长度、像素矩形哈希、profile、文字区与保护区。
- `locales/zh-CN/graphics.json`：独立译文、状态与锁定字体哈希。
- `tools/inspect_graphics_text.py`：原盘校验、全量 TM2 解码、上游比对与结构验证。

术语与保留规则：

- `MYSTIC NIGHTS` → **诡秘之夜**；`GALLERY` → **画廊**；`매크로` → **快捷语**；`VITAL CREATIONS` → **生命创造**。
- 门卡 `CP` / `MEL` 保留原缩写（“2层CP通行证”“2层MEL通行证”）。
- `D.I.A`、未证实展开的技术代码、楼层/门号、谜题数字 `46559`、按键图标与 `L1`/`R1`、MN 徽记、DNAS 及公司标志/版权按原用途保留。
- 职员表人名汉字为音译稿，源韩文逐项保留在定位数据中。

## 七张优先重绘图与手柄分块

完整交接坐标位于本地 `build/full-translation/style-redraw-handoff/handoff.json`：

| 成员 | 原尺寸 | CLUT | 原分辨率 PNG 索引 |
|---|---:|---:|---|
| `L001_004.TM2` | `512×256` | 32-bit | `0084` |
| `L001_006.TM2` | `256×256` | 32-bit | `0085` |
| `WARNING.TM2` | `512×512` | 16-bit | `1047` |
| `U335.TM2` | `256×256` | 32-bit | `1095` |
| `U336.TM2` | `256×256` | 32-bit | `1096` |
| `U337.TM2` | `256×256` | 32-bit | `1097` |
| `U338.TM2` | `256×256` | 32-bit | `1098` |

四张操作图拼接成 512×512 整图（手柄、引导线及底部脚注“快捷语仅在联机模式中使用”跨分块连续，整图审校后切回四块）：

```text
U335 (0,0)     U336 (256,0)
U337 (0,256)   U338 (256,256)
```

## 模糊字迹：明确保留原图

五张 512×512 画廊手稿（各 1 个物理引用，多源检索未发现同幅高清原画）保留未转录手写区，仅局部汉化可辨认的 `FRONT / BACK / REAR / SIDE / TOP VIEW` 等视图标签：

| 画廊成员 | 保留原像素区域 |
|---|---|
| `GALLERY_16` | 右上脚部 / 截面草图旁小字 |
| `GALLERY_17` | 左下箭头前短词、下方头部草图旁小标注 |
| `GALLERY_19` | 右上小标注及剪影下方手写行 |
| `GALLERY_20` | 左侧两处手写说明及其他未确认短标记 |
| `GALLERY_21` | 底部手写说明及未确认短标记 |

场景微字（如 `G370`、`G376`、`G397` 及 `G206` 非 WEAPONS 变体）同样保持原像素，早期缩略图猜测的 `FOOD`/`LOCKED` 等已撤回。

## 非 TM2 图像载体

- **`NETGUI/BG.RGB`**：`860,160` 字节，640×448 无头线性 RGB24（原 SHA-256 `b23b8757334972d171fac4bc49d0550003150dca177322d8400007a754536eb8`）。左侧标题 `[7, 195, 225, 29]` 已按原淡黄斜体风格重绘为“诡秘之夜”（新 SHA-256 `af7469b9f697ad2728ba7669a1e43d146115d403e4bb29ff638b860088fc1aec`），配置见 `assets/raw-image-slots.json` 与 `locales/zh-CN/raw-images.json`（不计入 TIM2 数量）。
- **PS2 存档图标**：`CNF/SYS_NET.ICO`（33,688 字节）与 `DATA/LIST.ICO`（73,072 字节）末 32,768 字节按 128×128 RGB5A1 解码为 PS2/网络标志与怪物眼睛贴图，无自然语言文本，保持原样。

## 调查与单元测试命令

```powershell
python tools/inspect_graphics_text.py --iso '[full2]미스틱 나이츠(K).iso' --upstream build/research/upstream --output build/graphics-census
python tools/inspect_graphics_text.py --iso '[full2]미스틱 나이츠(K).iso' --preview-only --manifest assets/graphics-text-slots.json --locale locales/zh-CN/graphics.json --font build/fonts/NotoSansCJKsc-Regular.otf --output build/graphics-preview
python -m unittest discover -s tests -p test_graphics.py -v
```

透明像素量化采用预乘 alpha 距离（避免低覆盖边缘错选高亮不透明色形成毛边）；字体只读取并校验一次，避免二次读取的 TOCTOU 风险。
