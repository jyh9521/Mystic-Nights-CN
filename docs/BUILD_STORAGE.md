# 构建产物与本地存储清理记录

> [!NOTE]
> 所有生成的 ISO、高清纹理、筛查网页与清理归档均保存在被 `.gitignore` 忽略的 `build/` 目录中，绝不提交到 Git 仓库。

## 2026-11-08：当前交付与本地清理

- **原版 ISO**：SHA-256 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`（只读保留）。
- **当前标准测试镜像**：`build/full-text/Mystic-Nights-zh-CN-full-text.iso`，SHA-256 `07729d5461291d94ac85b49e6f9b71b87c1292cc7083570579bc35af33c01c80`。
- 相关实现见 [SAVE_LABEL_COMPATIBILITY.md](SAVE_LABEL_COMPATIBILITY.md)、[SAVE_TEXT_AUDIT.md](SAVE_TEXT_AUDIT.md) 与 [DROP_HD_TEXTURES.md](DROP_HD_TEXTURES.md)（高清功能已移除）。

### 清理与归档摘要

- 经完整文件集、绝对路径、重解析点及删除前 SHA 预检后，清理 27,110 个旧候选、隔离测试、重复母稿导出、旧源码副本、验证镜像与 Python 缓存（逻辑总计 25,602,493,967 字节）。
- 独有研究记录与中间稿逐成员校验后归档为 `build/cleanup-20261108/retired-experiments.zip`（484,026,609 字节，SHA-256 `2426172806a3c01513246755858fb73ca7519a1cc0356ac7ff975ff4aea99fe1`）；可由原盘与 MNP 重建的旧 ISO 不塞入归档。
- 扣除硬链接重复计数与归档体积后，按 NTFS 实际占用净回收约 **12,645,679,868 字节（11.78 GiB）**。
- **保留内容**：原盘、最新测试 ISO（`build/save-label-fix-20261108/MODIFIED_FILE.iso` 为其硬链接）、当前高清成品与材质基包、同尺寸对比网页与 ZIP、锁定字体/依赖、全部真实安装收据与 before 备份链、记忆卡完整备份、可逆差分与格式研究。`pcsx2/`、玩家 profile 配置/补丁/记忆卡/即时存档及实际安装纹理保持原字节。
- 详细清单、命令日志与隔离恢复脚本位于 `build/cleanup-20261108/`（`ROLLBACK.sh <新隔离目录> [--link-duplicates]` 仅恢复到新子目录，不覆盖现用交付）。

---

## 历史存储记录

### 2026-11-06：运行反馈版清理

- 当时标准 ISO SHA-256 为 `820af76e83fdeddf79d067f53b604f0c67c08178bcec0a10afc564c01d2fd89a`（源码 `ea8e4290b79ec3cdfa4888c5a613881e6dd3ce5a` 干净归档重建 1,387 件输出一致）。
- 预检并归档后清理 4,563 件文件（19,031,814,380 字节，含 11 份旧/验证/合成字幕 ISO）；226,214,254 字节技术证据归档至 `build/runtime-feedback-20261106/retired-output-evidence.zip`（SHA-256 `c16edc23a1d4f67b9859cb05949eaea3a468328b615c66193917b6a344005216`），净回收 18,805,600,126 字节。
- 保留原盘、当时最新 ISO、筛查页、锁定字体/依赖、138 音频提取与机器候选、9 张截图、GS 待查证据及安装收据链（`installed-font/`、`installed-artwork/`、`previous-pack/`）；清理合成字幕测试 ISO。

### 2026-11-06：定稿冻结重建与首次大清理

- 按玩家指令冻结当时图文数据，从提交 `324c36471ab801d18082098ebc55d584199e76d5` 干净重建 ISO，SHA-256 为 `d8db7a92b894bc6c20a4e6f5dcf1e9ec08fc066c321fa5d8edb1e8377f4cec0e`（与冻结前一致；385 项测试、两个 JS 套件、1,379 件交付与筛查文件一致）。
- 保留策略：仅留原盘与最新测试 ISO 两份镜像、锁定字体、可选 `xxhash==3.6.0`（复制至 `build/dependencies/hd/`）、`build/feedback-e97f/` 画稿与意见，以及全部外部 PCSX2 安装收据链；`pcsx2/`、BIOS、配置与存档不参与清理（操作前后核对 23 项实际安装文件/INI 哈希）。
- 清除 13,141 个旧输出/验证文件（7,375,899,949 字节），其中 2,628 份技术报告/脚本/历史 MNP 差分压缩归档至 `build/evidence-archive/retired-builds-20261106.zip`（87,328,642 字节，SHA-256 `fdab819b305b7c521279e5590f12ee382d8ccae39df6ee511b220f1524f5d091`），净回收 7,288,571,307 字节，`build/` 自身从约 4.03 GB 降至约 2.04 GB。
- 当次清理成功后，旧命令记录器用同名 `cleanup.json` 覆盖了详细逐文件哈希报告；汇总由保留的原始 stdout 恢复，未补造丢失明细，此后命令日志统一加 `stage-` 前缀与结构化报告分开命名（详见 [PITFALLS.md](PITFALLS.md)）。
