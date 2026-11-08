"""Transaction/release-gate tests use no game, font or emulator input."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_locale


class BuildCliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.output = self.root / "output"
        locale = self.root / "locales/xx"
        locale.mkdir(parents=True)
        (self.root / "assets").mkdir()
        self.write("locales/xx/config.json", {"locale": "xx", "translations": "poc.json", "font_spec": "assets/font.json",
                                             "font_pixel_size": 13})
        self.write("locales/xx/poc.json", {"locale": "xx", "profile": "poc", "entries": [
            {"id": "SAMPLE@00000010", "resource": "SAMPLE", "offset": 16, "capacity": 5,
             "kind": "elf", "role": "display", "status": "draft", "text_type": "ui_label", "source": "Text", "target": "Test"}]})
        self.write("assets/game-version.json", {"iso": {"size": 16, "sha256": "0" * 64}})
        self.write("assets/elf-text-slots.json", {})
        self.write("assets/font.json", {"name": "Synthetic", "filename": "fixture.otf"})

    def tearDown(self):
        self.temporary.cleanup()

    def write(self, relative, value):
        (self.root / relative).write_text(json.dumps(value), encoding="utf-8")

    def test_patch_failure_removes_only_transaction(self):
        original = self.root / "original.iso"
        original.write_bytes(b"original")
        font = SimpleNamespace(font_sha256="1" * 64, mapping={}, fnt=b"", textures={})
        def write_iso(source, output, replacements, **kwargs):
            output.write_bytes(b"synthetic")
            return {"size": 16, "sha256": "2" * 64, "replacements": []}
        args = ["build_locale.py", "--iso", str(original), "--locale", "xx", "--output", str(self.output)]
        with patch.object(build_locale, "ROOT", self.root), patch.object(sys, "argv", args), \
             patch.object(build_locale, "verify_original", return_value=object()), \
             patch.object(build_locale, "localized_resources", return_value=({}, font, [])), \
             patch.object(build_locale, "replace_files", side_effect=write_iso), \
             patch.object(build_locale, "build_patch", side_effect=OSError("injected patch failure")):
            with self.assertRaisesRegex(OSError, "injected"):
                build_locale.main()
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob(".output-*")), [])
        self.assertEqual(original.read_bytes(), b"original")

    def test_release_gate_precedes_output(self):
        args = ["build_locale.py", "--iso", "unused.iso", "--release", "--output", str(self.output)]
        with patch.object(sys, "argv", args), patch("sys.stderr"):
            with self.assertRaises(SystemExit) as result:
                build_locale.main()
        self.assertEqual(result.exception.code, 2)
        self.assertFalse(self.output.exists())

    def test_persistent_mapping_is_passed_to_resource_builder(self):
        """A new character must not renumber names already written in saves."""
        config_path = self.root / "locales/xx/config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["font_mapping"] = "font-mapping.json"
        self.write("locales/xx/config.json", config)
        document = {"format": "persistent-font-mapping", "version": 1, "locale": "xx",
                    "original_iso_sha256": "0" * 64, "mapping": {"中": 0xA4A1}}
        self.write("locales/xx/font-mapping.json", document)
        args = ["build_locale.py", "--iso", "sample.iso", "--locale", "xx",
                "--output", str(self.output)]
        with patch.object(build_locale, "ROOT", self.root), patch.object(sys, "argv", args), \
             patch.object(build_locale, "verify_original", return_value=object()), \
             patch.object(build_locale, "localized_resources", side_effect=RuntimeError("stop after font seam")) as build:
            with self.assertRaisesRegex(RuntimeError, "stop after font seam"):
                build_locale.main()
        self.assertEqual(build.call_args.kwargs.get("existing_mapping"), document["mapping"])

    def test_saved_text_abi_gate_precedes_iso_publication(self):
        config_path = self.root / "locales/xx/config.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        config["save_text_history"] = "history.json"
        self.write("locales/xx/config.json", config)
        self.write("locales/xx/history.json", {"fixture": "historical bytes"})
        self.write("assets/save-data-layout.json", {"macro": {"default_field_ids": []}})
        font = SimpleNamespace(mapping={"中": 0xA4A1})
        args = ["build_locale.py", "--iso", "sample.iso", "--locale", "xx",
                "--output", str(self.output)]
        with patch.object(build_locale, "ROOT", self.root), patch.object(sys, "argv", args), \
             patch.object(build_locale, "verify_original", return_value=object()), \
             patch.object(build_locale, "localized_resources", return_value=({}, font, [])), \
             patch("mysticnights.save_audit.validate_history"), \
             patch("mysticnights.save_audit.require_saved_text_abi", side_effect=ValueError("ABI changed")) as gate, \
             patch.object(build_locale, "replace_files") as publish:
            with self.assertRaisesRegex(ValueError, "ABI changed"):
                build_locale.main()
        self.assertEqual(gate.call_args.args[2], font.mapping)
        publish.assert_not_called()
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
