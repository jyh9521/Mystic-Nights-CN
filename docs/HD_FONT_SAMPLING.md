# 高清字库边界残墨与 ASCII 清晰度修正

## 问题定位（2026-11-06 玩家截图）

1. **ASCII 模糊（Verified offline）**：旧高清字库仅对 1,433 个已分配中文矩形重绘轮廓，95 个 ASCII（空格、数字、字母、标点）仍从原生低分位图最近邻放大，导致同句中的 `L2`、插槽 `1/2` 与中文清晰度不一致。
2. **字形边缘杂点/竖线（Verified offline）**：`FONT.FNT` 含 2,539 条记录，`LoadFont` 对 `Y + 1`、`H - 1`；`RenderString`（`0x1563DC..0x156520`）以 `x<<4, y<<4` 到 `(x+w)<<4, (y+h)<<4` 整数 UV 取样，未内缩半个原生纹素。旧高清流程保留了所有未分配像素，其中包括**不属于任何 FNT 实际取样矩形的间隔残墨**（8 页合计 `133,664` 个非透明高清像素 / `8,354` 个原生纹素，如“记”左右间隔原 alpha 15、“插”下方间隔原 alpha 70），双线性滤波采样边界时易读入这些残墨。

## 修复方案

- **清理未引用留白**：按全部 2,539 个 `[x, y+1, w, h-1]` 实际取样矩形建立占用图，将不属于任何取样矩形的纹素（水平间隔、FNT 首行留白及未引用尾区）全部设为 `alpha = 0`，不裁剪真实字形轮廓。
- **保留未改字形**：1,011 个未重绘的保留字形实际 UV 区域逐像素保持；FNT、字码、字宽、原生 TIM2、CLUT 与精确替换键不变。
- **重栅格 95 个 ASCII**：CLI 默认开启 `ascii_outlines=True`（通用函数提供显式布尔开关兼容旧调用方），以同一锁定 Noto 字体按原 ASCII 核心尺寸与基线生成高分轮廓并正面积 BOX 适配（无硬阈值截断，空格保持空白）。
- **混合文本预览**：预览图追加中英混排实句（如 `RES/SUBSYS.RES:EVENT.SCR@000399c5`：“【提示】 再按一次L2键，即可显示持有的其他恢复药。”）。

## 回归测试与重建

在仓库根目录执行：

```powershell
python -B -X utf8 -m unittest discover -s tests -p test_hd_font.py
```

新增 `test_unsampled_padding_cannot_leak_into_bilinear_glyph_boundaries` 在修复前真实红灯（`AssertionError: 128 != 0`），修复后 12 项测试全部通过。

```powershell
$env:PYTHONPATH=(Resolve-Path build/dependencies/hd).Path
python -B -X utf8 tools/build_hd_font.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --font build/fonts/NotoSansCJKsc-Regular.otf --output build/runtime-feedback-20261106/font/modified-pack
```

执行输出：`HD_FONT PASS pages=8 glyphs=1433 ascii=95 scale=4 padding=transparent native_mapping=exact png_readback=exact runtime=user-test`（退出码 `0`）。独立回读确认 8 页 PNG 中原 `133,664` 个间隔非透明像素已全部清零，1,011 个保留字形实际 UV 与原生 FNT 不变。

> [!NOTE]
> 本修复仅作用于可选 4× 高清主字库（不改动原生字库、网络 PF 或图片烘焙字）。实际 GS 滤波与游戏内加载效果仍待玩家验收；每次 ISO 变更后须重新生成高清字库包。
