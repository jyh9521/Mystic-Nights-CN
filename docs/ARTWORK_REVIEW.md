# 原风格图片重绘与导入说明

> [!NOTE]
> 本文汇总本作原风格图片重绘的通用方法、导入命令与早期批次（首批 7 图、界面续批 30 图、场景/物品/画廊 99 图及主菜单迭代）的技术记录。后续针对玩家反馈的逐项修订请查阅 [IMAGE_FEEDBACK_C7.md](IMAGE_FEEDBACK_C7.md)、[IMAGE_FEEDBACK_E004.md](IMAGE_FEEDBACK_E004.md)、[IMAGE_FEEDBACK_17E7.md](IMAGE_FEEDBACK_17E7.md)、[IMAGE_FEEDBACK_E97F.md](IMAGE_FEEDBACK_E97F.md) 与 [RUNTIME_IMAGE_FEEDBACK.md](RUNTIME_IMAGE_FEEDBACK.md)。

## 重绘原则与可复现差分

- 所有图片文字均通过 `locales/zh-CN/artwork/*.json` 保存源绑定稀疏像素差分（记录源 SHA-256、原生 profile、允许矩形、译文绑定与逐像素 before/after），**普通构建直接重放差分，不调用图像生成服务，也不提交完整原图**。
- `artwork.py` 拒绝源哈希变化、越区写入、范围重叠、译文漂移、空差分与输出哈希不符；`source-style-only` 禁止退回早期的纯色方块遮盖路径。
- 所有预览均从最终原生 TIM2 调色板索引回读，原文件长度、头、CLUT 与文字区外像素保持不变。

### 可复用重绘提示词（内置 `image_gen`）

输入必须为原盘导出的原图：

```text
Edit the supplied original game texture. Localize ONLY its lettering into the
provided exact Simplified Chinese text. Match the original stroke weight,
condensation, bevel, outline, glow, shadow, material and palette. Remove all old
letter strokes INCLUDING dark outlines and shadows. Reconstruct the complete
old text bed with a seamless continuation of its original textured material.
Never add flat color rectangles, black backing panels, new frames or banners.
Keep the original atlas geometry, frame edges, artwork, lines, endpoints and
transparency. Do not redesign or move the underlying art. Output no comparison.
```

主菜单及状态对附加约束：

```text
Isolate ONLY the lettering. Exclude capsule frames, highlights, underline-like bars and background from glyph bounds. Match paired state dimensions after native CLUT quantization, not merely high-resolution crop dimensions.
```

## 原生图片导入工具

### TIM2 索引图导入

`recipe.json` 结构：`{"allowed_rectangles": [[x, y, width, height]], "targets": {"slot-id": "localized text"}}`（可选 `state_checks`、`clear_regions`、`palette_constraints`、`reference_rectangles` 等规则见 [FILE_FORMATS.md](FILE_FORMATS.md)）：

```powershell
python -X utf8 tools/import_artwork.py --source original.TM2 --source-sha256 SOURCE_SHA256 --png reviewed-native.png --recipe recipe.json --output new-artwork-delta.json
```

- 导入器仅按预乘 alpha 距离量化到原 CLUT，保留未改像素原索引与等效透明 RGB，并立即正反向验证。
- **增量再导入**：可选 `--reference prior-localized.TM2 --reference-sha256 HASH`（配合可选 `reference_rectangles`）在允许区域内、量化 RGBA 完全相同时优先保留前版索引别名，避免无意义的同色索引跳变（如 17e7 的 93 号主海报保留前版索引，侧边恢复原盘索引）。

### 无头 RGB24 导入（`NETGUI/BG.RGB`）

`raw-recipe.json` 示例：`{"profile": [640, 448, 3], "allowed_rectangles": [[7, 195, 225, 29]], "targets": {"NETGUI/BG.RGB/title": "诡秘之夜"}}`：

```powershell
python -X utf8 tools/import_raw_artwork.py --source original.rgb --source-sha256 SOURCE_SHA256 --png reviewed-native.png --recipe raw-recipe.json --output new-raw-delta.json
```

## 历史重绘批次记录

### 1. 首批 7 张核心界面图

覆盖 `L001_004`（主菜单：暖金普通态/银白高亮态，`诡秘之夜 / 新游戏 / 读取游戏 / 联机游戏 / 画廊 / 按START键`）、`L001_006`（难度与角色：`简单 / 普通 / 困难 / 詹妮弗 / 布鲁斯 / 艾伦 / 亨利 / 弗兰克`）、`WARNING`（破损磨蚀白字，无黑底条）及 `U335`–`U338`（512×512 手柄操作图整图重绘后切回 4 块 256×256，保留蓝色手柄与连线，仅“快捷语”用原橙色）。

### 2. 界面续批（+30 张 / 146 项，累计 37 张 / 189 项 / 77 成员）

涵盖 `L001_007`（其余五名角色）、`U120`/`U339`/`U340`（载入与设置）、`UIGAL`/`U403`（画廊与游戏结束）、`U317`×2/`U516`×2/`U204`/`U208`/`U528`/`U538`（系统与身份卡，其中 `U317` 底部四条灰字为独立暗淡状态，须保留）、`U548`/`U549`（扁平青色 HUD 字）、`U508`/`U555`/`U560`（`U555` 四象限照片取自原 `U552`/`U554`/`U551`/`U553`）、`NLOGSOFT`/`SCEK`/`THEEND`/`U801`–`U807`（职员表人名为音译稿）。本机创作溯源位于 `build/artwork-continuation/provenance.json`。

### 3. 场景、物品与画廊（+99 张 / 213 项，累计 136 张 / 402 项 / 246 成员）

按光照/调色变体独立绑定源哈希与 CLUT：两种 `G362`（“注意 / 请勿靠近 / 设备正在运行”，无逗号）、`G341`（按黑底可见色反求索引，不套旧字 alpha）、`G293`/`G397`、门卡（保留 `CP`/`MEL` 代码）、画廊（`GALLERY_03` 斜排副标题用逐行窄带掩码避开 MN 徽记，5 张模糊手稿保持原状），另加 `NETGUI/BG.RGB` 标题。本机溯源位于 `build/artwork-completion/provenance.json`。

### 4. 主菜单多轮迭代摘要（2026-11-05 – 2026-11-06）

- **选中态字号与白线修正**：旧 `L001_004`（SHA `8e956ca33df0b3ae3473390c3adb12f9b8f8ec25d1a2f4c02f8f51a1ba178f5e`）因字形裁剪混入下框导致高亮缩水与 59px 白线；修正后（SHA `46209d66a054791c2dda965c8e5846118a0cb146127134bc024d55ed34e889c6`）四项注册为 `53×16`、`63×16`、`63×16`、`39×16`，普通/选中核心高 `14/12/13/13` 与 `14/13/13/13`，四条白线清零。
- **恢复既有字稿与完整内床**：否定中途的粗块/二值化稿，恢复原字稿（SHA `5722e3435eb105fcf4b05b69a0b15b1d48b39b4ac8dcaeee684503f72aadf826`）并由新无字玻璃材质（SHA `5b972a8d64416c80937ff1b4f7d7f984917a09b29a17fb92c01db2612d635d47`）重建 4 块 119×16 内床。
- **e97f 完整重绘**：对 8 张图重制完整构图、原 CLUT 候选 alpha 约束、17 对中心校验与 40 个新增原索引保护样本，详见 [IMAGE_FEEDBACK_E97F.md](IMAGE_FEEDBACK_E97F.md)。
