# 即时演算过场的语音提取与听审流程

## 调查结论与证据等级

**Verified（原盘、脚本与离线解码）**：

- 受支持韩版原盘共有 **47 个逻辑过场脚本**（`C001.SCR`..`C047.SCR`，分布于 `RES/CUTSCENE/` 多个容器），内含 **172 个 `SOUND` 节点**：37 个 `BGM`、125 个 `EFFECT`、**10 个 `VOICE`**，无原生 `CAPTION` 块。10 个 `VOICE` 分布在 `C005`、`C008`、`C012`、`C021`、`C027` 五个场景（不涵盖 344 个独立对话 VAG 或全游戏音效）。
- 172 个节点闭合到 **138 个唯一声音输入**：32 组 MIH/MIB、10 个独立 VOICE VAG、96 个资源内 VAG（含常驻 `SYSTEM.RES:EMPTYCARTRIDGE.VAG`）。
- 已实际解码生成 138 个 PCM16 WAV 并逐一回读校验（声道、采样率与精确样本数均与原压缩布局一致，总时长约 `1182.392` 秒，两次提取 373 文件逐字节相同）。
- 引擎侧保留未使用的字幕读取入口，绘制与编译机制见 [CUTSCENE_SUBTITLES.md](CUTSCENE_SUBTITLES.md)。

## 音频格式核对

`cutscene_audio.py` 独立实现，MIH 字段核对参考 [vgmstream `mib_mih.c`](https://github.com/vgmstream/vgmstream/blob/6802153425adde134e49394fc653455166d7d2f2/src/meta/mib_mih.c)（固定提交 `6802153425adde134e49394fc653455166d7d2f2`）：

- **VAG**：48 字节 `VAGp` 头，big-endian `version = 0x20`、数据长度与采样率；数据为 16 字节 PS-ADPCM 块（每块 28 样本），须与文件总长精确匹配。头内调试名保留原始 hex，不猜测编码。
- **MIH（恰 64 字节）**：`u32LE@0 = 64`；`u32LE@4` 低 8 位为 `32`，高 24 位为末块每声道有效字节数；`@8` 通道数；`@12` 采样率；`@16` 每声道交错块字节数；`@20` 块数。
- **MIB**：无头，按完整交错块拆声道并仅截取末块有效字节，包装为标准 VAG 交由显式指定的 FFmpeg 解码（不使用 MIB PS-ADPCM 标志猜循环点）。
- **时间单位**：WAV 时长以 `样本数 / 采样率` 有理数保存；原 `FRAME` 是游戏调度单位，提取器不直接套用外部墙钟时间。

## 提取音频

普通汉化构建不依赖 FFmpeg 或语音识别库。提取为只读操作，输出目录须尚不存在（音频与模型文件不提交 Git）：

```powershell
$ffmpeg = (Get-Command ffmpeg).Source
python -B -X utf8 tools/extract_cutscene_audio.py --iso "[full2]미스틱 나이츠(K).iso" --output build/cutscene-audio --ffmpeg $ffmpeg
```

省略 `--ffmpeg` 仅提取源绑定调度、原始压缩数据与元数据；本机已验证解码器为 **FFmpeg 9.0.2**。

## 机器转录与人工听审门控

`tools/transcribe_cutscene_audio.py` 仅读取源绑定提取清单与哈希匹配的 WAV，且只使用显式本地模型目录（禁止自动下载；可选依赖验证版本：`faster-whisper==1.2.1`、`ctranslate2==4.8.1`）：

```powershell
python -B -X utf8 tools/transcribe_cutscene_audio.py --manifest build/cutscene-audio/manifest.json --model-path MODEL_DIRECTORY --selection scene --device cpu --output build/cutscene-asr
```

- `--selection` 支持 `voice`（10 个 VOICE）、`scene`（额外含 18 个专用 Cxxx 背景音轨）与 `all`（全部 138 输入）。
- 机器输出始终标记 `asr-draft` 且 `human_listening_verified = false`，绝不自动写入 locale 或将 VAD 空结果视作“无对白”。此前 `small`/`medium`/`large-v3` 交叉筛检在部分音乐/音效上产生了“感谢观看”“请订阅点赞”等典型 ASR 幻觉，均已明确剔除。

### 初次机器筛检时的短音节待查记录（历史）

- `007_001.VAG`（C012 FRAME 380）：模型/裁剪仅恢复 `신!`（概率约 `0.52`），结合 EVENT163 剧情上下文指向呼喊“简”。
- `016_001.VAG`（C021 FRAME 335）：有效波形约 `0–0.84s`，无 VAD 转录为孤立辅音/`Gah!`，属非词呻吟。
- `016_002.VAG`（C021 FRAME 410）：整段与裁剪均恢复两次 `브루스!`（第二词概率约 `0.978/0.979`），与 EVENT454 布鲁斯倒下剧情一致。
- `021_003.VAG`（C027 FRAME 1405）：峰值约 `0.988`、有效波形约 `0–0.74s`，强制转录为喊叫 `흐아악!/Ah!`，无实词。

> [!NOTE]
> 玩家后续已听审确认 9 条译文并委托消歧 C012，回填结果与新时间轴详见 [SUBTITLE_LISTENING_20261106.md](SUBTITLE_LISTENING_20261106.md)。原始三模型结果与 WAV 保留在本地 `build/runtime-feedback-20261106/audio/`，最新听审页位于 `build/subtitle-listening-20261106/listening-review.html`。

### 重建本地听审网页

```powershell
python -B -X utf8 tools/build_cutscene_audio_review.py --catalogue locales/zh-CN/subtitles.json --audio-manifest build/cutscene-audio/manifest.json --output build/cutscene-audio/listening-review.html
node tests/cutscene_audio_review_test.cjs build/cutscene-audio/listening-review.html
```

网页支持播放原声、编辑韩文/译文/结束帧并导出完整 `cutscene-subtitle-catalogue`（直接供 `--subtitle-catalog` 读取）。编辑文字或时间会自动撤销确认，42 个空场景保持未认可（`all_speech_transcribed = false`）。

## 回归测试

```powershell
$env:PYTHONPATH = 'src'
python -B -X utf8 -m unittest discover -s tests -p test_cutscene_audio.py
```

17 项测试覆盖 VAG 字节序/完整帧/opaque 名称、MIH 末块与交错边界、注释过滤、源 FRAME 保持及 ASR 输入校验。
