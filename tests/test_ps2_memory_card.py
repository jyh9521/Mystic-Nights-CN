"""Synthetic FAT/directory images; no game saves or original cards are fixtures."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mysticnights.ps2_memory_card import MemoryCard, MemoryCardError


def fixture(*, spare=True):
    data = bytearray(64 * 1024)
    data[:28] = b"Sony PS2 Memory Card Format "
    data[28:40] = b"1.2.0.0".ljust(12, b"\0")
    struct.pack_into("<3H", data, 0x28, 512, 2, 16)
    struct.pack_into("<6I", data, 0x30, 64, 3, 45, 0, 7, 6)
    struct.pack_into("<32I", data, 0x50, 1, *([0xFFFFFFFF] * 31))
    data[0x150] = 2
    struct.pack_into("<I", data, 1024, 2)
    def fat(c, v): struct.pack_into("<I", data, 2048 + 4 * c, v)
    for c in range(45): fat(c, 0x7FFFFFFF)
    for a, b in [(0, 1), (1, 0xFFFFFFFF), (2, 3), (3, 0xFFFFFFFF), (4, 6), (6, 0xFFFFFFFF)]:
        fat(a, b if b == 0xFFFFFFFF else 0x80000000 | b)
    def entry(cluster, index, name, mode, length, first):
        at = (3 + cluster) * 1024 + index * 512
        struct.pack_into("<HI", data, at, mode, 0)
        struct.pack_into("<I", data, at + 4, length)
        struct.pack_into("<I", data, at + 16, first)
        data[at + 64:at + 96] = name.encode().ljust(32, b"\0")
    entry(0, 0, ".", 0x8427, 4, 0)
    entry(0, 1, "..", 0x8427, 0, 0)
    entry(1, 0, "GAME", 0x8427, 3, 2)
    entry(1, 1, "DELETED", 0x0427, 0xFFFFFF00, 999999)
    entry(2, 0, ".", 0x8427, 0, 0)
    entry(2, 1, "..", 0x8427, 0, 0)
    entry(3, 0, "SAVE", 0x8497, 1400, 4)
    payload = bytes(i % 251 for i in range(1400))
    data[7 * 1024:8 * 1024] = payload[:1024]
    data[9 * 1024:9 * 1024 + 376] = payload[1024:]
    logical = bytes(data)
    raw = b"".join(logical[p:p + 512] + bytes([0xA5]) * 16 for p in range(0, len(logical), 512)) if spare else logical
    return raw, payload


class MemoryCardTests(unittest.TestCase):
    def test_noncontiguous_chain_and_deleted_entry_are_distinguished(self):
        raw, expected = fixture()
        card = MemoryCard(raw)
        self.assertEqual(card.status, "formatted")
        self.assertEqual([e.path for e in card.entries], ["/GAME", "/GAME/SAVE"])
        save = card.entries[1]
        self.assertEqual(save.clusters, (4, 6))
        self.assertEqual(card.read(save), expected)
        self.assertEqual(card.deleted_entries[0]["name"], "DELETED")
        self.assertEqual(card.raw, raw)
        self.assertEqual(card.classify_offset(7 * 1024 + 8), "allocated-file:/GAME/SAVE")
        self.assertEqual(card.classify_offset(7 * 16 * 512 + 4), "reserved-backup-block")

    def test_data_only_and_spare_bytes_have_identical_file_contents(self):
        first = MemoryCard(fixture(spare=False)[0])
        second = MemoryCard(fixture()[0])
        self.assertEqual(first.read(first.entries[1]), second.read(second.entries[1]))

    def test_erased_cards_are_not_reported_as_formatted_empty_cards(self):
        for value in (0, 255):
            card = MemoryCard(bytes([value]) * (64 * 1056))
            self.assertEqual(card.status, "unformatted")
            self.assertEqual(card.entries, [])

    def test_bad_geometry_truncation_or_non_card_rejected(self):
        raw, _ = fixture(spare=False)
        for altered in (raw[:-1], b"BAD!" + raw[4:], raw + b"\0"):
            with self.assertRaises(MemoryCardError): MemoryCard(altered)
        altered = bytearray(raw)
        struct.pack_into("<H", altered, 0x28, 256)
        with self.assertRaises(MemoryCardError): MemoryCard(bytes(altered))

    def test_cyclic_free_or_out_of_bounds_fat_chain_rejected(self):
        raw, _ = fixture(spare=False)
        for value in (0x80000004, 0x8000FFFF, 0x7FFFFFFF):
            altered = bytearray(raw)
            struct.pack_into("<I", altered, 2048 + 4 * 4, value)
            with self.assertRaises(MemoryCardError): MemoryCard(bytes(altered))

    def test_bad_file_size_or_metadata_pointer_rejected(self):
        raw, _ = fixture(spare=False)
        for offset, value in ((6 * 1024 + 4, 9000), (1024, 50), (0x50, 50)):
            altered = bytearray(raw)
            struct.pack_into("<I", altered, offset, value)
            with self.assertRaises(MemoryCardError): MemoryCard(bytes(altered))


if __name__ == "__main__": unittest.main()
