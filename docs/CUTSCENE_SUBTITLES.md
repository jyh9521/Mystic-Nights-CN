# 即时演算过场字幕

## 当前状态

**原生字幕引擎及显式编译链已完成离线验证；当前已回填 5 个场景、10 条听审字幕。** 原盘 47 个过场脚本均不含 `CAPTION` 节点。

- **显式启用入口**：`tools/build_locale.py --subtitle-catalog locales/zh-CN/subtitles.json`（仅支持 `full-text` 模式；普通构建默认不启用字幕）。构建前会强制校验全部 47 场景来源及每条 `reviewed` 状态与合法结束帧，零条可用字幕或未审核草稿均会拒绝构建。
- **当前内容范围**：`locales/zh-CN/subtitles.json` 包含 9 条玩家听审确认的译文与 1 条标注为上下文消歧的 C012 称呼，10 条结束帧按源时间轴与 PCM 长度推算（游戏内音画同步待玩家验收）；其余 42 个空场景尚未确认为无对白。详见 [SUBTITLE_LISTENING_20261106.md](SUBTITLE_LISTENING_20261106.md)。
- **核心模块**：`src/mysticnights/cutscene_subtitles.py`（同尺寸脚本注入、守卫式 ELF 补丁、可逆恢复与有界指令回放）及 `tools/inspect_cutscene_subtitles.py`。

## 原盘已有的未完成脚手架（Verified offline）

原 ELF `SCKA_200.55`（`3,428,048` 字节，SHA-256 `a8662cb99c7dd8abc66c6766d27e0fc15ff83fb3a04d2837001b87f88cf899c4`）内嵌 DWARF1 保留了 `CUTSCENE.C` 符号：

| 函数 / 地址（VA） | 原生行为 |
|---|---|
| `ReadCutsceneCaption` (`0x13AAB0..0x13ACFC`) | 分配/填充 24 字节字幕记录，解析 `FRAME`、`POSITION`、`CONTENTS`、`NAME` |
| `ReadCutsceneInitData` (`0x13B7B0..0x13BF50`) | 读取 `CAPTION_COUNT` 并按 24 字节分配清零，计入统一节点分配 |
| `LoadCutscene` (`0x13BF50..0x13C478`) | 注册字幕 token 并在 `0x13C384` 调用字幕读取器 |
| `StartNode` (`0x138CD0..0x139084`) | 跳转表 `0x24D3C0` 的 type 2 项指向 `0x138FF4` 直接返回，无激活逻辑 |
| `RenderCutscene` (`0x1388E0..0x138B18`) | 绘制 3D 对象与特效，无字幕绘制调用 |
| `UpdateCutscene` (`0x139090..0x1393FC`) | 按 `iFrame` 匹配节点后递增帧号，随后渲染（因此绘制时对应 `iFrame - 1`） |
| `RunCutscene` (`0x1596C0..0x1597F0`) | 依次执行 `RenderCutscene`、`FadeScreen`、`Flip` 与声音更新 |

`g_Cutscene` 位于 `0x29FB30`（DWARF 大小 1,136 字节），关键字段：`iFrame+0x02`、`bSkip+0x3F0`、`iNumNode+0x3F6`、`pNodeList+0x3F8`、`iNumCaption+0x414`、`pCaptionList+0x41C`。统一节点为 6 字节（三个小端 `s16`：`type, index, frame`）。字幕记录含 `iPosX+2`、`iPosY+4`、`strContents+8`、`iDuration+12`（读取器实际将其存为 `start_frame + duration - 1` 的闭区间结束帧）。

## 帧驱动绘制钩子（Verified offline / 待实机测试）

原型仅将 `RunCutscene@0x159748` 的原 `jal Flip` 改为 `jal` 字幕包裹函数：

1. 检查跳过状态、有效节点/字幕计数与指针。
2. 读取 `iFrame - 1`，扫描 type 2 节点及字幕记录，仅在闭区间内选取字幕。
3. 保存 32 字节 `fontEnv@0x2C4000`，初始化字体，绘制黑色偏移阴影与白色正文（直接调用 `RenderString` 而非 `printf`，`%` 不会被当作格式符）。
4. 恢复 `fontEnv` 与全部使用的 128 位 callee-saved 寄存器，并精确调用原 `Flip` 一次。

- **无状态与安全放置**：不维护常驻“当前字幕”指针，跳过/切场/区间外自然清空；字幕禁止重叠，同帧新增字幕排在原节点之后。代码分块写入**已译 ELF C 字符串首 NUL 之后经核对的全零余量**（以显式 jump + delay-slot 桥接，不占用折行表或约 67 KB 嵌入式 IOP 零区，不改变 ELF 长度与段结构）。
- **默认位置**：将 `0x13AAEC` / `0x13AAF4` 的未启用默认坐标立即数改为 `40, 350`（换行宽 550px），避免受容量限制的 SCR 重复写 `POSITION 40 350`。
- **可逆恢复**：写入记录保存每处前后字节、原/新 ELF 哈希与所属字符串槽，反向函数恢复的是**字幕钩子之前的汉化 ELF**。

## 脚本与相机格式（Verified offline）

- 47 个脚本 `C001.SCR..C047.SCR` 与几何/相机可能分置不同 RES（如 `C014_*.RES`），按场景 ID 关联。
- 相机 `Cxxx.BIN` 头为 5 个 `u16LE`：`magic=1001, frame_count, position_count, direction_count, up_direction_count`，后接三段 12 字节向量数组（总长 `10 + 12 * (pos + dir + up)`）。`LoadBinary@0x1F4B40` 在 delay-slot 给指针 `+2` 跳过 magic，如 C005 为 1,700 帧、C008 为 1,300 帧。
- **CRLF 逐行解析**：`GetToken@0x153118/0x153220/0x153250` 按 CRLF 逐行读取命令（512 字节行缓冲），`GetNextWord@0x152FA0` 仅消费当前行参数。注入只能去缩进、空行与 `;` 注释，绝不可压成单行。

注入格式示例（帧区间 `[720, 980)`）：

```text
INIT_DATA {
原有计数与参数逐行保留
CAPTION_COUNT 1
}
...
CAPTION {
FRAME 720
CONTENTS 260 "经过声音复核并编码后的译文"
}
```

输出以空格补齐原成员长度，余量不足即报错（C005 经完整原 ELF 与七处锚点核验后允许精确省略 4 行原生忽略的 `SOUND` 零 `POSITION`，详见 [SUBTITLE_LISTENING_20261106.md](SUBTITLE_LISTENING_20261106.md)）。

## 目录结构与主要 API

`cutscene-subtitle-catalogue` v1 结构（实际输入须列全 47 个场景身份）：

```json
{
  "format": "cutscene-subtitle-catalogue",
  "version": 1,
  "locale": "zh-CN",
  "source_iso_sha256": "原盘SHA256",
  "resources": [
    {
      "scene": "C005",
      "resource": "原SCR所在RES路径",
      "member": "C005.SCR",
      "source_sha256": "原SCR哈希",
      "source_size": 0,
      "camera_resource": "相机所在RES路径",
      "camera_member": "C005.BIN",
      "camera_sha256": "相机哈希",
      "camera_frames": 1700,
      "cues": [
        {
          "id": "稳定字幕ID",
          "start_frame": 720,
          "end_frame_exclusive": 980,
          "text": "经声音复核的译文",
          "status": "reviewed",
          "source_audio_sha256": "实际声音哈希",
          "source_transcript": "经声音复核的来源转录"
        }
      ]
    }
  ]
}
```

> [!NOTE]
> `asr-draft`、缺声音哈希或来源转录、未知字形、重叠或越界帧、重复 ID、超容量均会被拒绝。新增字幕字符会在生成主字库前并入字符集（主字库码本须显式追加）。音轨长度与相机帧数接近 60 fps 属于高置信推断，并非固定常数。

核心接口：

- `inventory(original_image)`：列出全部 47 场景 SCR 与相机身份。
- `validate_catalogue(image, catalogue, locale=...)` / `validate_cues(cues, camera_frames=...)`：生成字体前核验全部来源与字幕门控。
- `inject_script(script, cues, encode, camera_frames=..., original_elf=None)` / `inspect_sound_position_elision(original_elf)`：同尺寸脚本注入与原 ELF 七锚点守卫。
- `build_script_edits` / `build_engine_patch` / `reverse_engine_patch` / `replay_engine_hook`：RES 成员改动、ELF 钩子生成、独立副本回滚与有界指令回放。

## 复现命令与集成验证

```powershell
$env:PYTHONPATH='src'
python -B -X utf8 -m unittest discover -s tests -p test_cutscene_subtitles.py -v
python -B -X utf8 tools/inspect_cutscene_subtitles.py --iso "[full2]미스틱 나이츠(K).iso" --output build/subtitle-inventory
python -B -X utf8 tools/inspect_cutscene_subtitles.py --iso "[full2]미스틱 나이츠(K).iso" --localized build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --output build/subtitle-engine-prototype
```

`tools/verify_build.py --kind modified` 会自动独立重建清单声明的字幕（可加 `--subtitle-catalog` 强制核对文件身份），并对每条字幕执行开始前/首帧/末帧/结束后/跳过五种原生指令夹具。有界回放器独立实现了补丁所用 R5900 子集（对照 [PCSX2 v2.9.155 `R5900OpcodeImpl.cpp`](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/R5900OpcodeImpl.cpp) 与 [`R5900OpcodeTables.cpp`](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/R5900OpcodeTables.cpp)，所有 `LQ`/`SQ` 有效地址 16 字节对齐）。

### 源码隔离端到端夹具记录（历史集成验收）

| 检查项 | 实际结果 |
|---|---|
| 默认构建（无 `--subtitle-catalog`） | 1,433 字形；SHA-256 `d8db7a92b894bc6c20a4e6f5dcf1e9ec08fc066c321fa5d8edb1e8377f4cec0e`，与改前默认 ISO 逐字节一致 |
| 未审核草稿目录 | 构建返回退出码 `1`，不创建输出目录 |
| 合成 `reviewed` cue 夹具（C005，含新字“鹫”） | 1,434 字形；夹具 ISO SHA-256 `205ff214a0a166f1f30d28fd46afbf38ac6e710d92e6b1baa5df779e2e2ac002` |
| 独立验证器 | `CUTSCENE_SUBTITLES PASS scenes=47 captioned=1 reviewed_cues=1 replay_cases=5 source_bound=pass game_executed=false`；ELF CRC `C940895F` |
| `ROLLBACK.sh` 隔离恢复 | 恢复 `1,696,530,432` 字节，SHA-256 `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b`，复验 `BASELINE PASS` |

注：当时 Windows REA 的 Ghidra/Hopper/IDA 通道未支持该 MIPS ELF 反编译（返回 `capability_unavailable`），以上实现完全基于原 ELF DWARF、逐字节锚点与独立指令分析。剩余待完成项为 42 个空场景及混音对白核查，以及实机音画同步与全流程验收。
