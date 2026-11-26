# 2026-11-06：过场原声听审回填

## 听审与修订结论

玩家听审后确认 6 条原候选译文并指定 3 处修订；C012 称呼由项目结合上下文消歧为“简！”（详见 [C012_REFERENCE.md](C012_REFERENCE.md)，`source_transcript` 与 `user_heard` 原样保留 `신!`）。

修订的四条字幕：

| 场景 / VOICE | 起始 FRAME | 译文 | 结束 FRAME（不含） |
|---|---:|---|---:|
| `C005 / 001_002` | `980` | 这里是……呃啊…… | `1325` |
| `C012 / 007_001` | `380` | 简！ | `524` |
| `C021 / 016_001` | `335` | 呃啊 | `410` |
| `C027 / 021_003` | `1405` | 啊！ | `1472` |

其余保留的六条区间：`C005/001_001` `[720, 864)`、`001_003` `[1405, 1563)`；`C008/003_001` `[960, 1105)`；`C021/016_002` `[410, 536)`；`C027/021_001` `[210, 270)`、`021_002` `[270, 416)`。每条均绑定原 VOICE 节点、源 VAG/WAV 与原相机身份。

## 时间轴推算与待验收边界

- **静态同步链（Verified offline）**：`InitGraph`（`0x1276C8..0x1276D8`）向 `SetGsCrt` 传入 `interlace=1, mode=2, ffmd=1`；`Flip` 经 `0x127638 → 0x101198 → 0x103EF0` 等待 `INTC_STAT` 的 `VBLANK_S`；每次过场循环执行一次 `Update`/`Render`/`Flip`，`Update` 在 `0x139234..0x139248` 将 `FRAME` 加一。
- **推算结束帧（High-confidence deduction）**：按 NTSC 名义帧率 `60000/1001` fps 以精确分数换算解码 PCM 时长：

```text
min(start + ceil(PCM_samples * 60000 / (sample_rate * 1001)),
    next_voice_frame, next_OUT_fade_frame, camera_frames - 1)
```

十条字幕互不重叠（其中四处由下一 VOICE 或 OUT 淡出裁界）。由于结束帧尚未在实机画面核对，`timing_review.runtime_sync_verified = false`，需玩家实机确认音画同步。本地完整分数复算见 `build/subtitle-listening-20261106/timing/`。

## C005 固定槽容量与零 POSITION 省略守卫

十条字幕编译时，C005 完整候选达 953 字节，超出原 `C005.SCR` 的 890 字节容量。为避免截断台词或移动 LBA，核查了原 `ReadCutsceneSound`：

- **Verified offline**：`ReadCutsceneSound` 遇到 `POSITION`（token `0x151`）时直接跳转至下一个 `GetToken`，无任何内存写入；`SOUND_COUNT` 按 8 字节分配的记录仅含 `code/type/argument`，无坐标字段，BGM/VOICE 播放亦不读取坐标。
- **严格守卫（`inspect_sound_position_elision`）**：校验完整原 ELF 大小、SHA-256 及 7 处字节锚点（`0x13C128`、`0x13C198`、`0x24D808`、`0x13ADB0`、`0x13AEC8`、`0x13BB20`、`0x138DF0`，期望字节见 `SOUND_POSITION_ANCHORS`）。
- **精确适用范围**：仅在容量不足时、针对 `SOUND` 块中明确唯一的 `BGM`/`VOICE` 类型，省略逐字为 `POSITION 0 0 0` 的行。C005 共省略 4 行（每行 16 字节）：`953 - 64 = 889`，末补 1 空格至 890 字节；其余场景不删任何原命令。独立回读先还原省略行，再逐项校验所有原命令与参数完全一致（`original_tokens_retained = false`，`original_semantics_retained = true`）。

## 交付范围与离线构建验证

正式字幕目录位于 `locales/zh-CN/subtitles.json`（审查与原始意见见 `locales/zh-CN/subtitle-listening-review.json`）。本版覆盖 **5 个场景、10 条明确 VOICE**，其余 42 个空场景保持 `all_speech_transcribed = false`；普通无参数构建仍不启用字幕，需显式传 `--subtitle-catalog locales/zh-CN/subtitles.json`。

- **源码归档提交**：`a25c8878eb92b3d75204a6b60f86b6813db08106`
- **字幕版测试 ISO**：`build/full-text/Mystic-Nights-zh-CN-full-text.iso`（`1,696,530,432` 字节，SHA-256 `a86d77a444740520536e1121f82c2533ea91bc11c66887d29e1b26dadf51d9e9`）

| 离线验证项 | 结果 |
|---|---|
| 单元与网页逻辑 | 444 项 Python 单测及 3 套 JS 往返测试通过 |
| 字幕源与绘制回放 | 47 来源、5 场景、10 字幕；50 组开始/结束/跳过指令夹具通过 |
| 主字库与 HD 字库 | 1,434 映射（新增“喂”）；正文/字幕统一重编码，8 页 HD 字库同步重建 |
| 容量与媒体保护 | C005 为 `889B + 1B` 空格；声音/几何及其他成员、LBA 与尺寸全部保持 |
| 独立副本正反向回滚 | 正向逐字节等于新 ISO；回滚逐字节等于原盘 `4eacce4e…379c3b` 并通过基线复验 |
| 干净源码重建 | 40 件核心/HD 文件与 1,347 件网页文件逐字节一致 |
| 默认无参数构建 | 仍产出原 `820af76e…2fd89a` 镜像，字幕未隐式开启 |
| 图片与认可状态 | 非字库 PNG 保持；5 页字库因新增字码更新；164 项旧认可延续 |
| 匹配 CRC 运行补丁安装 | 新 CRC `8323B82A` 两份 PNACH 与游戏 INI 就位（复制旧 `634DBCA7` 玩家勾选）；23 张 PNG（15 图 + 8 字体），精准清理 5 个失效字体键 |
| 安装回滚夹具 | `old23 → new23 → old23`，原 PNG/INI/无关文件完全恢复，新 CRC 文件移除 |

实际配置沿用 `Documents/PCSX2` 现有全局 `Textures` 路径。请冷启动新 ISO 验收字幕显示与同步（勿使用旧即时存档）。完整命令与日志保留在本地 `build/full-text/VERIFICATION.txt` 与 `build/subtitle-listening-20261106/`。
