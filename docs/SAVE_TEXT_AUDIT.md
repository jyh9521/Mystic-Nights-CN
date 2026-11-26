# 旧存档与全部房间名复核（2026-11-08）

> [!NOTE]
> **后续处理状态**：审计完成后，玩家明确选择**只清除当前记忆卡中的《诡秘之夜》旧存档与快捷语，保留其他游戏**。工具先在完整卡副本上删除 `BKSCKA-20055MN`，逐字节核对其他游戏的 33 个文件与 9 个目录（含目录项元数据）完全一致并通过文件系统及独立回滚校验后，再替换至现用槽位（第二张卡、`.bak/.bak2`、PCSX2 配置与 ISO 均保持不变，维护收据与完整备份位于 `build/save-reset-20261108/`）。清除后四卡复核为本作有效槽 0、旧快捷语 0、房间错码 0；下文为清除前的只读审计快照。

## 审计输入与卡状态（清除前快照）

只读离线检查输入包括当前汉化 ISO、manifest、主字码表、历史构建元数据，以及当前 PCSX2 profile 下的四个记忆卡文件：

| 文件 | 卡状态 | 本作数据情况 |
|---|---|---|
| `Mcd001.ps2` | 已格式化，目录/FAT 正常 | 1 个有效存档槽、9 个全零空槽 |
| `Mcd001.ps2.bak` | 已格式化，目录/FAT 正常 | 无本作目录 |
| `Mcd001.ps2.bak2` | 已格式化，目录/FAT 正常 | 无本作目录 |
| `Mcd002.ps2` | 全擦除、未格式化 | 无在用文件系统 |

## 审计发现

### 1. 房间名（全部 142 项通过）

- 从当前 ISO 逐项回读全部 **142 个物理 `ALIAS` 字段**，对照结构化译文、原固定槽与当前码本。
- 固定兼容基线的全部房间旧字节均恢复正确读法：修复前同一回放为 **141/142 错显**，修复后为 **0/142**。
- 全部 142 个名称编码加 NUL 后均满足 `SAVEHEADER` 的 32 字节槽容量；配套安装的 8 页 HD 字库文件与原生页哈希键核对一致。
- 有效存档的地名为“数据保管室”：逻辑偏移 `1536080` 位于在用 `SAVEHEADER`，偏移 `8384592` 位于保留闪存备份块（同一有效存档的两份字节，并非两个存档）。

### 2. 持久快捷语（新发现 20 项 `open`）

- **静态与卡内事实（Verified）**：在用目录中的 `MACRO` 文件长 4,800 字节，前 1,600 字节存放 20 条 80 字节固定槽文本。卡内这 20 条全部为原盘主 ELF 默认快捷语的原始 CP949 字节（尽管当前 ISO 中的默认快捷语已译为中文）。
- **显示后果（High-confidence deduction）**：原 ELF DWARF 给出 `_NETWORK_MACRO_DATA` 结构，`ApplyNetMacroData` 会用持久值覆盖默认值，`RenderMacroString` 在 `0x216650` 调用主 `RenderString`。原韩文 CP949 码值经现行中文主图集渲染会产生混杂乱码（例如首条“你好，初次见面。”的旧字节会显示为“辅녕하肯雌. 처麦 病佳角室寒.”）。
- 本次只读审计将这 20 项记为 **Open**（总状态 `findings-present`），随后通过上述清除本作存档数据的方式使新开局直接写入中文默认值，但对其他旧卡的自动编码迁移尚未实现。

## 历史编码族与真实存档区分

从历史构建与归档元数据中整理出 **8 套字码表、6 类持久文本字节**（保留原 manifest 哈希、映射哈希、字段 ID、当时文本与实际编码；未汉化字段使用原 CP949）。其中一类仅出自隔离集成测试夹具，已显式标记为 `controlled-test-fixture`，不作为真实玩家存档依据。更早的原文房名或重排中间版编码族在当前字库下仍有静态差异。

## 可复用工具与构建门禁

| 组件 | 作用 |
|---|---|
| `src/mysticnights/ps2_memory_card.py` | 只读解析 PS2 记忆卡 superblock、双重间接 FAT、在用/删除目录项、非连续文件链与保留备份块（保留 spare 字节，不做 ECC 纠错/介质健康断言） |
| `assets/save-data-layout.json` | 本版本专属目录（`BKSCKA-20055MN`）、400B 头、8,064B 主体、4,800B 宏结构及 9 个原 ELF 锚点 |
| `locales/<locale>/save-text-history.json` | 已提交的历史文本/字节对照表，构建与审计直接读取，不依赖本地历史目录 |
| `tools/collect_save_text_history.py` | 从显式指定的历史 manifest/归档提取 JSON 元数据以重建历史表 |
| `tools/audit_save_labels.py` | 输出卡槽明细、142 房间逐项表、历史编码矩阵、快捷语检查、原生图集预览与机器报告 |
| `save_text_history` 构建门禁 | ISO 发布前校验 **142 房间 + 20 默认快捷语**的旧文本/字节对，防止当前码本与当前 manifest 一起自洽重排旧字（不阻止未来润色译文措辞） |

## 重放审计命令

```powershell
$env:PYTHONPATH = 'build/dependencies/hd;src'
python -X utf8 tools/audit_save_labels.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --card "用户目录/memcards/Mcd001.ps2" --card "用户目录/memcards/Mcd001.ps2.bak" --card "用户目录/memcards/Mcd001.ps2.bak2" --card "用户目录/memcards/Mcd002.ps2" --hd-package build/full-text/hd-font --profile "用户目录" --previews --fail-on-any-issues --output build/save-text-audit
```

在清除前的旧卡输入下，`--fail-on-any-issues` 因 20 条旧快捷语返回退出码 `1`，`--fail-on-room-issues` 仅守卫房间/存档地名则返回 `0`（两者报告均保留全部 20 条发现）。本地完整 HTML 与 JSON 报告位于 `build/save-compat-audit-20261108/MODIFIED_FILE/`。
