"""Persistent, locale-owned glyph assignments form part of the save-data ABI.

The game can persist encoded display names, not Unicode text. A codebook must
therefore survive text additions/removals; builds never silently renumber it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from .font import FontError


def validate_font_mapping(document: dict, *, locale: str, original_iso_sha256: str) -> dict[str, int]:
    if (not isinstance(document, dict)
            or document.get("format") != "persistent-font-mapping"
            or type(document.get("version")) is not int or document["version"] != 1
            or document.get("locale") != locale
            or not isinstance(locale, str) or not re.fullmatch(r"[A-Za-z0-9-]+", locale)
            or not isinstance(original_iso_sha256, str)
            or not re.fullmatch(r"[0-9a-f]{64}", original_iso_sha256)
            or document.get("original_iso_sha256") != original_iso_sha256):
        raise FontError("Persistent font mapping schema/locale/original ISO mismatch")
    mapping = document.get("mapping")
    if not isinstance(mapping, dict) or not mapping:
        raise FontError("Persistent font mapping is empty or malformed")
    for char, code in mapping.items():
        if (not isinstance(char, str) or len(char) != 1 or ord(char) < 128
                or 0xD800 <= ord(char) <= 0xDFFF
                or type(code) is not int or not 0x8001 <= code <= 0xFFFF or not code & 0xFF):
            raise FontError("Invalid persistent font assignment")
    if len(mapping) != len(set(mapping.values())):
        raise FontError("Duplicate persistent font code")
    # FNT membership, allowed ranges and retained-source protection are checked
    # again by allocate_codes against the actual original font at build time.
    return dict(mapping)


def mapping_digest(document: dict) -> str:
    encoded = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FontError("Duplicate persistent font JSON key")
        result[key] = value
    return result


def read_font_mapping(path: Path, *, locale: str, original_iso_sha256: str) -> dict:
    document = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs)
    validate_font_mapping(document, locale=locale, original_iso_sha256=original_iso_sha256)
    return document


def configured_font_mapping(locale_dir: Path, config: dict, version: dict) -> dict | None:
    if "font_mapping" not in config:
        return None
    name = config["font_mapping"]
    if not isinstance(name, str) or not name:
        raise FontError("Invalid persistent font mapping path")
    relative = Path(name)
    root = locale_dir.resolve()
    path = (root / relative).resolve()
    if relative.is_absolute() or ".." in relative.parts or not path.is_relative_to(root):
        raise FontError("Persistent font mapping escapes locale directory")
    return read_font_mapping(path, locale=config["locale"], original_iso_sha256=version["iso"]["sha256"])


def require_mapping_coverage(texts, mapping) -> None:
    missing = sorted({c for text in texts for c in text if ord(c) >= 128} - mapping.keys())
    if missing:
        raise FontError("Persistent font mapping missing characters: " + "".join(missing)
                        + "; append assignments explicitly before building")
