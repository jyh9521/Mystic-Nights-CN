# 外部高清贴图上的同稿汉化

## 交付定义

本流程直接制作高清中文图字，而不是让含文字的贴图退回原生分辨率。2026-11-07 用户明确纠正了旧兼容方案：高清包也要汉化，译文、字体、美术、位置必须跟当前汉化一致。旧的15张高清＋180张原生方案仅保留为历史基线，见 [EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md)。

当前支持原盘仍由 `assets/game-version.json` 锁定；实际构建同时校验当前汉化 ISO 和 manifest。普通重建不调用图像生成服务，也不读取 `.codex/generated_images`、历史压缩包或私有母稿目录。

### 数据与技术分离

- `locales/zh-CN/hd-image-regions/catalogue.json`：195 个已汉化 TIM2 源的闭包、原生配方与高清细节配方的完整 hash。
- `regions/*.json.gz`：固定gzip封装的结构化JSON，包含仅编辑区域的 RGBA RLE、现有中文字段、母稿身份、注册方法、原生证明及6张异版英文UI的显式 donor。不是完整原游戏图集；gzip头mtime固定为0，解压长度与外层hash均受绑定。
- `src/mysticnights/hd_image_localization.py`：语言中立的区域合成、4×采样约束、RLE与回读。
- `src/mysticnights/hd_palette_variants.py`：完整256色运行调色板的精确恢复与旧索引共享组的分裂。
- `tools/build_hd_localization.py`：读取用户原盘、当前汉化盘和用户高清包，生成实际可安装 PNG。

## 同稿与保护约束

高清字面来自当前汉化已有的选定高分母稿／真实 alpha 字稿，或当前原生实际使用的同一轮廓字体、字号、锚点配方。不会给衬线、手绘、发光、血迹牌统一换一种字体。历史母稿发生过后续排版修订时，当前原生汉化是低频几何与颜色的最终真值；版本家族不得跨用后来改过的母版。

每个编辑原生像素对应一个4×4高清单元，合成器保留母稿中的高频细节，同时把16个原始 RGBA 值的整数和严格约束为当前汉化原生值的16倍。独立回读逐单元验算，不以近似相似度或最近邻放大通过。编辑区域外的高清 DDS 解码像素逐字节保持。这个约束证明原生 BOX 采样格一致，**不证明所有双线性、mipmap、混色和实际游戏画面完全相同**。

完整恢复捕获键中的 CLUT，保留动态 alpha，包括大于128的 TA1。34个没有直接捕获旧索引图的源也实际绘制高清中文字稿；其中6个英文UI另外显式绑定已目视对应的高清底图，其他源沿用原始背景且字面仍为高分稿，不计为“原生文字回退”。

6张英文界面是WARNING、U335–U339。5张控制器／选项图具有唯一完整CLUT命中及对应硬件／线条布局；WARNING仅具有人工检查的CG与文字布局对应，不伪称CLUT精确命中或已观察运行时捕获。所有 donor 锁定输入DDS完整SHA。较宽的英文旧字床单独扩展擦除区域，中文位置与字形槽不移动；清底由内置imagegen单独制作，选定像素已冻结进区域配方。

## 完整调色板与替换键

实包的1,173张文字DDS得到精确完整调色板匹配，汉化后分裂为1,179个捕获键输出。4组共享原索引在汉化后分成不同新索引，不能简单给文件改名。完整CLUT恢复还覆盖了原图未使用、中文新索引使用的颜色。

CLUT16接受条件是1024字节完整RGBA的实包hash命中；TA0=0、AEM=false、TA1=0..255是搜索到的候选配置，不是GS寄存器观测。有些状态在本调色板上等价，不宣称唯一运行时TEXA。未捕获源的默认键显式标记为未观测。

## 重建

先依 [BUILDING.md](../BUILDING.md) 重建同一汉化 ISO、高清字体和已有高清图字，再依 [EXTERNAL_HD_PORT.md](EXTERNAL_HD_PORT.md) 构建筛选后的材质基包。该基包是可重建的输入，不要求本机已有历史目录。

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

可选 `--link-unchanged` 仅把不可变的基包材质／字库在本机硬链接到新包，实际新中文字PNG独立生成。安装器遇到与目标身份相同的文件不备份、不重写；覆盖的中文PNG仍逐字节备份。区域配方逐源重新打开和校验，不同时保留整个locale的RLE列表；单项解压上限64MiB，并检查声明的精确长度。

安装入口与回滚仍为：

```powershell
python -B -X utf8 tools/install_texture_bundle.py --package "高清汉化输出目录" --data-dir "实际PCSX2用户目录" --receipt "新的安装收据目录"
python -B -X utf8 tools/install_texture_bundle.py --rollback --receipt "安装收据目录"
```

不启动游戏，不改INI、PNACH、BIOS或存档。全部源图、当前ISO、外部高清输入保留。真实安装保持新包；独立副本安装后反向恢复旧包，撤销状态与文件树应完全一致。

## 证据等级

**Verified**：195个当前原生修改源绑定；195 PNG guide与原142母稿hash回读，6张新清底另锁定hash；53个不同源另有母稿／轮廓到当前原生完整SHA重放；剩余142源不是已新增完整注册重放的项目。最终包逐张回读验证原生采样格与保护区，195个默认键另独立重算高清字面。源DDS和两盘全hash、实际安装闭包、受保护profile与独立回滚另行核验。

**未验收**：历史高分稿引导的全部细节并非自动等价于美术批准。联系表是实际文件离线对照，不是游戏截图；没有启动游戏。全流程加载、实际滤波/混色、全部光照状态与玩家对“完全同风格”的最终认可仍分开记录。不能以自动测试替代这项认可。

本地事务路径为 `build/hd-localization-20261107/`；四项交付为 `MODIFIED_FILE/`、`DIFF_FILE.json`、`VERIFICATION.txt`、可执行 `ROLLBACK.sh`。原样命令、输入、literal输出、退出码及恢复状态以实际验证记录为准。

## 同尺寸逐图人工检查

`tools/build_texture_comparison.py`从当前汉化ISO读取真实TIM2，从实际交付包读取PNG，导出195张设计图及8页字库的并排册。左侧只做NEAREST×4，右侧不重采样；非正方形图集保持原比例，整幅UV不移动。两侧以同一alpha×2截顶和同一灰格显示，离线预览不冒充游戏截图。每张整图另附固定UV裁剪的字区页，不按笔画包围盒分别居中，也不为“看起来一致”自动对齐。所有源payload/PNG及输出两侧面板逐字节回读检查。

```powershell
python -B -X utf8 tools/build_texture_comparison.py `
  --iso "当前汉化.iso" --manifest "当前manifest.json" `
  --package "实际高清交付目录" --bindings "材质基包/DIFF_FILE.json" `
  --slots assets/graphics-text-slots.json --locale locales/zh-CN `
  --labels locales/zh-CN/texture-comparison-labels.json `
  --label-font "NotoSansCJKsc-Regular.otf" `
  --output "新的对比册目录" --zip "新的离线对比册.zip"
```

HTML无需服务器，提供编号/成员/译文搜索、图字/字库筛选、整图/字区原尺寸链接。每源采用默认完整调色板键；重复调色变体不计成新的字稿设计。对比册不自动标注“通过”，字体、美术与位置由玩家逐项判断。注释字体仅绘制在独立页眉，不参与游戏贴图排字。2026-11-08导出位于`build/texture-comparison-20261108/`。
