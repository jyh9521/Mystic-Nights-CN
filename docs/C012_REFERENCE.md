# C012 FRAME 380：称呼消歧来源

**采用译文：`简！`**

> [!NOTE]
> 该译文基于角色与相邻剧情的高置信情境推断（`editorial-context`），并非原声逐字稿的书面证实。听审转录原样保留 `신!`，另在字段中记录 `inferred_reference = 제인 / Jane`。原 `C012.SCR` 仅含 VAG 播放调度，没有韩文字幕。

## 可复核剧情与资源锚点

- **原 `EVENT.SCR@0x91bd` / `0x92c1`（EVENT161）**：出现 `제인?` 并再次询问简发生了什么，随后赶往声音传来的房间。
- **EVENT163 & EVENT164**：EVENT163 显示 `제인2_03`（字段 `@0x954a`）、将其 HP 设为 55 并加载 C012；EVENT164 的 `@0x9696` 明确描述简处境危急。
- **原 `C012.SCR`**：`@0x109d` 处为女性出血注释；`@0x11e4` 处的 `VOICE` 节点在 FRAME 380 播放 `007_001.VAG`（该节点不含说话人标识）。
- **原 `ST0201.SCN`**：`@0x5f72` 处局部名称为 `제인2_03`，其后 32 字节 `@0x5f92` 为 `F003.GEO`，对应 C012 女性角色。
- **术语与上游参考**：术语表 `person:jane` 固定为 `제인 블레어 → 简·布莱尔`；上游固定提交的同一人物字段为 `Jane Blair`，相邻呼喊亦为 `Jane?`（[上游 SUBSYS.RES](https://github.com/jeremydecola/Mystic-Nights-Translation/blob/d58734cccf29b702330d131ea981de45512d3b76/RES/SUBSYS.RES)）。

短促感叹仍是声学备选，但排查范围内无独立的“신 / Shin”人名或房间名依据，因此采用既有人物简称“简”，原声音节与情境指代在目录中分字段保留。

## 源文件哈希

| 来源 | SHA-256 |
|---|---|
| 韩版原盘 | `4eacce4ea467ade6ac04f7006c216d8ba6504661bc0e3d11ac990eed7e379c3b` |
| 原 `EVENT.SCR` | `bf82b81aaaf4aa02c03926c7c77daca10560bd176a87012c57a2b9d3a3a6e2e0` |
| 原 `C012.SCR` | `d2f37199d8987f345f7a24f6eae8346d6216a823d848259de1d554c2843ad127` |
| 原 `007_001.VAG` | `dd5b6c3961327e117cd7eb954865e5dbc425a3b454a441301930d5f4b9528242` |
| 原 `ST0201.SCN` | `4a149704cf9f61b7b12dc7d0832d28a198e856354fd01ecd796bc5bd99342986` |
| 上游 `EVENT.SCR`（`d58734c`） | `f8d3b94eaae2eae9bc4a0f32ab15ce462a7f1274aa153b40bcb4e39153a855ea` |

本地详细字段证据位于 `build/subtitle-listening-20261106/c012-context-evidence.json`，完整回填记录见 [SUBTITLE_LISTENING_20261106.md](SUBTITLE_LISTENING_20261106.md)。
