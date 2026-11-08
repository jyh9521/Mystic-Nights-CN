"""Read-only PS2 memory-card filesystem inventory (never repairs or writes ECC).

Independently implemented from the public filesystem description retained by
PCSX2 v2.9.155, originally authored for mymc by Ross Ridge. Directory/FAT
membership is authoritative here; raw string occurrences are not save files.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct


class MemoryCardError(ValueError):
    pass


@dataclass(frozen=True)
class CardEntry:
    path: str
    mode: int
    length: int
    first_cluster: int
    clusters: tuple[int, ...]
    directory: bool
    directory_entry_offset: int


class MemoryCard:
    """An immutable byte snapshot; both data-only and data+spare images work."""

    def __init__(self, raw: bytes):
        if not isinstance(raw, bytes) or not 1024 <= len(raw) <= 256 * 1024 * 1024:
            raise MemoryCardError("Unexpected memory-card image size/type")
        self.raw = raw
        self.sha256 = hashlib.sha256(raw).hexdigest()
        self.entries: list[CardEntry] = []
        self.deleted_entries: list[dict] = []
        self.backup_ranges: list[tuple[int, int]] = []
        self._owners: dict[int, str] = {}
        if (len(raw) % 512 == 0 or len(raw) % 528 == 0) and (raw == b"\xff" * len(raw) or raw == b"\0" * len(raw)):
            self.status = "unformatted"
            self.data = b""
            return
        if raw[:28] != b"Sony PS2 Memory Card Format ":
            raise MemoryCardError("Not a supported PS2 memory-card filesystem")
        self.status = "formatted"
        self.page_size, self.pages_per_cluster, self.pages_per_block = struct.unpack_from("<3H", raw, 0x28)
        if ((self.page_size, self.pages_per_cluster) not in {(512, 1), (512, 2), (1024, 1)}
                or not 1 <= self.pages_per_block <= 16 or raw[0x150] != 2):
            raise MemoryCardError("Unsupported PS2 card geometry/type")
        self.cluster_size = self.page_size * self.pages_per_cluster
        self.cluster_count, self.alloc_offset, self.alloc_end, self.root_cluster = struct.unpack_from("<4I", raw, 0x30)
        logical_size = self.cluster_count * self.cluster_size
        page_count = self.cluster_count * self.pages_per_cluster
        spare = self.page_size // 32
        if len(raw) == logical_size:
            self.data, self.spare_size = raw, 0
        elif len(raw) == page_count * (self.page_size + spare):
            self.data = b"".join(raw[p:p + self.page_size] for p in range(0, len(raw), self.page_size + spare))
            self.spare_size = spare
        else:
            raise MemoryCardError("Card length disagrees with its declared geometry")
        if (not 0 < self.alloc_offset < self.cluster_count or not 0 < self.alloc_end <= self.cluster_count - self.alloc_offset
                or self.root_cluster != 0):
            raise MemoryCardError("Invalid PS2 allocation bounds/root")
        self.indirect = struct.unpack_from("<32I", self.data, 0x50)
        for block in struct.unpack_from("<2I", self.data, 0x40):
            begin = block * self.pages_per_block * self.page_size
            end = begin + self.pages_per_block * self.page_size
            if end > len(self.data):
                raise MemoryCardError("Backup block outside card")
            self.backup_ranges.append((begin, end))
        root_start = (self.alloc_offset + self.root_cluster) * self.cluster_size
        mode, count, _cluster, name = self._directory_entry(root_start)
        if name != "." or not mode & 0x8000 or not mode & 0x20:
            raise MemoryCardError("Invalid root directory dot entry")
        self._walk(self.root_cluster, count, "", 0)

    def _u32(self, offset: int) -> int:
        if not 0 <= offset <= len(self.data) - 4:
            raise MemoryCardError("Card word read outside image")
        return struct.unpack_from("<I", self.data, offset)[0]

    def _physical_cluster(self, cluster: int) -> int:
        # FAT metadata is addressed absolutely and must not use alloc_offset.
        if not 0 < cluster < self.alloc_offset:
            raise MemoryCardError("FAT metadata outside reserved cluster area")
        return cluster * self.cluster_size

    def _fat(self, cluster: int) -> int:
        per_cluster = self.cluster_size // 4
        table_index, offset = divmod(cluster, per_cluster)
        indirect_index, indirect_offset = divmod(table_index, per_cluster)
        if indirect_index >= len(self.indirect):
            raise MemoryCardError("FAT index exceeds indirect table")
        indirect = self._physical_cluster(self.indirect[indirect_index])
        table = self._physical_cluster(self._u32(indirect + 4 * indirect_offset))
        return self._u32(table + 4 * offset)

    def _chain(self, cluster: int, owner: str) -> tuple[int, ...]:
        result, seen = [], set()
        while cluster != 0xFFFFFFFF:
            if not 0 <= cluster < self.alloc_end or cluster in seen:
                raise MemoryCardError("Out-of-range or cyclic FAT chain")
            if cluster in self._owners:
                raise MemoryCardError("Cross-linked memory-card files/directories")
            seen.add(cluster)
            self._owners[cluster] = owner
            result.append(cluster)
            value = self._fat(cluster)
            if not value & 0x80000000:
                raise MemoryCardError("Allocated entry references a free FAT cluster")
            cluster = 0xFFFFFFFF if value == 0xFFFFFFFF else value & 0x7FFFFFFF
        return tuple(result)

    def _directory_entry(self, offset: int):
        if not 0 <= offset <= len(self.data) - 512:
            raise MemoryCardError("Directory entry outside image")
        mode = struct.unpack_from("<H", self.data, offset)[0]
        length, cluster = self._u32(offset + 4), self._u32(offset + 0x10)
        raw_name = self.data[offset + 0x40:offset + 0x60]
        if b"\0" not in raw_name:
            raise MemoryCardError("Unterminated memory-card filename")
        name = raw_name.split(b"\0", 1)[0].decode("ascii", errors="surrogateescape")
        if "/" in name or "\\" in name:
            raise MemoryCardError("Invalid memory-card path component")
        return mode, length, cluster, name

    def _walk(self, cluster: int, count: int, parent: str, depth: int):
        if depth > 64 or not 2 <= count <= self.alloc_end * self.cluster_size // 512:
            raise MemoryCardError("Invalid directory depth/entry count")
        chain = self._chain(cluster, parent or "/")
        if count * 512 > len(chain) * self.cluster_size:
            raise MemoryCardError("Directory length exceeds FAT chain")
        offsets = [(self.alloc_offset + c) * self.cluster_size + p
                   for c in chain for p in range(0, self.cluster_size, 512)]
        names = set()
        for index, offset in enumerate(offsets[:count]):
            mode, length, first, name = self._directory_entry(offset)
            if index < 2:
                if name != ("." if index == 0 else ".."):
                    raise MemoryCardError("Missing directory dot entries")
                continue
            if not mode & 0x8000:
                self.deleted_entries.append({"parent": parent or "/", "name": name,
                                             "directory_entry_offset": offset})
                continue
            if not name or name in {".", ".."} or name in names or (mode & 0x30) not in {0x10, 0x20}:
                raise MemoryCardError("Invalid/duplicate active directory entry")
            names.add(name)
            path = parent + "/" + name
            directory = bool(mode & 0x20)
            if directory:
                entry = CardEntry(path, mode, length, first, (), True, offset)
                self.entries.append(entry)
                self._walk(first, length, path, depth + 1)
            else:
                clusters = self._chain(first, path) if length else ()
                if length > len(clusters) * self.cluster_size:
                    raise MemoryCardError("File length exceeds FAT chain")
                self.entries.append(CardEntry(path, mode, length, first, clusters, False, offset))

    def read(self, entry: CardEntry) -> bytes:
        if entry.directory or entry not in self.entries:
            raise MemoryCardError("Not a file in this card snapshot")
        return b"".join(self.data[(self.alloc_offset + c) * self.cluster_size:
                                  (self.alloc_offset + c + 1) * self.cluster_size]
                        for c in entry.clusters)[:entry.length]

    def logical_extents(self, entry: CardEntry) -> list[tuple[int, int]]:
        left, result = entry.length, []
        for cluster in entry.clusters:
            start = (self.alloc_offset + cluster) * self.cluster_size
            size = min(left, self.cluster_size)
            result.append((start, start + size))
            left -= size
        return result

    def classify_offset(self, offset: int) -> str:
        for entry in self.entries:
            if not entry.directory and any(start <= offset < end for start, end in self.logical_extents(entry)):
                return "allocated-file:" + entry.path
        if any(start <= offset < end for start, end in self.backup_ranges):
            return "reserved-backup-block"
        return "unreferenced-or-metadata"
