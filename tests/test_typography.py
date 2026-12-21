import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mysticnights.typography import (TypographyReviewError, validate_text,
                                     normalize_parenthetical_periods, normalize_conditional_periods)


POLICY = {"conditional_period_types": ["system_message", "item_description"], "terminal_period": "。",
          "internal_punctuation": "，、；：？！…—（）「」『』“”‘’《》【】,;:?!()[]\"。",
          "alternative_endings": "？！?!…"}

POLICY_21 = {
    "sentence_mode": "logical",
    "terminal_period": "。",
    "clause_commas": "，,、",
    "alternative_endings": "？！?!…",
    "no_line_start": "，。！？；：、）］｝》〉」』】’”…—,.;:!?)]}%",
    "role_by_text_type": {
        "dialogue": "dialogue",
        "system_message": "other",
        "item_description": "other",
        "ui_label": "other",
        "ui_fragment": "other",
        "network_dialog": "other",
        "network_progress": "other",
    },
    "require_explicit_role_types": ["document", "cutscene"],
}


class TypographyTests(unittest.TestCase):
    def test_balanced_item_parentheses_do_not_count_as_clause_punctuation(self):
        policy={**POLICY,'enclosure_pairs':[['（','）'],['(',')']]}
        for text in ('获得了恢复药(小)','获得了恢复药（小）','读取记忆卡(PS2)插槽%d的信息失败',
                     '获得了道具（类型（小））'):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError,'omit'):
                    validate_text(text+'。','system_message',policy)
                validate_text(text,'system_message',policy)

    def test_parenthesis_content_preserves_real_clause_punctuation(self):
        policy={**POLICY,'enclosure_pairs':[['（','）'],['(',')']]}
        for text in ('获得了恢复药(小)，请确认。','药品（小，恢复少量生命）。',
                     '药品（类型(小)，恢复少量生命）。'):
            validate_text(text,'system_message',policy)
            with self.assertRaisesRegex(ValueError,'keep'):
                validate_text(text[:-1],'system_message',policy)
        validate_text('是否使用恢复药（小）？','system_message',policy)

    def test_explicit_normalizer_keeps_tokens_and_dialogue(self):
        policy={**POLICY,'conditional_parentheticals':True,'enclosure_pairs':[['（','）'],['(',')']]}
        for before,after in [('获得了恢复药(小)。','获得了恢复药(小)'),
                             ('按<O>取得%s（小）。<BR>','按<O>取得%s（小）<BR>'),
                             ('（道具（小）。）','（道具（小））'),
                             ('（（锁着。）。）。<BR>','（（锁着））<BR>'),
                             ('（锁着）。<BR>','（锁着）<BR>')]:
            self.assertEqual(normalize_conditional_periods(before,'system_message',policy),after)
            validate_text(after,'system_message',policy)
        for prose in ('他说（那道门）。','她走了。','要接受他的邀请吗？哪怕只是为了见她一面……？'):
            self.assertEqual(normalize_conditional_periods(prose,'dialogue',policy),prose)
            validate_text(prose,'dialogue',policy)
        self.assertEqual(normalize_conditional_periods('（（锁着。）。）。<BR>','dialogue',policy),'（（锁着））<BR>')
        self.assertEqual(normalize_conditional_periods('获得了药(小。','system_message',policy),'获得了药(小。')

    def test_whole_parenthetical_after_period_is_not_stripped_as_one_enclosure(self):
        policy={**POLICY,'enclosure_pairs':[['（','）'],['(',')']]}
        validate_text('(开)门(关)','system_message',policy)
        with self.assertRaisesRegex(ValueError,'omit'):
            validate_text('(开)门(关)。','system_message',policy)

    def test_explicit_breaks_cannot_start_with_closing_punctuation(self):
        policy = {**POLICY, 'no_line_start': '，。！？、）…—,.;!?%'}
        for bad in ('正文<BR>。', '正文<BR>，下文', '正文\n……错误'):
            with self.assertRaisesRegex(ValueError, 'line start'):
                validate_text(bad, 'document', policy)
        for good in ('正文<BR>下文。', '网络错误(%d)<BR>%s', '正文<BR><BR>下文'):
            validate_text(good, 'document', policy)

    def test_parenthetical_single_sentences_follow_policy_in_all_text_types(self):
        policy = {**POLICY, 'conditional_parentheticals': True,
                  'enclosure_pairs': [['（', '）'], ['(', ')']]}
        for text_type in ('system_message', 'dialogue', 'item_description', 'cutscene'):
            for bad, good in [('（锁着。）', '（锁着）'), ('(门好像锁着。)', '(门好像锁着)'),
                              ('她走了。（门锁着。）', '她走了。（门锁着）')]:
                self.assertEqual(normalize_parenthetical_periods(bad, policy), good)
                with self.assertRaisesRegex(ValueError, 'Parenthetical'):
                    validate_text(bad, text_type, policy)
                if text_type in ('dialogue', 'cutscene') or good in ('（锁着）', '(门好像锁着)'):
                    validate_text(good, text_type, policy)
        for good in ('（锁着，打不开。）', '（按<O>打开）', '(PS2)', '（现在离开吗？）'):
            self.assertEqual(normalize_parenthetical_periods(good, policy), good)
            validate_text(good, 'dialogue', policy)

    def test_plain_system_sentence_omits_period(self):
        validate_text("门已经打开", "system_message", POLICY)
        with self.assertRaisesRegex(ValueError, "omit"):
            validate_text("门已经打开。", "system_message", POLICY)

    def test_mid_sentence_punctuation_keeps_period(self):
        validate_text("记忆卡已满，请更换记忆卡。", "system_message", POLICY)
        with self.assertRaisesRegex(ValueError, "keep"):
            validate_text("记忆卡已满，请更换记忆卡", "system_message", POLICY)

    def test_item_description(self):
        validate_text("恢复少量生命值", "item_description", POLICY)
        validate_text("恢复生命值，并解除中毒。", "item_description", POLICY)

    def test_dialogue_and_cutscenes_are_normal_prose(self):
        validate_text("这还是头一回。", "dialogue", POLICY)
        validate_text("一切都结束了。", "cutscene", POLICY)

    def test_placeholders_and_engine_tags_are_not_punctuation(self):
        validate_text("获得了%s", "system_message", POLICY)
        validate_text("按<O>打开道具栏", "system_message", POLICY)
        with self.assertRaisesRegex(ValueError, "omit"):
            validate_text("获得了%s。", "system_message", POLICY)

    def test_question_exclamation_and_labels_unchanged(self):
        for text in ("是否使用？", "记忆卡已满！", "现在要离开吗？"):
            validate_text(text, "system_message", POLICY)
        validate_text("生命值：%d", "ui_label", POLICY)


class LogicalSentenceTypographyTests(unittest.TestCase):
    def test_commas_and_enumeration_commas_allow_optional_period(self):
        for good in (
            "保存成功",
            "请选择一个存档",
            "保存完成，请继续。",
            "保存完成，请继续",
            "保存完成,请继续。",
            "获得药草、铁矿石。",
            "获得药草、铁矿石",
            "是否覆盖？",
            "记忆卡已满！",
            "正在加载……",
        ):
            with self.subTest(good=good):
                validate_text(good, "system_message", POLICY_21)
        for bad in ("保存成功。", "请选择一个存档。", "获得了恢复药(小)。", "获得了%s。"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "omit"):
                    validate_text(bad, "system_message", POLICY_21)

    def test_colons_and_semicolons_do_not_exempt_period(self):
        for bad in ("提高攻击力；持续十秒。", "提示：操作失败。", "速度;提升。"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "omit"):
                    validate_text(bad, "system_message", POLICY_21)
        for good in ("提高攻击力；持续十秒", "提示：操作失败", "提高攻击力；持续十秒，冷却五秒。"):
            with self.subTest(good=good):
                validate_text(good, "system_message", POLICY_21)

    def test_multi_sentence_records_checked_per_logical_sentence(self):
        validate_text("保存完成，请继续。按键返回", "system_message", POLICY_21)
        validate_text("插槽1、2无数据。要新建吗？", "system_message", POLICY_21)
        for bad in (
            "保存完成，请继续。按键返回。",
            "尚未格式化。现在格式化吗？",
            "发生命案！我方疑有叛徒。",
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "omit"):
                    validate_text(bad, "system_message", POLICY_21)

    def test_line_breaks_and_ellipses_do_not_reset_sentence_but_blank_lines_and_lists_separate(self):
        for good in (
            "保存完成，<BR>请继续。",
            "保存完成，\n请继续。",
            "保存完成，请稍候……然后继续。",
            "1. 获得药草、铁矿石\n2. 保存成功",
        ):
            with self.subTest(good=good):
                validate_text(good, "system_message", POLICY_21)
        for bad in (
            "正在分析……<BR>分析完毕。",
            "1. 获得药草、铁矿石\n2. 保存成功。",
            "标题，副标题\n\n保存成功。",
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "omit"):
                    validate_text(bad, "system_message", POLICY_21)

    def test_quotes_brackets_and_nested_punctuation(self):
        for good in (
            "「保存成功」",
            "请确认，选择“成功！”按钮。",
            "药品（小，恢复少量生命）。",
            "获得了恢复药(小)",
            "(开)门(关)",
        ):
            with self.subTest(good=good):
                validate_text(good, "system_message", POLICY_21)
        for bad in (
            "「保存成功。」",
            "（锁着。）",
            "(开)门(关)。",
            "请确认“保存，退出”按钮。",
            "选项（保存成功。请继续吗？）",
        ):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "omit"):
                    validate_text(bad, "system_message", POLICY_21)

    def test_content_roles_and_mixed_spans(self):
        validate_text("夜色渐深。", "document", POLICY_21, text_role="story")
        validate_text("我马上回来。", "cutscene", POLICY_21, text_role="dialogue")
        for text_type in ("document", "cutscene"):
            with self.assertRaisesRegex(ValueError, "Explicit text_role"):
                validate_text("夜色渐深。", text_type, POLICY_21)
        with self.assertRaisesRegex(ValueError, "unknown"):
            validate_text("保存成功。", "document", POLICY_21, text_role="unknown")
        mixed = "数据检索完毕<BR><BR>我们决定将它命名为“帝王”。"
        spans = [
            {"text": "数据检索完毕", "text_role": "other"},
            {"text": "<BR><BR>我们决定将它命名为“帝王”。", "text_role": "story"},
        ]
        validate_text(mixed, "document", POLICY_21, spans=spans)
        bad_mixed = "数据检索完毕。<BR><BR>我们决定将它命名为“帝王”。"
        bad_spans = [
            {"text": "数据检索完毕。", "text_role": "other"},
            {"text": "<BR><BR>我们决定将它命名为“帝王”。", "text_role": "story"},
        ]
        with self.assertRaisesRegex(ValueError, "omit"):
            validate_text(bad_mixed, "document", POLICY_21, spans=bad_spans)
        with self.assertRaisesRegex(ValueError, "reconstruct"):
            validate_text(mixed, "document", POLICY_21, spans=[{"text": "不同", "text_role": "other"}])

    def test_tokens_literals_decimals_and_review_errors(self):
        for good in (
            "版本 1.2.3",
            "反应时间：11.24秒",
            "请输入0.0.0.0至255.255.255.255之间的值",
            "访问www.playstation.co.kr，查看详情。",
            "读取 config.json 文件",
            "DNAS标志是Sony Computer Entertainment Inc.的商标",
            "1. 条款说明\n   1) 子项说明",
            "按<O>打开，按<R>开枪。<END>",
        ):
            with self.subTest(good=good):
                validate_text(good, "system_message", POLICY_21)
        validate_text("<密码系统设置><BR>B1密码每周自动重设", "document", POLICY_21,
                      text_role="other", literal_tokens=[{"source": "<PW>", "target": "<密码系统设置>"}])
        with self.assertRaisesRegex(ValueError, "omit"):
            validate_text("保存成功.", "system_message", POLICY_21)
        for review_case in (
            "请联系 Sony Inc.",
            "版本 1.",
            "<color=red>保存成功</color>",
            "请按“确定按钮",
            "获得了药(小",
        ):
            with self.subTest(review_case=review_case):
                with self.assertRaises(TypographyReviewError):
                    validate_text(review_case, "system_message", POLICY_21)
        approved = {**POLICY_21, "approved_exceptions": {"ID1": {"reason": "verbatim legal notice", "approved_by": "maintainer"}}}
        validate_text("保存成功。", "system_message", approved, entry_id="ID1")
        bad_exc = {**POLICY_21, "approved_exceptions": {"ID1": {"reason": ""}}}
        with self.assertRaisesRegex(ValueError, "reason and approved_by"):
            validate_text("保存成功。", "system_message", bad_exc, entry_id="ID1")


if __name__ == "__main__":
    unittest.main()
