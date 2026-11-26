# 可选宽屏与金手指

构建会在 `build/full-text/runtime/` 生成可选运行补丁与金手指，默认不写入 ISO，也不会自动安装或改动 PCSX2 配置、BIOS 与存档。

> [!IMPORTANT]
> **生成不等于已安装。** 请使用下方显式安装命令或按手动步骤放置 PNACH 文件；不要把非便携模式下的 PCSX2 程序目录误认为用户数据目录。

## 显式安装与撤销

```powershell
python -X utf8 tools/install_runtime_patches.py --package build/full-text/runtime --data-dir "PCSX2用户目录" --receipt build/runtime-install --enable-patch "16比9宽屏" --allow-cheats
python -X utf8 tools/install_runtime_patches.py --rollback --receipt build/runtime-install
```

- `--data-dir` 须指向包含 `inis/PCSX2.ini` 的真实 PCSX2 用户目录。安装器按其中 `[Folders] Patches/Cheats` 解析目标路径，校验包内 manifest 的长度、SHA、序列号与 CRC，仅写入选定版本的两份 PNACH。
- 上述命令还会创建本游戏专属的 `gamesettings/SERIAL_CRC.ini`：勾选 `16比9宽屏`、开启本游戏金手指总开关，三个金手指组默认不勾选（由玩家在游戏属性中按需开启）。若已有不同的本游戏设置，安装器会拒绝覆盖；省略配置选项可仅安装 PNACH。
- `receipt` 目录保存安装前原文件备份、目标路径与哈希。撤销前会核对所有目标与备份，仅还原原文件或删除本次新建文件；若玩家之后手动修改过目标文件则会停止，避免覆盖新改动。
- 分组选择（`[Patches] Enable`、`[Cheats] Enable`、`EnableCheats`）依据 [PCSX2 v2.9.155 Patch.cpp](https://github.com/PCSX2/pcsx2/blob/v2.9.155/pcsx2/Patch.cpp#L539) 的公开行为独立实现。

## 手动使用步骤

1. 中文镜像使用 `runtime/localized/`，原版镜像使用 `runtime/original/`，切勿混用。
2. 将对应 `patches/` 下的 PNACH 放入 PCSX2 实际配置的 **补丁目录**，将 `cheats/` 下的 PNACH 放入 **金手指目录**。
3. 在游戏属性中：补丁页提供“16比9宽屏”；金手指页提供“反转右摇杆水平视角”“无限子弹”“无限生命”三个独立开关，按需勾选并启用金手指总开关。
4. **完全停止游戏后冷启动新 ISO**，不要加载旧即时存档（PNACH 已包含 `gsaspectratio=16:9`，单纯拉伸画面不等同于宽屏补丁）。
5. 关闭某项补丁或金手指后同样需要**冷启动**——PNACH 每帧写入内存，取消勾选不会自动将已修改的指令写回原值，不能用暂停/继续代替冷启动。

目录划分、`SERIAL_CRC.pnach` 命名与分组语法遵循 [PCSX2 官方补丁文档](https://pcsx2.net/docs/advanced/writing-patches/)。

## ELF 身份与 CRC 说明

- **原盘 ELF**：SHA-256 `a8662cb99c7dd8abc66c6766d27e0fc15ff83fb3a04d2837001b87f88cf899c4`，PCSX2 CRC 为 **`2383B74A`**（不同于网络常见原盘补丁的 `83B9AE36`，切勿直接照抄文件名）。
- **汉化 ELF**：CRC 每次构建重算，请以 `runtime/manifest.json` 的 `localized` 项为准（早期禁行首配置对应 `634DBCA7`，字幕听审版对应 `8323B82A`）。注意：不同 ELF SHA 有极小概率算出相同 32-bit XOR CRC，不能仅凭 CRC 相同判断文件未更新。
- 此 CRC 是整个 ELF 按小端 32 位字异或（XOR）的结果，并非 ZIP/ISO CRC-32 或 SHA-256 前八位（参考 [PCSX2 Elfheader.cpp](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/Elfheader.cpp)）。

## 指令配方与离线验证

以下均为 EE 虚拟地址（文件偏移由 ELF `PT_LOAD` 映射计算）。生成前会严格校验原 ELF 长度、SHA-256、CRC、各处原指令，以及中文 ELF 中这些指令未被改动。完整包共 **13 个可选指令字**（宽屏 3 字、双轴视角反转 5 字、弹药 3 字、生命 2 字）：

| 开关 | EE VA | 原字 → 新字 | 作用 |
|---|---|---|---|
| 16:9 宽屏 | `0016AA5C` | `3C024400 → 3C0243C0` | `InitCamera` 水平焦距 `512 → 384` |
| 16:9 宽屏 | `0016AA74` | `3C023F08 → 3C023F36` | 垂直补偿常量高半部 |
| 16:9 宽屏 | `0016AA78` | `3442F5C3 → 34429CFE` | 垂直补偿常量低半部 |
| 右摇杆水平+垂直反转 | `0016871C` | `3C02BD4C → 3C023D4C` | 正向水平轴分支 yaw 步进改号 |
| 右摇杆水平+垂直反转 | `00168CAC` | `3C023D4C → 3C02BD4C` | 负向水平轴分支 yaw 步进改号 |
| 右摇杆水平+垂直反转 | `0016A2C8` | `2862FFA6 → 00031823` | `subu v1, zero, v1`，反转 `player+0x860` 有符号纵轴 |
| 右摇杆水平+垂直反转 | `0016A2CC` | `1440011D → 2862FFA6` | 搬移原 `-90` 阈值判断 |
| 右摇杆水平+垂直反转 | `0016A2D0` | `00000000 → 1440011C` | 搬移并重定位原分支（目标仍为 `0x16A744`） |
| 无限子弹 | `001F7F94` | `A6E20030 → 00000000` | 屏蔽射击扣弹匣子弹的 `SH` |
| 无限子弹 | `001F8824` | `A0830004 → 00000000` | 屏蔽装填扣备用弹匣的 `SB` |
| 无限子弹 | `001F884C` | `A4C30002 → 00000000` | 屏蔽装填扣备用子弹的 `SH`（原为延迟槽） |
| 无限生命 | `001F98F4` | `A4C30012 → 00000000` | 屏蔽 `SetPlayerDamage` 的 HP 存储 |
| 无限生命 | `001FA54C` | `A6420012 → 00000000` | 屏蔽 `PreUpdatePlayer` 周期伤害的 HP 存储 |

> [!NOTE]
> 为兼容玩家既有勾选，视角反转组保留旧 ID `right-stick-horizontal` 与显示名“反转右摇杆水平视角”，实际同时反转水平与垂直两轴（纵轴采用输入反号而非翻转 `±0.5` 常量，以保留原非对称上下限与门控）。

### 来源与行为说明

- **16:9 宽屏**：三项数值参考 **Arapapa** 的公开补丁（[pcsx2_patches 锁定提交](https://github.com/PCSX2/pcsx2_patches/blob/93300862caa6498bfbadcd21a5857e458828360d/patches/SCKA-20055_83B9AE36.pnach)）并逐条核对本盘原指令；不包含去交错或其他附加修改。
- **右摇杆反转**：`UpdateCamera` 读取 `player+0x85E`（横轴，阈值 `±90`，步进 `0.05`）与 `player+0x860`（纵轴）；死区、转速、角度归一化及非对称限位均保持原逻辑。
- **无限子弹**：保留开火效果、弹匣容量与装填动作，不凭空发放武器；已持有弹药不再因射击或装填减少。
- **无限生命**：阻止普通受伤与周期伤害扣减 HP，保留护甲损耗、受击动作、治疗与剧情事件（不是复活或跳过剧情即死的指令）。

### 独立验证命令

```powershell
python -X utf8 tools/verify_runtime_patches.py --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json
```

**离线验证覆盖**：全部 16 种开关组合在内存副本正向应用后逐字节撤销；1,792 个水平轴/角度夹具、10,752 个纵轴/限位/门控夹具、50 个 `SB`/`SH`/`NOP` 存储夹具及宽屏投影比例（水平缩为 `0.75`，垂直乘积误差约 `0.5ppm`）均通过。实机场景/过场/HUD 观感、瞄准手感及全武器/伤害路径仍需玩家手动验收。
