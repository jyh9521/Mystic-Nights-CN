# 全量图片与按钮背景复核（历史记录）

> [!WARNING]
> **部分结论已被后续意见取代**：后续 `c7` 与 `e004` 修订纠正了本文对 52 块机械底纹的分类及处理方式，当前状态请以 [IMAGE_FEEDBACK_C7.md](IMAGE_FEEDBACK_C7.md)、[IMAGE_FEEDBACK_E004.md](IMAGE_FEEDBACK_E004.md) 和 [RUNTIME_IMAGE_FEEDBACK.md](RUNTIME_IMAGE_FEEDBACK.md) 为准。本文保留 2026-11-05 当时的复核方法与检查命令。

## 复核范围与处理（2026-11-05）

从修改前 ISO（`8e2277f3…`）独立导出并逐张查看全部 193 张已汉化 TIM2（33 页对照、504 字段）、1 张联网 RGB24 及 159 张未改 UI 来源，重新闭合校验全盘 209 RES / 1,140 唯一 TIM2 / 2,634 物理引用。

当期确认并修复 8 张图（20 个物理成员 / 15 个盘文件）：

| 图像 | 发现问题 | 当期修复 |
|---|---|---|
| `L001_006`、`L001_007` | 原 72×20 中央修复未覆盖两侧暗纹，26 个按钮保留 52 块源样本 | 重建完整 84×17 内底，保留既有字形与外框/端帽 |
| 6 张 EXIT 调色/场景变体 | 仅按文字核心擦除，漏掉上沿与右沿 12 块源样本 | 恢复完整字区，保持原字体、位置、光照与框线 |

旧样本检测在修改前为 `64/64` 保留，修复后降至 `0/64`。其余 185 张汉化 TIM2、联网 RGB24、主菜单 `L001_004`、正文、字库、ELF 与运行补丁输入保持不变；`U317` 右下灰色区域核实与原盘一致，未误删。逐图审查台账记录在 `assets/artwork-quality-review.json`。

## 可复现检查命令

```powershell
python -X utf8 tools/verify_artwork_review.py --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso
python -X utf8 tools/verify_artwork_states.py --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --catalogue locales/zh-CN/graphics.json
```

`--material-only` 可在旧镜像上复现暗纹检测红灯而不跳过源样本身份核对。

## 本地筛查网页

同轮新增了与《真名法典2》筛查流程一致的本地左右图意见网页（独立实现于 `tools/review_page/` 与 `image_review.py`），默认展示已汉化图，完整入口覆盖全部 1,141 张源图，所有图片直接从最终 ISO 解码。用法与重建见 [IMAGE_REVIEW.md](IMAGE_REVIEW.md)。
