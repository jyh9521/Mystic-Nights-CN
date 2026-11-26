# Mystic-Nights-CN 维护入口

本仓库按可复用、多语言本地化工程维护。动手前请先读 [README.md](README.md) 和 [规范迁移记录](docs/MIGRATION.md)，确认当前版本、事实来源与本次任务边界。

## 按任务查阅文档

| 任务类型 | 必读文档 |
|---|---|
| 工程架构 / 新语言 / 输入身份 | [工程主规范](docs/LOCALIZATION_STANDARD.md) |
| 翻译 / 回填 / 校对 | [项目翻译说明](TRANSLATING.md)、[翻译工作流](docs/TRANSLATION_STANDARD.md)、[数据合同](docs/DATA_CONTRACT.md)、[简体中文风格](locales/zh-CN/STYLE.md) |
| 字体 / 图片 / 字幕 | [资源本地化规范](docs/ASSET_LOCALIZATION.md) 及对应的项目专题文档 |
| 格式 / 补丁 / 运行时 | [技术说明](TECHNICAL.md)、[文件格式](docs/FILE_FORMATS.md)、[研究记录规范](docs/RESEARCH_STANDARD.md)、[技术陷阱](docs/PITFALLS.md) |
| 构建 / 安装 / 恢复 | [实际构建步骤](BUILDING.md)、[构建规范](docs/BUILD_STANDARD.md)、[安装与恢复规范](docs/INSTALLATION_STANDARD.md) |
| 验收 / 发布 / 问题修复 | [验收标准](docs/ACCEPTANCE.md)、[问题生命周期](docs/ISSUE_STANDARD.md)、[已知问题](docs/KNOWN_ISSUES.md)、[来源与许可](LICENSING.md) |
| README / 文档维护 | [README 写作规范](docs/README_STANDARD.md) 及受影响文档的事实来源 |

## 执行与交付原则

1. **先核对现状**：确认当前检出状态、未提交改动、实际输入与既有工具；按需切入相关模块，避免重复历史工作。
2. **保护原件与基线**：原盘与可运行基线只读保留；先用可复现的小范围验证确认方案，再修改独立副本。
3. **关注点分离**：通用工具、游戏适配层与 `locales/<locale>/` 数据保持分离；保留稳定 ID、源绑定、未知字段及既有术语。
4. **如实验证与记录**：运行相关检查并保留命令、输入、实际输出、退出码、候选身份与隔离恢复证据；离线校验通过不等同于游戏内实测验收。
5. **文档同步更新**：维护单一事实来源，改动完成后清晰说明验证层级、改动范围、遗留问题与恢复路径。

> [!IMPORTANT]
> 项目专属约束与已批准例外优先于通用默认规则；若有冲突须显式记录，不得以旧阶段规则静默覆盖现行中文风格。规范迁移本身不改变已发布内容、许可或历史验收状态。启动游戏、安装、打包或发布仅在明确要求时执行；提交前务必核对文件清单，完整原版镜像、存档、私有构建输入及缓存一律留在本地。
