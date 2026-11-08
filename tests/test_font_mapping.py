"""Save-name compatibility and codebook plumbing; no proprietary test assets."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mysticnights.font import FontError, allocate_codes, decode_text, parse_fnt
from mysticnights.font_mapping import (validate_font_mapping, read_font_mapping,
                                      configured_font_mapping, require_mapping_coverage, mapping_digest)
from mysticnights.localization import localized_resources
from test_font import fnt_fixture


def document():
    return {"format": "persistent-font-mapping", "version": 1, "locale": "xx",
            "original_iso_sha256": "1" * 64, "mapping": {"文": 0xA4A1}}


def validate(value):
    return validate_font_mapping(value, locale="xx", original_iso_sha256="1" * 64)


class PersistentMappingTests(unittest.TestCase):
    def test_append_preserves_assignments_even_when_unicode_sorts_earlier(self):
        old = validate(document())
        extended = allocate_codes(["中文"], parse_fnt(fnt_fixture()), existing_mapping=old)
        self.assertEqual(extended, {"文": 0xA4A1, "中": 0xA4A2})
        self.assertEqual(decode_text(b"\xa4\xa1", extended), "文")
        self.assertEqual(old, {"文": 0xA4A1})
        require_mapping_coverage(["中文 ASCII"], extended)
        # Removing visible text does not recycle a persistent save-data code.
        self.assertEqual(allocate_codes([], parse_fnt(fnt_fixture()), existing_mapping=extended), extended)

    def test_unpersisted_additions_fail_instead_of_silently_reallocating(self):
        with self.assertRaisesRegex(FontError, "missing characters: 中"):
            require_mapping_coverage(["中文"], validate(document()))

    def test_real_reported_label_bytes_decode_with_repository_codebook(self):
        config = json.loads((ROOT / "locales/zh-CN/config.json").read_text(encoding="utf-8"))
        version = json.loads((ROOT / "assets/game-version.json").read_text(encoding="utf-8"))
        codebook = configured_font_mapping(ROOT / "locales/zh-CN", config, version)
        self.assertIsNotNone(codebook)
        self.assertEqual(decode_text(bytes.fromhex("b7dab7a7b0e6bbcbb4cf"), codebook["mapping"]), "数据保管室")
        self.assertIn("喂", codebook["mapping"])

    def test_schema_locale_version_and_source_binding_rejected(self):
        for change in ({"format": "other"}, {"version": True}, {"version": 2}, {"locale": "yy"},
                       {"original_iso_sha256": "2" * 64}, {"mapping": {}}, {"mapping": []}):
            with self.subTest(change=change), self.assertRaises(FontError):
                validate({**document(), **change})

    def test_bad_assignments_and_duplicate_codes_rejected(self):
        for mapping in ({"A": 0xA4A1}, {"中文": 0xA4A1}, {"中": True}, {"中": 0x8000},
                        {"中": 0x10000}, {"\ud800": 0xA4A1}, {"中": "A4A1"},
                        {"中": 0xA4A1, "文": 0xA4A1}):
            with self.subTest(mapping=repr(mapping)), self.assertRaises(FontError):
                validate({**document(), "mapping": mapping})

    def test_json_duplicate_keys_and_locale_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "mapping.json"
            raw = json.dumps(document(), ensure_ascii=False).replace('"文": 42145', '"文": 42145, "文": 42146')
            path.write_text(raw, encoding="utf-8")
            with self.assertRaisesRegex(FontError, "Duplicate"):
                read_font_mapping(path, locale="xx", original_iso_sha256="1" * 64)
            for name in ("../mapping.json", str(root.parent / "mapping.json"), ""):
                with self.subTest(name=name), self.assertRaises(FontError):
                    configured_font_mapping(root, {"locale": "xx", "font_mapping": name},
                                            {"iso": {"sha256": "1" * 64}})
            self.assertIsNone(configured_font_mapping(root, {"locale": "xx"}, {}))

    def test_digest_is_independent_of_json_key_order(self):
        value = document()
        self.assertEqual(mapping_digest(value), mapping_digest(dict(reversed(list(value.items())))))

    def test_resource_builder_passes_codebook_to_actual_font_seam(self):
        entries = [{"target": "中文", "text_type": "ui_label"}]
        config = {"font_mapping": "mapping.json", "font_pixel_size": 12,
                  "font_allowed_codes": {"first": 0xA4A1, "last": 0xA4FE}}
        pinned = {"文": 0xA4A1, "中": 0xA4A2}
        image = MagicMock()
        with patch("mysticnights.localization.parse_res") as parse, \
             patch("mysticnights.localization.retained_codes", return_value=set()), \
             patch("mysticnights.localization.build_font", side_effect=RuntimeError("font seam")) as build:
            parse.return_value.read.return_value = b"synthetic"
            with self.assertRaisesRegex(RuntimeError, "font seam"):
                localized_resources(image, {"entries": entries}, config, {"sha256": "0" * 64},
                                    Path("unused.ttf"), {}, existing_mapping=pinned)
            self.assertEqual(build.call_args.kwargs["existing_mapping"], pinned)
        with self.assertRaisesRegex(FontError, "was not supplied"):
            localized_resources(image, {"entries": entries}, config, {}, Path("unused.ttf"), {})


if __name__ == "__main__":
    unittest.main()
