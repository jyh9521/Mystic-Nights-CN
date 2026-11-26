# 高清替换的 CLUT16 显式取样配置

## 来源核对（Verified offline）

原盘 `ST0101_905.TM2` 的 `TEX0` 为 `0x10000221310000`（`PSMT8`、`CSM1`、`CPSM2` 16 位调色板）。256×256 像素索引按块内顺序计算 XXH3；CLUT16 须先展开为逻辑 RGBA 调色板再计算独立 XXH3。

参照固定版本 PCSX2 **v2.9.155** 源码：

- [GSClut.cpp](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/GSClut.cpp) 的 `Expand16`（约 812..845 行）：将 RGB5 直接左移 3 位（不可按 `*255/31` 归一化或 bit 复制），并依据 `TEXA` 选择 alpha。
- [GSTextureReplacements.cpp](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/Renderers/HW/GSTextureReplacements.cpp) 的 `HashCacheKeyFromTextureName`：索引纹理文件名不额外附带 TEXA 字段，由展开后的 1,024 字节 RGBA 参与 CLUT 哈希。

按 `TA0=0, TA1=128, AEM=false` 展开后（RGB5 白为 `248`，alpha 为 `0` / `128`），`ST0101_905.TM2` 的纹理哈希 `a96bd077c53d25b4` 与调色板哈希 `1b801200428cb3db` 精确命中外部高清包中的 `a96bd077c53d25b4-1b801200428cb3db-00002213.dds`（另三种 G293 与 CLUT16 的 G282 亦精确命中，原始记录见本地 `build/runtime-feedback-20261106/font/clut16-source-verification.json`）。

## 配方声明与拒绝规则

CLUT16 图字项必须在配方中显式声明：

```json
"clut16_texa": {"ta0": 0, "ta1": 128, "aem": false}
```

`tim2_replacement_identity` 与 `raw_atlas` 均接收同名可选参数，确保最终原生身份、无字基底解码与输出校验使用同一配置：

- 拒绝 CLUT16 缺省/空配置、额外键、布尔伪整数、越界 `TA0`/`TA1` 或非布尔 `AEM`。
- 当前仅支持已核对的 `AEM=false` 分支，显式拒绝 `AEM=true`。
- 仅接受单 mip、256 项 16 位调色板、尺寸匹配的 `PSMT8` + `CSM1`/`CPSM2`。
- 向 CLUT32 误传 `clut16_texa` 直接拒绝，不静默忽略。
- 同一索引源在不同运行时 `TEXA`/调色板下可能产生不同键，须有独立证据后再声明，不生成无 CLUT 通配文件名。

## 回归测试

```powershell
python -B -X utf8 -m unittest discover -s tests -p test_hd_palette.py
python -B -X utf8 -m unittest discover -s tests -p test_hd_*.py
```

`tests/test_hd_palette.py` 使用自创 16×16 索引 TIM2 与独立 RES 夹具验证 RGB5 左移、原始 alpha、严格参数校验、头部拒绝与完整安装/撤销链路（新增 5 项，全部 32 项 HD 测试通过）。
