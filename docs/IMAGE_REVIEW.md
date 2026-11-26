# 本地图片筛查与意见回传

## 使用方法

打开本地 `build/image-review/index.html`，或双击同目录的 `打开筛查网页.cmd`。网页纯离线运行，不会联网，也不会启动游戏或模拟器。

- **左右对照**：左侧为原盘解码图，右侧为**最终汉化 ISO 独立回读图**（非创作稿或游戏截图）。
- **浏览范围**：默认筛选已汉化与近期恢复原图的载体（随版本在 194–198 张之间）；切换“全部源图”可浏览全部 1,141 张（1,140 张 TIM2 + 1 张 RGB24 背景），字体图集、保留标识与模糊微字均单独标明；“此次修复”可快速聚焦本轮改动图片。
- **快捷操作**：支持按资源名、原文、译文或稳定 ID 搜索、编号跳转、原尺寸查看、1×/2×/4× 缩放及棋盘/深蓝/黑/浅色背景切换；左右方向键直接翻页（输入框内同样有效，输入法组词时不抢键），翻页前自动保存。
- **状态与导出**：“未确认”“这张认可”“需要修改”三态分开记录，**空白意见不代表认可**。意见保存在浏览器本地存储，请通过“导出意见 JSON”留存并发回（亦支持带中文、引号与多行文本的 CSV）。
- **导入与版本保护**：支持导入 JSON 恢复进度；来源不符、未知或重复 ID 会整批拒绝。若图片在新版中被修改，导入时会保留旧意见文字供对照（显示于只读“上次意见”栏），同时重置认可状态，避免旧认可误套给新图。

> [!TIP]
> 移动或分享筛查页时，请保留同目录下的 `images/` 文件夹，不要只复制 `index.html`。若浏览器禁用了本地存储，页面会切换为内存暂存模式，仍可直接导出 JSON/CSV。

## 重新生成筛查网页

构建器直接从原盘与最终 ISO 读取全部物理 TIM2，验证 2,634 引用与 1,140 源图闭包，保存 PNG 后逐像素回读完整 RGBA（未变图复用同一 PNG）：

```powershell
python -X utf8 tools/build_image_review.py --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --locale zh-CN --audit assets/artwork-quality-review.json --output build/image-review
node tests/review_feedback_test.cjs
node tests/review_navigation_test.cjs
```

如需在本地生成带有“上次意见”与未变图旧认可继承的复查页，可传入可选 `--feedback`（玩家意见文件留在本地，不提交 Git）：

```powershell
python -X utf8 tools/build_image_review.py --original "[full2]미스틱 나이츠(K).iso" --iso build/full-text/Mystic-Nights-zh-CN-full-text.iso --manifest build/full-text/manifest.json --audit assets/artwork-quality-review.json --feedback "玩家意见.json" --output build/image-review-next
```

所有 1,141 个稳定编号由 `assets/image-review-order.json` 锁定，恢复原图不会打乱后续编号。

## 解析玩家意见

收到玩家导出的 JSON 或 CSV 后，生成源绑定的待办工作清单：

```powershell
python -X utf8 tools/read_image_feedback.py --feedback 玩家意见.json --review-manifest build/image-review/manifest.json --output build/image-feedback/worklist.json
```

读取器严格校验稳定 ID 与源哈希，保留版本差异、多行文本与完整资源路径，仅将其作为结构化数据处理。

## 网页逻辑与历次验证记录

- 357+ 项 Python 测试及两组 JS 测试覆盖 JSON/CSV 往返、空白不视作认可、旧版状态重置、重复/未知来源拒绝、方向键翻页、IME 组合、搜索空结果、跳转、筛选、重载保存与存储降级导出。
- 早期 `c7` 前通过本机回环 HTTP 完成真实浏览器检查（1,345 文件全部 HTTP 200 且字节/RGBA 一致，测试下载/导入后清空）；后续 `c7`（91 项修复）、`e004`（28 项修复 / 153 继承认可）、`17e7`、`e97f` 与运行反馈版均保持稳定编号与独立新旧意见分栏。详见 [IMAGE_FEEDBACK_E004.md](IMAGE_FEEDBACK_E004.md) 与 [VERIFICATION.md](VERIFICATION.md)。
