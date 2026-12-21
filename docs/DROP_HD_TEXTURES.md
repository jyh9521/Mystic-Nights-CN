# 移除高清贴图（2026-12-21）

## 决定

按维护者 2026-12-21 的决定，本项目不再提供 PCSX2 高清字库与高清贴图替换包，只维护原生分辨率汉化。全部汉化以韩版原盘 **SCKA-20055** 为唯一游戏输入（身份见 `assets/game-version.json`），另外只使用按哈希锁定的开源字体（`assets/font-source.json`）。

## 原因

- 195 源全量高清汉化依赖外部 `20055_HD_Textures` 包作底图。该包解压后约 7.4 GB，作者与再分发许可均未判定，测试者需要另行下载，分发成本远高于汉化本身。
- 高清工具链、配方数据与测试占仓库已跟踪内容约 59 MB（总计约 73 MB），每次改图都要同步维护原生与高清两份成品，而原生汉化在游戏中已完整可读。
- 本作较冷门，维护者判断原生分辨率足以满足玩家需要。

## 移除范围

| 类别 | 内容 |
|---|---|
| 代码 | `src/mysticnights/hd_*.py`、`src/mysticnights/texture_*.py` |
| 工具 | `tools/build_hd_*`、`tools/*hd_artwork_guides.py`、`tools/verify_hd_localization.py`、`tools/*texture*.py` |
| 数据 | `locales/zh-CN/hd-artwork.json`、`locales/zh-CN/hd-image-regions/`、`locales/zh-CN/texture-comparison-labels.json`、`assets/external-hd-material-review.json` |
| 依赖 | `requirements-hd.txt`（`xxhash`、`numpy`） |
| 测试 | `tests/test_hd_*.py`、`tests/test_texture_*.py`（共 125 项） |
| 文档 | `HD_LOCALIZATION.md`、`HD_TEXTURES.md`、`HD_FONT_SAMPLING.md`、`HD_PALETTE_PROFILES.md`、`EXTERNAL_HD_PORT.md` |

`tools/audit_save_labels.py` 去掉了可选的 `--hd-package` / `--profile` 已安装高清字库核对，其余存档审计不变。

## 不受影响的部分

- 原生 ISO 构建、正文、图片重绘、字库、宽屏补丁、金手指与过场字幕。从同一原盘重建的 ISO 与移除前逐字节一致（见下文验证）。
- `assets/`、`docs/IMAGE_FEEDBACK_*.md`、`docs/VERIFICATION.md` 等历史记录中提到高清包的段落保留原文，只作为当时状态的记录，不代表现行功能。

## 已安装高清包的玩家

移除后新版本不再生成高清 PNG。之前装过本项目高清字库或高清图字的玩家，请删除 PCSX2 `textures/SCKA-20055/replacements/` 中对应的 PNG，或在 PCSX2 中关闭“加载纹理”。旧高清字库按旧字码生成，与之后修改过字库的 ISO 搭配会显示错字。

## 恢复方式

被移除的代码、数据与文档完整保留在 Git 历史中，最后包含高清功能的提交为 `c82d702`。如需恢复，从该提交检出对应路径即可，例如：

```powershell
git checkout c82d702 -- src/mysticnights/hd_font.py tools/build_hd_font.py docs/HD_TEXTURES.md
```

## 验证

- 移除后剩余 425 项单元测试全部通过（移除前为 550 项，差额为上表的 125 项高清测试）。
- 从韩文原盘按 [BUILDING.md](../BUILDING.md) 的标准流程重新构建，修改版校验、图片状态校验、运行补丁校验与补丁正反向还原均通过，生成的 ISO SHA-256 与移除前（`55265b70ea37166d762d161a5028bb6cbcfda7c4a11522b93f4dd1bf74e1099f`）一致。
- 以上均为离线验证，未在游戏内实机测试。
