# 旧存档与全部房间名复核（2026-11-08）

## 随后按玩家选择清除本作旧数据

玩家明确选择“只清除《诡秘之夜》的旧存档和快捷语，保留其他游戏”。已先在完整卡副本上删除 `BKSCKA-20055MN`，核对其他游戏的 33 个文件和 9 个目录的内容、目录项元数据均逐字节一致，验证文件系统与独立副本回滚后，替换到原槽位使用的卡文件。第二张卡、原有 `.bak/.bak2`、PCSX2 设置和 ISO 保持。维护收据与恢复备份在 `build/save-reset-20261108/`。

清除后当前四卡复核为本作有效槽 0、旧快捷语发现 0、房间回放错码 0。下文“一份有效旧存档＋二十条旧快捷语”是清除前的审计快照。此次通过清除本作持久数据让新开局使用新默认值，旧编码的自动读取兼容仍未实现。

## 实际输入与结论

本次为只读离线检查。输入包括当前安装的汉化 ISO、对应 manifest、主字码表、历史构建元数据，以及当前 PCSX2 profile 下的四个卡文件：

| 文件 | 状态 | 本作结果 |
|---|---|---|
| `Mcd001.ps2` | 已格式化，目录/FAT 正常 | 一个有效槽、九个全零空槽 |
| `Mcd001.ps2.bak` | 已格式化，目录/FAT 正常 | 无本作目录 |
| `Mcd001.ps2.bak2` | 已格式化，目录/FAT 正常 | 无本作目录 |
| `Mcd002.ps2` | 全擦除、未格式化 | 无在用文件系统 |

原卡、ISO、配置、状态存档与安装纹理均保持原样；结果未冒充游戏内读取/联网验收。

### 房间名：完整覆盖当前目录

- 全部 **142 个物理 ALIAS 字段**逐项从实际 ISO 回读，与结构化译文、原固定槽和本次映射对照。
- 固定兼容基线的全部房间旧字节在当前字库中均恢复正确读法；修复前同一回放为 **141/142 错显**，修复后为 **0/142**。
- 每个名称均检查编码后加 NUL 可放入 `SAVEHEADER` 的 32 字节槽，另核对实际安装的八页 HD 字库文件与原生页 hash 键。
- 实际有效存档的地名为“数据保管室”。逻辑偏移 1536080 属在用 `SAVEHEADER`；偏移 8384592 属保留闪存备份块。这是一个有效存档的两份字节出现，不是两份有效存档。

### 新发现：二十条持久快捷语仍有问题

**Verified**：在用目录的 `MACRO` 文件为 4800 字节，前 1600 字节保存二十条 80 字节固定槽文本。二十条均精确匹配本盘主 ELF 默认快捷语的原文，当前结构化译文中已有对应中文；卡内仍保存原 CP949 值。

**Verified static path / High-confidence display consequence**：原 DWARF 给出 `_NETWORK_MACRO_DATA` 字段，`ApplyNetMacroData` 复制持久值，`RenderMacroString` 在 `0x216650` 调用主 `RenderString`。原始韩文码值与当前中文别名字码复用，产生混杂字形。例如第一条源语句对应中文“你好，初次见面。”，旧字节按当前主图集解释为“辅녕하肯雌. 처麦 病佳角室寒.”。这与字段已译而持久值仍为旧编码是两层问题。

本次将二十项明确记为 **Open**，报告的总状态为 `findings-present`。卡内迁移/读取兼容修复未在本次只读检查中实施。默认词条翻译正确、房间检查通过，均不替代这二十项的修复和真实运行复查。

## 历史版本与真实存档的区别

从已有构建及归档 metadata 整理出 **8 套字码表、6 类持久文本字节**。每项保留原 manifest 哈希、完整映射哈希、原字段 ID、当时文本和实际编码；相同码表但不同翻译选择也分别处理。未被旧版汉化的字段使用原 CP949，而不是用新译文倒推一个从未交付的“旧存档”。

其中一类仅来自隔离集成夹具，已标 `controlled-test-fixture`；该类不作为曾存在玩家存档的证明。更早原文房间标签、重排中间版等编码族在当前字库下仍有静态显示差异，逐族数量见本地报告。目前四个卡文件只找到前述一个本作有效存档，未据有限输入宣称全部历史版本都兼容。

## 可重用工具与门禁

- `src/mysticnights/ps2_memory_card.py`：只读 superblock、双重间接 FAT、在用/删除目录项、非连续文件链和保留备份区；spare 字节作为输入保留，没有 ECC 纠错/介质健康结论。
- `assets/save-data-layout.json`：本游戏版本专属的目录、400 字节头、8064 字节主体、4800 字节宏结构及九个源锚点；技术结构与目标语言分离。
- `locales/<locale>/save-text-history.json`：独立历史文本/字节表。正常构建及审计直接读取已提交表，历史本地目录不是构建依赖。
- `tools/collect_save_text_history.py`：从显式给定的历史 manifest/归档重建表，仅取 JSON metadata，保留 provenance。
- `tools/audit_save_labels.py`：输出实际卡槽、原生房间逐项表、历史编码矩阵、快捷语、原生图集预览和机器报告。
- `save_text_history` 构建门禁：在 ISO 发布前校验完整字段闭包和 **142 房间＋20 默认快捷语**的旧文本/字节对；阻止当前码本与当前 manifest 一起自洽地重排旧字。原分配保持，旧译文措辞可被新版本重新翻译，旧字节仍保留当时的可读含义。

门禁的快捷语基准是已汉化后的默认字节。它不会把当前卡内的原文快捷语自动转换为中文，也不会对未知或自定义文本猜编码。

## 重放

```powershell
$env:PYTHONPATH = 'build/dependencies/hd;src'
python -X utf8 tools/audit_save_labels.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --card "用户目录/memcards/Mcd001.ps2" --card "用户目录/memcards/Mcd001.ps2.bak" --card "用户目录/memcards/Mcd001.ps2.bak2" --card "用户目录/memcards/Mcd002.ps2" --hd-package build/full-text/hd-font --profile "用户目录" --previews --fail-on-any-issues --output build/save-text-audit
```

当前输入下 `--fail-on-any-issues` 会因二十条快捷语返回 1；`--fail-on-room-issues` 只守卫房间/存档地名，当前返回 0。两者的报告都保留完整的二十条发现。

本地全量结果在 `build/save-compat-audit-20261108/MODIFIED_FILE/index.html`，机器记录为同目录 `audit.json`。基线、当前、独立回滚副本分别复核；`VERIFICATION.txt` 记录逐字命令、输入身份、输出和退出码。真实构建发布前预检还验证了新增门禁通过、82 个重建资源与现用 ISO 逐字节一致，未发布另一份 ISO。
