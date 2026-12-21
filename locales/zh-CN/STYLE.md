# Personal Chinese Translation Style

This document defines the maintainer's Chinese-language punctuation and style preferences for Simplified and Traditional Chinese catalogs. Keep these rules in the locale layer rather than in locale-neutral engine code; other locales define their own policies.

## Sentence-ending punctuation rule

> 故事文本、人物对话以外的文本里，只要一句话中间没有逗号和顿号，这个句子的最后就不要加句号。

Operational rules:

1. **Classify by content, not resource name.** `story` and `dialogue` are exempt; `other` follows this rule. Resolve `unknown` before approval.
2. **Evaluate per logical sentence**, not per record, paragraph, or file.
3. A **comma** means `，` or `,`; an **enumeration comma** means `、`.
4. If a sentence contains none of these marks, omit its trailing full stop `。` (and any ASCII `.` acting as a sentence-ending period).
5. Having a comma or enumeration comma allows the normal style choice; it does not force adding a trailing full stop.
6. Preserve question marks, exclamation marks, and ellipses. Keep decimal points, version numbers, file paths, extensions, and other non-sentence dots intact.
7. Ignore verified invisible control/formatting tokens when locating the visible sentence end, while preserving the tokens themselves.
8. A closing quote or bracket after a full stop does not exempt that full stop. Colons and semicolons do not count as commas.

This rule operates on **logical sentences**, not visual layout lines. A line break or ellipsis alone does not start a new sentence; preserve both without discarding an earlier comma in the same sentence. Separate independent messages or ellipsis-ended sentences into verified spans when context establishes a sentence boundary.

The plain-text checker treats `。！？!?` and unambiguous ASCII sentence-ending periods at the current quote/bracket depth as sentence boundaries. Punctuation inside a nested quote does not reset the enclosing sentence, and commas in a completed preceding sentence do not exempt the following sentence. Mixed narrative/UI records require role-specific spans; ambiguous quotes or dots require contextual review rather than blanket deletion.

## Examples

| Role | Before | Result |
|---|---|---|
| `other` | 保存成功。 | 保存成功 |
| `other` | 请选择一个存档。 | 请选择一个存档 |
| `other` | 提高攻击力；持续十秒。 | 提高攻击力；持续十秒 |
| `other` | 保存完成，请继续。 | 保存完成，请继续。 |
| `other` | 获得药草、铁矿石。 | 获得药草、铁矿石。 |
| `other` | 保存完成，请继续。按键返回。 | 保存完成，请继续。按键返回 |
| `other` | 「保存成功。」 | 「保存成功」 |
| `other` | 是否覆盖？ | 是否覆盖？ |
| `other` | 正在加载…… | 正在加载…… |
| `other` | 版本 1.2.3 | 版本 1.2.3 |
| `other` | 保存完成，〈换行〉请继续。 | 保留句号（换行属于同一句的排版） |
| `other` | 保存完成，请稍候……然后继续。 | 保留句号（省略号属于同一句） |
| `other` | 请确认，选择“成功！”按钮。 | 保留末尾句号（内层感叹号不切断外层句子） |
| `story` | 夜色渐深。 | 夜色渐深。 |
| `dialogue` | 我马上回来。 | 我马上回来。 |

System, tutorial, and item-description strings normally use `other`; a lore passage or spoken tutorial line may use `story` or `dialogue` based on actual content. Never insert artificial commas just to keep a trailing period.

## 本项目适配与验证

- **检查器与配置**：`src/mysticnights/typography.py` 与 `locales/zh-CN/config.json` 已切换至 2.1 逻辑句模式（`"sentence_mode": "logical"`），按内容角色（`story` / `dialogue` / `other`）与混合片段（`text_spans`）逐逻辑句校验；`document` 与 `cutscene` 强制显式标注 `text_role` 或 `text_spans`，`unknown` 会直接报错。
- **单测与复核覆盖**：`tests/test_typography.py` 已覆盖中/半角逗号、顿号、有逗号允许省略句号、冒号/分号不豁免、同记录多句、单换行与省略号不断句、空行与编号列表分项、嵌套引号/括号、混合故事/系统片段、受保护控制码与声明字面标签、小数/版本/IP/域名/文件名、歧义 ASCII 末尾点与未平衡引号/未验证标签（`TypographyReviewError`）及显式批准例外。
- **现有目录状态**：`locales/zh-CN/` 下的 `dialogue.json`（含过场）、`documents.json`、`interface.json`、`network.json`、`agreement.json` 与 `subtitles.json` 已完成 2.1 角色分类与句号修订并通过离线验证；有意例外须记录字符串 ID、理由与维护者批准，问号、感叹号、省略号与机器语法原样保留。

`README.md` 及其他项目说明的解释性正文不受本规则约束；但引述的游戏译文与翻译示例仍须遵守（错误或修改前示例应明确标注）。

## 《诡秘之夜》项目约定

- **标题与标识**：中文名固定为 **《诡秘之夜》**；技术文件名、序列号与资源标识保持原值。
- **术语与分层**：术语源、人物口吻、字体、换行与数值单位沿用 [TRANSLATING.md](../../TRANSLATING.md)。新增语言在各自的 `locales/<locale>/` 目录维护规则，不将中文特化逻辑写入通用引擎代码。
- **措辞原则**：系统提示简洁直接；道具说明不增补原文没有的数值或效果；剧情对白优先自然口语，不因槽位紧张删减情节信息（超限时先润色再研究扩容，绝不截断字节）。
- **源语与专名**：以韩文为原始语义依据，英文补丁仅用于上下文比对；角色、机构、地图与道具专名统一归入术语表。
- **名称括号**：名称中途的成对括号不构成分句（如 `获得了恢复药(小)`、`获得了%s(小)`）；括号内的真实标点按语义保留，不再因括号本身补句号。
- **换行与资源类别**：显式换行与自动折行均避免禁行首标点孤立，保持占位符与引擎标签。`text_type` 中的 `cutscene`、`document` 仅标识资源类别，仍须按实际故事/对白/其他内容细分，不整文件豁免。
