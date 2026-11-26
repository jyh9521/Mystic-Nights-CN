# 外部高清包的韩版汉化适配（材质基包）

> [!NOTE]
> **历史兼容基线说明**：本文记录 2026-11-07 针对外部高清包 `20055_HD_Textures` 建立的源绑定筛选与兼容基包流程（保留 7,754 外部材质 + 23 张既有高清 PNG，其余 180 张汉化图字退回原生）。随后按玩家要求升级为 **195 源全量同稿高清汉化**，详见 [HD_LOCALIZATION.md](HD_LOCALIZATION.md)。本文的 `port_texture_pack.py` 仍是构建筛选后材质基包的前置步骤。

## 设计原则与基包构成

高清开关不应造成两套不一致的美术或让外部英文/韩文覆盖当前中文成稿。兼容基包的分类结果如下：

- **7,754 张外部未改材质（DDS 逐字节保留）**：已绑定原盘未修改来源，保留 4×、DXT5、原始 PS2 alpha 与各捕获 CLUT 键。
- **23 张既有自创高清 PNG**：15 张既有高清图字 + 8 页高清主字库，由当前汉化 ISO 与已提交配方重建。
- **退役 1,453 个外部 DDS**（不修改原输入目录）：
  - 1,181 个图字/字库捕获变体（含 8 页字体全部变体，即便原生仅改 6 页也由汉化高清字库统一接管）；
  - 218 个原图保留（2 张）及模糊微字/标识（32 张）变体；
  - 6 个经视觉复查发现网格/竖栅/亮纹被 AI 重构变形的材质键（`ST0501_014`、`G400`、`ST0701_01`、`ST0501_012`、`ST0502_016`、`ST0303_002`，锁定于 `assets/external-hd-material-review.json`）；
  - 48 个无原盘来源绑定的键（其中 6 张含英文警告/控制器/选项界面，后续在同稿高清流程中显式映射为 donor，其余 42 张不盲装）。

最终筛选基包共 **7,777 个替换文件**（7,754 DDS + 23 PNG）。

## 输入身份与静态映射（2026-11-07）

- **外部输入**：本地 `20055_HD_Textures/SCKA-20055/replacements`，共 `9,207` 个单层 DXT5 DDS（`7,381,531,520` 字节，均为原生 4× 尺寸），作者与发布版本未判定。
- **绑定镜像**：原盘 SHA-256 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`；当时字幕版汉化 ISO SHA-256 `a86d77a444740520536e1121f82c2533ea91bc11c66887d29e1b26dadf51d9e9`。
- **静态映射结果（Verified）**：
  - 重新解析全盘 1,140 唯一 TIM2 / 2,634 物理引用（按成员名+偏移+尺寸，避免同名混用）。
  - 9,151 个 DDS 命中已知 `PSMT8` 源；8 个无 CLUT 文件精确命中未改 `PSMCT32` 血迹、弹壳与按键图标（8×8 块逻辑行序，word 索引 `(x&1)|((x&6)<<1)|((y&1)<<1)|((y&6)<<3)`）。
  - 195 张图字中 150 张精确 CLUT 键命中，161 张至少同像素哈希（涉及 1,173 个 DDS）。
  - 4 组旧像素哈希在汉化后分裂（`ST0101_046`/`ST0102_046`、`ST0402_007`/`G293`、`ST0601_006` 与 `ST0601_023` 各两种调色），不可简单按旧哈希一对一改名。

PCSX2 替换键逻辑参照固定版本 [v2.9.155 `GSTextureReplacements.cpp`](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/Renderers/HW/GSTextureReplacements.cpp) 与 [`.h`](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/GS/Renderers/HW/GSTextureReplacements.h) 独立实现。

## 重建基包

在仓库根目录执行（先重建同一汉化 ISO 及对应的 `hd-font`、`hd-artwork` 包）：

```powershell
$env:PYTHONPATH=(Resolve-Path build/dependencies/hd).Path
python -B -X utf8 tools/port_texture_pack.py `
  --source "外部包/SCKA-20055/replacements" `
  --original "受支持的原盘.iso" `
  --iso "当前汉化.iso" --manifest "当前manifest.json" `
  --authored-package "重新构建的hd-font目录" `
  --authored-package "重新构建的hd-artwork目录" `
  --material-review assets/external-hd-material-review.json `
  --output "新的输出目录"
```

- `assets/external-hd-material-review.json` 锁定了原盘与这 9,207 个外部文件的完整清单哈希；换用其他版本高清包须重新审查并提供新的 `--material-review`。
- 输出包含 `texture-port-manifest.json`、`DIFF_FILE.json`（全量 9,207 项退役与映射清单，非 ISO 补丁）及 `SCKA-20055/replacements/`。1,140 源绑定按 16-RES LRU 读取，大包安装采用 1 MiB 流式复制。

## 大包安装与事务回滚

```powershell
python -B -X utf8 tools/install_texture_bundle.py `
  --package "兼容包输出目录" --data-dir "实际PCSX2用户目录" --receipt "新的安装收据目录"
python -B -X utf8 tools/install_texture_bundle.py --rollback --receipt "安装收据目录"
```

安装器读取 `inis/PCSX2.ini` 的 `Folders.Textures`，预检全部目标、跨 DDS/PNG 同键冲突与重解析点，记录完整 before/after 哈希与逐字节备份。若中断于 `prepared` / `rolling-back` 状态且磁盘仅存 before/after 两态，可重新执行撤销；若检测到第三方修改形成第三态则整批中止，不覆盖玩家编辑。（在撤销验收前请保留构建包以备正向恢复。）本地完整验证记录位于 `build/hd-port-20261107/`。
