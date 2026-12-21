# 汉化基准 2.1 迁移记录

- **迁移日期**：2026-11-17
- **仓库与分支**：`Mystic-Nights-CN`（`master`）
- **迁移前提交**：`270d82213e3f90522a89af12916f4bc515b2e03e`

## 迁移范围与原则

本项目原有 `BUILDING`、`TRANSLATING`、`TECHNICAL`、`LICENSING`、`FILE_FORMATS`、`PITFALLS`、`KNOWN_ISSUES` 七份工程与项目记录，且旧 `.gitignore` 曾排除了 `AGENTS.md` 与 `docs/LOCALIZATION_STANDARD.md`。本轮升级将共享规范与任务入口纳入 Git 管理，同时保持原版镜像、构建产物与私有数据的忽略边界不变。

> [!NOTE]
> 本次仅为面向后续维护的文档规范迁移，不产生新汉化版本或游戏补丁。既有译文、数据结构、代码、测试、构建配置、发布附件、许可及已记录的玩家反馈均保持原样；当前状态仍以 [STATUS.md](STATUS.md) 与 [README.md](../README.md) 为准。

## 单一事实来源对照

| 主题 | 现行入口 |
|---|---|
| 通用工程、输入身份、多语言分层 | [LOCALIZATION_STANDARD.md](LOCALIZATION_STANDARD.md) |
| 验收、覆盖率与完成声明 | [ACCEPTANCE.md](ACCEPTANCE.md) |
| 数据语义与翻译工作流 | [DATA_CONTRACT.md](DATA_CONTRACT.md)、[TRANSLATION_STANDARD.md](TRANSLATION_STANDARD.md) |
| 项目术语、真实数据入口与编辑方式 | [TRANSLATING.md](../TRANSLATING.md) |
| 简体中文标点与风格 | [locales/zh-CN/STYLE.md](../locales/zh-CN/STYLE.md) |
| 构建规范 / 实际命令 | [BUILD_STANDARD.md](BUILD_STANDARD.md) / [BUILDING.md](../BUILDING.md) |
| 安装、升级与恢复要求 | [INSTALLATION_STANDARD.md](INSTALLATION_STANDARD.md) |
| 字体、图像与媒体 | [ASSET_LOCALIZATION.md](ASSET_LOCALIZATION.md) |
| 研究记录要求 / 已有技术事实 | [RESEARCH_STANDARD.md](RESEARCH_STANDARD.md) / [TECHNICAL.md](../TECHNICAL.md)、[FILE_FORMATS.md](FILE_FORMATS.md)、[PITFALLS.md](PITFALLS.md) |
| 问题状态规范 / 真实问题 | [ISSUE_STANDARD.md](ISSUE_STANDARD.md) / [KNOWN_ISSUES.md](KNOWN_ISSUES.md) |
| README 写作、命令与链接验收 | [README_STANDARD.md](README_STANDARD.md) |
| 组件清单规范 / 真实许可与署名 | [LICENSING_STANDARD.md](LICENSING_STANDARD.md) / [LICENSING.md](../LICENSING.md) |

迁移过程中不覆盖既有技术历史，不用模板占位符替换真实参数，也不强制改造现有数据格式或 locale 名称。新增标准字段通过项目适配器映射；项目专属约束与已批准例外继续生效。

## 中文句号规则与旧检查器差异

- **现行规则**：后续文本编辑按 [locales/zh-CN/STYLE.md](../locales/zh-CN/STYLE.md) 的逻辑句与内容角色判断；旧文档中“无其他标点”“多句整段豁免”“按排版行切句”等表述不再作为现行规范。
- **旧实现与适配状态**：2026-11-17 迁移时 `src/mysticnights/typography.py` 与 `tests/test_typography.py` 仍执行旧规则。**2026-12-04 后续已完成 2.1 适配**：`typography.py`、`tests/test_typography.py`、`locales/zh-CN/config.json` 与 `locales/zh-CN/` 角色标注及非叙事句号修订均已落地并通过离线验证与可逆构建回滚校验（未执行游戏内实机验收）。
- **文档与译文分离**：`README.md` 及项目说明的解释性正文不受游戏文本句号规则约束，但引用的游戏译文示例仍须遵守（错误/修改前示例应明确标明）。

## 本轮验证边界

本轮仅验证文档迁移本身（链接有效性、规则冲突梳理、非文档与正式许可文件未改动、隔离差分可恢复）。规范中的 G0–G4 为后续相关改动或发布的验收门槛，本轮未运行游戏测试、安装器或资源重建。共享基准中的参考校验器、示例 catalog 与 synthetic 测试未安装到本仓库，切勿当作现成 CLI 直接调用。

## 基准 2.1 源文档指纹

下表记录本轮迁移读取的汉化基准 2.1 源文档 SHA-256（共享规则按职责迁入，未复制模板占位符或替换正式许可）：

| 基准源文件 | SHA-256 |
|---|---|
| `AGENTS.md` | `df23644a0e05a03cf75637fd18bf10c0f40cabf04e20b2ca0e6fcaa99e0378ac` |
| `BUILDING.md` | `1275df2ec0f6ffeb6cea61daa80fe029936e506215817a2c4b5c49d54761d394` |
| `TRANSLATING.md` | `238a1499b008465a38508ef204a05c451741c3b3288e981e04a79b81eea254fa` |
| `TECHNICAL.md` | `115ff100e97c0a9280cd0beb369050c1c82624e11c2ef63e7d6fdd7a30c8b1b6` |
| `LICENSING.md` | `3baa7ac2a9d51fb0c0db7b6b09c63eeb1c860adfd9cc853948a2c8411e272aef` |
| `locales/zh-CN/STYLE.md` | `aaaf61479b726b38e2fbb8f03b1f44b236e34c1804f101bf75951b2c1eb12ca6` |
| `docs/LOCALIZATION_STANDARD.md` | `e9364c20605fc72191265e9d23e2bc13762a2847277ebc65b86dba30b5cf44e7` |
| `docs/ACCEPTANCE.md` | `68d1e7da63be7074b34ad4b4d7dd8f5c5aa9ea43f0c55be4e5beaca9da0b524b` |
| `docs/DATA_CONTRACT.md` | `f24ed1579c346330e0a6e16bfc41273bfd15801e94322de0df2b1a515d48c339` |
| `docs/INSTALLATION_STANDARD.md` | `90299ea6f0d89ce792b6c224ef8c2a1ffcab699c0d3da293f05a0a6cf20b02e5` |
| `docs/ASSET_LOCALIZATION.md` | `bb37be474398f8ac6f41370d745ced4167902d7700c867bcfc1dcd864b080138` |
| `docs/README_STANDARD.md` | `13f08811aa5148dc8c419af9c8932eeadbf005d1b71e108b9a32a7793f8aa63d` |
| `docs/FILE_FORMATS.md` | `44ee525a41821f6a523a983c90bf44026336265ac4983b7d5c822ace08ec705c` |
| `docs/PITFALLS.md` | `3b995fa73cc2d1705b4b535c6c2fbf8c8db06a6a8a58ea4164cb54edd06773ae` |
| `docs/KNOWN_ISSUES.md` | `abc45e1b86946e3680c48757f958e16d7c835463e9d4ab6a764de88a31a6435b` |
| `docs/MIGRATION.md` | `1009093f2399edb417896a3b0b2c361289bad7f1e99f7567497c52f2040bfadd` |
