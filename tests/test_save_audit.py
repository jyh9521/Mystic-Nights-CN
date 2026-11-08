"""Persisted ABI and slot audits using synthetic fields/cards, plus locale closure."""
import copy
import json
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mysticnights.save_audit import (collect_history, validate_history, history_index,
                                    match_saved_text, require_saved_text_abi, runtime_display,
                                    terminated_slot, audit_card)


def fields():
    room = {"id": "ROOM@01", "offset": 1, "source": "방", "target": "中文"}
    macro = {"id": "ELF@02", "offset": 2, "source": "가", "target": "中"}
    return [room], [macro]


def sample_history():
    rooms, macros = fields()
    mapping = {"中": 0xA4A1, "文": 0xA4A2}
    def manifest(selected):
        return {"original": {"sha256": "1" * 64}, "locale": "xx",
                "font": {"mapping": mapping}, "entries": selected}
    history = collect_history(rooms, macros,
                              [("old.json", json.dumps(manifest([])).encode()),
                               ("new.json", json.dumps(manifest(rooms + macros)).encode())], "1" * 64, "xx")
    history["compatibility_baseline"] = next(p["id"] for p in history["profiles"] if p["translated_fields"]["rooms"])
    return rooms, macros, mapping, history


class SaveAuditTests(unittest.TestCase):
    def test_runtime_mapping_falls_back_only_to_retained_source_glyphs(self):
        self.assertEqual(runtime_display(bytes.fromhex("a4a1b0a1"), {"中": 0xA4A1}, {0xA4A1, 0xB0A1}), "中가")
        self.assertEqual(runtime_display(bytes.fromhex("b0a1"), {}, set()), "<missing:B0A1>")
        with self.assertRaises(ValueError): runtime_display(b"\xa4", {})
        with self.assertRaises(ValueError): runtime_display(b"\0", {})

    def test_history_uses_actual_untranslated_source_when_room_was_not_selected(self):
        rooms, macros, mapping, history = sample_history()
        validate_history(history, rooms, macros, "1" * 64, "xx")
        source = next(p for p in history["profiles"] if not p["translated_fields"]["rooms"])
        self.assertEqual(source["rooms"][0]["hex"], "방".encode("cp949").hex())
        translated = next(p for p in history["profiles"] if p["translated_fields"]["rooms"])
        self.assertEqual(translated["rooms"][0]["hex"], "a4a1a4a2")

    def test_missing_field_closure_and_wrong_disc_rejected(self):
        rooms, macros, mapping, history = sample_history()
        bad = copy.deepcopy(history)
        bad["profiles"][0]["rooms"] = []
        with self.assertRaises(ValueError): validate_history(bad, rooms, macros, "1" * 64, "xx")
        with self.assertRaises(ValueError): validate_history(history, rooms, macros, "2" * 64, "xx")

    def test_unknown_or_ambiguous_saved_label_is_not_guessed(self):
        rooms, macros, mapping, history = sample_history()
        index = history_index(history, rooms, "rooms")
        self.assertEqual(match_saved_text(bytes.fromhex("a4a1a4a2"), index, mapping, set(mapping.values()))["status"], "compatible")
        self.assertEqual(match_saved_text(b"custom", index, mapping, set())["status"], "unknown-encoding-or-custom-text")
        index[b"same"] = {"targets": {"中文", "文中"}, "ids": {"r1", "r2"}, "profiles": {"v1"}}
        self.assertEqual(match_saved_text(b"same", index, mapping, set())["status"], "ambiguous-legacy-identity")

    def test_abi_gate_detects_reallocation_even_when_new_codebook_is_self_consistent(self):
        rooms, macros, mapping, history = sample_history()
        self.assertEqual(require_saved_text_abi(history, rooms + macros, mapping, "1" * 64, "xx")["checked_fields"],
                         {"rooms": 1, "macros": 1})
        with self.assertRaisesRegex(ValueError, "ABI changed"):
            require_saved_text_abi(history, rooms + macros, {"中": 0xA4A2, "文": 0xA4A1}, "1" * 64, "xx")

    def test_abi_gate_preserves_old_meaning_without_freezing_future_translation_wording(self):
        rooms, macros, mapping, history = sample_history()
        changed = [{**rooms[0], "target": "文中"}] + macros
        result = require_saved_text_abi(history, changed, mapping, "1" * 64, "xx")
        self.assertEqual(result["assignments"], "byte-identical")

    def test_registry_locks_every_room_and_default_macro_not_only_reported_sample(self):
        locale = ROOT / "locales/zh-CN"
        history = json.loads((locale / "save-text-history.json").read_text(encoding="utf-8"))
        mapping = json.loads((locale / "font-mapping.json").read_text(encoding="utf-8"))["mapping"]
        rooms = json.loads((locale / "text/other.json").read_text(encoding="utf-8"))["entries"]
        catalogue = json.loads((locale / "text/interface.json").read_text(encoding="utf-8"))["entries"]
        ids = json.loads((ROOT / "assets/save-data-layout.json").read_text(encoding="utf-8"))["macro"]["default_field_ids"]
        macros = [next(r for r in catalogue if r["id"] == key) for key in ids]
        validate_history(history, rooms, macros, history["original_iso_sha256"], "zh-CN")
        result = require_saved_text_abi(history, rooms + macros, mapping, history["original_iso_sha256"], "zh-CN")
        self.assertEqual(result["checked_fields"], {"rooms": 142, "macros": 20})

    def test_nul_padding_is_not_a_second_name(self):
        self.assertEqual(terminated_slot(b"abc\0old bytes"), b"abc")
        with self.assertRaises(ValueError): terminated_slot(b"no terminator")

    def test_actual_slots_differ_from_empty_placeholders_and_raw_backup_copies(self):
        rooms, macros, mapping, history = sample_history()
        layout = {"directory": "GAME", "header": {"filename": "HEADER", "size": 80, "slots": 2,
                  "time_offset": 0, "time_stride": 8, "position_offset": 16, "position_capacity": 32},
                  "main_save": {"filename_pattern": "DATA{index:02d}", "size": 8},
                  "macro": {"filename": "MACRO", "size": 16, "count": 1, "capacity": 8, "string_offset": 0}}
        header = bytearray(80)
        struct.pack_into("<Q", header, 0, 1045)
        header[16:20] = bytes.fromhex("a4a1a4a2")
        payloads = {"/GAME/HEADER": bytes(header), "/GAME/DATA00": b"active00", "/GAME/DATA01": bytes(8),
                    "/GAME/MACRO": "가".encode("cp949").ljust(16, b"\0")}
        entries = [SimpleNamespace(path="/GAME", directory=True)] + [SimpleNamespace(path=p, directory=False) for p in payloads]
        class Card:
            status = "formatted"
            deleted_entries = []
            data = bytes(header) + b"backup" + bytes.fromhex("a4a1a4a2") + b"\0"
            def read(self, entry): return payloads[entry.path]
            def classify_offset(self, offset): return "allocated-file:/GAME/HEADER" if offset < 80 else "reserved-backup-block"
        card = Card()
        card.entries = entries
        result = audit_card(card, layout, rooms, macros, history, mapping, set(mapping.values()) | {0xB0A1})
        self.assertEqual([s["status"] for s in result["slots"]], ["compatible", "empty"])
        self.assertEqual(len(result["raw_copies"]), 2)
        self.assertEqual(result["raw_copies"][1]["classification"], "reserved-backup-block")
        self.assertEqual(result["macros"][0]["status"], "display-mismatch")
        self.assertEqual(len([s for s in result["slots"] if s["active"]]), 1)


if __name__ == "__main__": unittest.main()
