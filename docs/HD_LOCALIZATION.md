# 外部高清贴图上的同稿汉化

## 设计目标

本流程直接在外部高清底图上绘制全部 **195 个已汉化 TIM2 源**的 4× 高清中文字图，而非让含文字贴图退回原生低分辨率（旧版“15 张高清 + 180 张原生回退”仅作为历史兼容基线，见 [EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md)）。中文译文、字体、字稿、排版、位置与状态严格与当前原生汉化保持一致。

普通重建仅依赖玩家本地原盘（锁定于 `assets/game-version.json`）、当前汉化 ISO/manifest 与外部高清包，不调用图像生成服务，也不读取私有母稿目录或历史压缩包。

## 数据与代码分层

| 路径 | 职责 |
|---|---|
| `locales/zh-CN/hd-image-regions/catalogue.json` | 195 个已汉化 TIM2 源的闭包、原生配方与高清细节配方完整哈希 |
| `locales/zh-CN/hd-image-regions/regions/*.json.gz` | 固定 `mtime=0` 的 gzip JSON，仅保存编辑区 RGBA RLE、译文字段、母稿身份、注册方式与 6 张异版英文 UI 的显式 donor（非完整原游戏图集，单配方上限 64 MiB） |
| `src/mysticnights/hd_image_localization.py` | 语言中立的区域合成、4× 采样约束、RLE 与回读校验 |
| `src/mysticnights/hd_palette_variants.py` | 完整 256 色运行调色板精确恢复与旧索引共享组分裂 |
| `tools/build_hd_localization.py` | 读取原盘、汉化盘、材质基包与高清包，生成可安装的 PNG 替换包 |

## 同稿约束与完整调色板恢复

- **同稿来源**：高清字面来自当前汉化已采用的选定高分母稿/真实 alpha 字稿，或当前原生使用的同一轮廓字体、字号与锚点配方（历史母稿经后续排版调整时，以当前原生汉化为低频几何与颜色真值）。
- **精确 4× 采样投影**：每个编辑原生像素对应一个 4×4 高清单元；合成器保留母稿高频细节，同时将 16 个原始 RGBA 样本的整数和严格约束为当前原生汉化值的 16 倍，并逐单元回读验算；编辑区外的外部高清 DDS 像素逐字节保持。（此约束保证 BOX 采样格一致，不替代游戏内双线性/mipmap/混色实机验收。）
- **完整 CLUT 恢复与键分裂**：实包中的 1,173 张文字 DDS 获得精确完整调色板匹配，汉化后分裂为 **1,179 个捕获键输出**（4 组共享原索引在汉化后分裂为不同新索引，覆盖了原图未用但中文新索引使用的颜色及 `TA1 > 128` 动态 alpha）。CLUT16 仅在 1,024 字节完整 RGBA 精确命中实包哈希时接受（`TA0=0, AEM=false, TA1=0..255` 为搜索候选）。
- **34 个未直接捕获源与 6 张英文 UI donor**：34 个缺少直接捕获的源同样实际绘制 4× 高清中文字图（不计为原生回退）。其中 6 张异版英文 UI（`WARNING`、`U335`–`U339`，5 张控制器/选项具有唯一完整 CLUT 命中，`WARNING` 为人工核对布局对应）显式绑定输入 DDS 完整 SHA；针对更宽的英文旧字床单独扩展清底区（清底像素已冻结进区域配方），中文位置与字槽保持不变。

## 重建、安装与回滚

先按 [BUILDING.md](../BUILDING.md) 构建同一汉化 ISO、高清字库与既有高清图字，再按 [EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md) 生成筛选后的材质基包，然后执行：

```powershell
python -m pip install --target build/dependencies/hd -r requirements-hd.txt
$env:PYTHONPATH=(Resolve-Path build/dependencies/hd).Path
python -B -X utf8 tools/build_hd_localization.py `
  --source-hd "用户高清包/SCKA-20055/replacements" `
  --original "受支持原盘.iso" --iso "当前汉化.iso" --manifest "当前manifest.json" `
  --base-package "重建的材质基包" `
  --catalogue locales/zh-CN/hd-image-regions/catalogue.json `
  --output "新的高清汉化输出目录"
```

可选 `--link-unchanged` 会对未变的基包材质与字库使用本机硬链接以节省磁盘，新建中文 PNG 独立写出。安装与可逆回滚仍使用大包安装器：

```powershell
python -B -X utf8 tools/install_texture_bundle.py --package "高清汉化输出目录" --data-dir "实际PCSX2用户目录" --receipt "新的安装收据目录"
python -B -X utf8 tools/install_texture_bundle.py --rollback --receipt "安装收据目录"
```

安装与回滚不启动模拟器，不改动 INI、PNACH、BIOS 或存档；本地事务产物位于 `build/hd-localization-20261107/`（含 `MODIFIED_FILE/`、`DIFF_FILE.json`、`VERIFICATION.txt` 与可执行 `ROLLBACK.sh`）。

## 离线验证边界

- **Verified offline**：195 个原生修改源绑定、195 份 PNG guide 与原 142 份母稿 + 6 张新清底哈希回读、53 个不同源的母稿/轮廓到原生完整 SHA 重放、最终包逐张回读验证采样格与保护区、195 个默认键独立重算高清字面，以及独立副本安装与回滚验证。
- **待玩家验收**：游戏内实际加载、滤波、混色、全光照状态及 195 张成图的最终美术认可。

## 同尺寸逐图人工检查册

可使用 `tools/build_texture_comparison.py` 生成无需本地服务器的离线并排对比网页（左侧为当前汉化 ISO 原生 TIM2 `NEAREST×4`，右侧为交付高清 PNG，同比例、同 alpha×2 截顶、同灰格底，附固定 UV 字区裁剪页；2026-11-08 导出位于 `build/texture-comparison-20261108/`）：

```powershell
python -B -X utf8 tools/build_texture_comparison.py `
  --iso "当前汉化.iso" --manifest "当前manifest.json" `
  --package "实际高清交付目录" --bindings "材质基包/DIFF_FILE.json" `
  --slots assets/graphics-text-slots.json --locale locales/zh-CN `
  --labels locales/zh-CN/texture-comparison-labels.json `
  --label-font "NotoSansCJKsc-Regular.otf" `
  --output "新的对比册目录" --zip "新的离线对比册.zip"
```

网页支持编号/成员/译文搜索、图字/字库筛选与整图/字区原尺寸查看，文字注释仅绘制在独立页眉以避免污染游戏像素，输出前后会对两侧面板逐字节回读校验。
