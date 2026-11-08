"""Locale-neutral, read-only audits of persisted display bytes and room fields."""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import struct

from .font import encode_text
from .ps2_memory_card import MemoryCard
from .resources import parse_res


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> str:
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def runtime_display(data: bytes, mapping: dict, glyph_codes=None) -> str:
    """Mapped keys display locale glyphs; untouched keys retain original glyphs.

    FONT.FNT contains CP949 Hangul/Jamo, not every possible CP949 character.
    A malformed/missing key stays explicit rather than being silently dropped.
    """
    reverse = {code: char for char, code in mapping.items()}
    if len(reverse) != len(mapping):
        raise ValueError("Duplicate runtime font assignments")
    result, at = [], 0
    while at < len(data):
        lead = data[at]
        if lead == 0:
            raise ValueError("Unexpected NUL in visible saved label")
        if lead < 128:
            result.append(chr(lead) if 32 <= lead <= 126 else f"<control:{lead:02X}>")
            at += 1
            continue
        if at + 1 >= len(data):
            raise ValueError("Truncated saved glyph key")
        raw = data[at:at + 2]
        code = int.from_bytes(raw, "big")
        if glyph_codes is not None and code not in glyph_codes:
            result.append(f"<missing:{code:04X}>")
        elif code in reverse:
            result.append(reverse[code])
        else:
            try:
                result.append(raw.decode("cp949"))
            except UnicodeDecodeError:
                result.append(f"<unknown:{code:04X}>")
        at += 2
    return "".join(result)


def collect_history(rooms: list[dict], macro_fields: list[dict], manifests, original_sha256: str, locale: str) -> dict:
    """Freeze actual selected fields, not hypothetical encodings of new names.

    Absent fields in an old build retain their original CP949 bytes. Equal font
    maps can have different selected translations, so byte profiles deduplicate
    on both their selected room and macro payloads, not just the font table.
    """
    profiles, excluded, seen_maps = {}, [], set()
    for name, payload in manifests:
        value = json.loads(payload.decode("utf-8-sig"))
        mapping = value.get("font", {}).get("mapping") if isinstance(value, dict) else None
        if not mapping:
            excluded.append({"source": name, "reason": "not-a-font-build-manifest"})
            continue
        if (value.get("original", {}).get("sha256") != original_sha256 or value.get("locale") != locale):
            excluded.append({"source": name, "reason": "different-original-or-locale"})
            continue
        if not isinstance(mapping, dict) or any(type(code) is not int for code in mapping.values()):
            raise ValueError("Malformed historical glyph mapping")
        selected = {row["id"]: row for row in value.get("entries", [])}
        if len(selected) != len(value.get("entries", [])):
            raise ValueError("Duplicate historical selected field")
        cases = {}
        translated = {}
        for kind, fields in (("rooms", rooms), ("macros", macro_fields)):
            rows = []
            for field in fields:
                historical = selected.get(field["id"])
                if historical is not None:
                    if historical["source"] != field["source"] or historical["offset"] != field["offset"]:
                        raise ValueError("Historical room/macro source binding changed")
                    encoded = encode_text(historical["target"], mapping)
                    text = historical["target"]
                    mode = "translated"
                else:
                    encoded = field["source"].encode("cp949")
                    text = field["source"]
                    mode = "source-retained"
                rows.append({"id": field["id"], "hex": encoded.hex(), "text": text, "mode": mode})
            cases[kind] = rows
            translated[kind] = sum(r["mode"] == "translated" for r in rows)
        key = canonical(cases)
        map_hash = canonical(mapping)
        seen_maps.add(map_hash)
        record = profiles.setdefault(key, {"id": key[:16], **cases, "translated_fields": translated,
                                          "provenance": []})
        evidence = {"source": name, "manifest_sha256": digest(payload),
                    "font_mapping_sha256": map_hash, "font_glyphs": len(mapping)}
        normalized_name = name.replace("\\", "/").lower()
        evidence["context"] = ("controlled-test-fixture" if "/fixture/" in normalized_name
                               or "isolation" in normalized_name else "historical-build-snapshot")
        record["provenance"].append(evidence)
    if not profiles:
        raise ValueError("No supported historical build profiles")
    return {"format": "persisted-text-history", "version": 1, "locale": locale,
            "original_iso_sha256": original_sha256, "unique_glyph_tables": len(seen_maps),
            "profiles": sorted(profiles.values(), key=lambda r: r["id"]), "excluded_inputs": excluded}


def validate_history(history, rooms, macro_fields, original_sha256, locale):
    if (history.get("format") != "persisted-text-history" or history.get("version") != 1
            or history.get("locale") != locale or history.get("original_iso_sha256") != original_sha256):
        raise ValueError("Historical save-text registry binding mismatch")
    if not isinstance(history.get("profiles"), list) or not history["profiles"]:
        raise ValueError("Historical save-text registry has no profiles")
    seen = set()
    for profile in history["profiles"]:
        if profile["id"] in seen:
            raise ValueError("Duplicate historical profile")
        seen.add(profile["id"])
        for key, fields in (("rooms", rooms), ("macros", macro_fields)):
            rows = profile[key]
            if len(rows) != len(fields) or {r["id"] for r in rows} != {r["id"] for r in fields}:
                raise ValueError("Incomplete historical field closure")
            for row in rows:
                data = bytes.fromhex(row["hex"])
                if (not data or b"\0" in data or not isinstance(row.get("text"), str) or not row["text"]
                        or row["mode"] not in {"translated", "source-retained"}):
                    raise ValueError("Invalid historical persisted text bytes")


def require_saved_text_abi(history, entries, mapping, original_sha256, locale) -> dict:
    """Build gate for the independently frozen deployed byte baseline.

    A new codebook and its own manifest can agree while breaking every old save.
    The baseline below is deliberately independent of that current codebook.
    """
    if (history.get("format") != "persisted-text-history" or history.get("version") != 1
            or history.get("locale") != locale or history.get("original_iso_sha256") != original_sha256):
        raise ValueError("Persistent-text ABI source binding mismatch")
    baseline = [p for p in history.get("profiles", []) if p["id"] == history.get("compatibility_baseline")]
    if len(baseline) != 1:
        raise ValueError("Persistent-text ABI baseline missing or duplicated")
    by_id = {r["id"]: r for r in entries}
    counts = {}
    checked = set()
    for kind in ("rooms", "macros"):
        rows = baseline[0][kind]
        if not rows:
            raise ValueError("Empty persistent-text ABI field closure")
        counts[kind] = len(rows)
        for row in rows:
            key = row["id"]
            if key in checked or row["mode"] != "translated" or key not in by_id:
                raise ValueError("Missing/duplicate/untranslated persistent-text ABI field")
            checked.add(key)
            # Preserve what an old save meant, without freezing future wording.
            # A translation may be rephrased while old bytes still read as the
            # original, intelligible translated label.
            if encode_text(row["text"], mapping).hex() != row["hex"]:
                raise ValueError("Persistent-text ABI changed for " + key)
    return {"baseline": baseline[0]["id"], "registry_sha256": canonical(history),
            "checked_fields": counts, "assignments": "byte-identical"}


def history_index(history, fields: list[dict], key: str) -> dict:
    targets = {row["id"]: row["target"] for row in fields}
    result = defaultdict(lambda: {"targets": set(), "ids": set(), "profiles": set()})
    for profile in history["profiles"]:
        for row in profile[key]:
            entry = result[bytes.fromhex(row["hex"])]
            entry["targets"].add(row["text"] if row["mode"] == "translated" else targets[row["id"]])
            entry["ids"].add(row["id"])
            entry["profiles"].add(profile["id"])
    return result


def match_saved_text(raw: bytes, index: dict, mapping: dict, glyph_codes) -> dict:
    display = runtime_display(raw, mapping, glyph_codes)
    known = index.get(raw)
    if known is None:
        return {"status": "unknown-encoding-or-custom-text", "display": display, "hex": raw.hex()}
    targets = sorted(known["targets"])
    status = ("ambiguous-legacy-identity" if len(targets) != 1 else
              "compatible" if targets[0] == display else "display-mismatch")
    return {"status": status, "display": display, "expected": targets,
            "hex": raw.hex(), "matched_ids": sorted(known["ids"]), "profiles": sorted(known["profiles"])}


def terminated_slot(data: bytes) -> bytes:
    if b"\0" not in data:
        raise ValueError("Unterminated saved display field")
    # Unknown bytes after the first NUL are padding, not additional strings.
    return data.split(b"\0", 1)[0]


def audit_card(card: MemoryCard, layout: dict, rooms, macro_fields, history, mapping, glyph_codes) -> dict:
    if card.status == "unformatted":
        return {"status": "unformatted", "target_directories": 0, "slots": [], "macros": [], "raw_copies": []}
    prefix = "/" + layout["directory"]
    files = {entry.path: entry for entry in card.entries if not entry.directory and entry.path.startswith(prefix + "/")}
    directories = [entry for entry in card.entries if entry.directory and entry.path == prefix]
    report = {"status": "formatted", "filesystem_files": sum(not e.directory for e in card.entries),
              "filesystem_directories": sum(e.directory for e in card.entries),
              "deleted_directory_entries": len(card.deleted_entries), "target_directories": len(directories),
              "slots": [], "macros": [], "raw_copies": []}
    if not directories:
        return report
    head = layout["header"]
    path = prefix + "/" + head["filename"]
    if path not in files:
        raise ValueError("Target save directory lacks its header file")
    data = card.read(files[path])
    if len(data) != head["size"]:
        raise ValueError("Unsupported SAVEHEADER size")
    room_index = history_index(history, rooms, "rooms")
    for slot in range(head["slots"]):
        at = head["position_offset"] + slot * head["position_capacity"]
        raw = terminated_slot(data[at:at + head["position_capacity"]])
        seconds = struct.unpack_from("<Q", data, head["time_offset"] + slot * head["time_stride"])[0]
        save_path = prefix + "/" + layout["main_save"]["filename_pattern"].format(index=slot)
        payload = card.read(files[save_path]) if save_path in files else None
        if payload is not None and len(payload) != layout["main_save"]["size"]:
            raise ValueError("Unsupported main-save payload size")
        active = payload is not None and any(payload)
        result = {"slot": slot, "file": save_path, "play_time_seconds": seconds,
                  "payload_sha256": digest(payload) if payload is not None else None, "active": active}
        if not active:
            result["status"] = "empty" if not raw and not seconds else "inconsistent-header-without-payload"
        elif not raw:
            result["status"] = "active-save-without-room-label"
        else:
            result.update(match_saved_text(raw, room_index, mapping, glyph_codes))
            # Account for reserved flash-backup copies, not as extra save slots.
            needle, start = raw + b"\0", 0
            while True:
                where = card.data.find(needle, start)
                if where < 0:
                    break
                start = where + len(needle)
                report["raw_copies"].append({"slot": slot, "logical_offset": where,
                                              "classification": card.classify_offset(where)})
        report["slots"].append(result)
    macro = layout["macro"]
    macro_path = prefix + "/" + macro["filename"]
    if macro_path in files:
        data = card.read(files[macro_path])
        if len(data) != macro["size"]:
            raise ValueError("Unsupported saved macro payload size")
        index = history_index(history, macro_fields, "macros")
        for slot in range(macro["count"]):
            at = macro["string_offset"] + slot * macro["capacity"]
            raw = terminated_slot(data[at:at + macro["capacity"]])
            if raw:
                report["macros"].append({"index": slot, **match_saved_text(raw, index, mapping, glyph_codes)})
    return report


def audit_room_fields(image, manifest, rooms, reference_mapping, glyph_codes, *, saved_capacity=32) -> list[dict]:
    selected = {r["id"]: r for r in manifest["entries"]}
    grouped = defaultdict(list)
    for row in rooms:
        grouped[row["resource"]].append(row)
    result = []
    for resource, rows in sorted(grouped.items()):
        archive = parse_res(image.read(resource))
        for row in rows:
            recorded = selected.get(row["id"])
            if recorded is None or any(recorded[k] != row[k] for k in ("source", "source_sha256", "offset", "capacity", "target")):
                raise ValueError("Room catalogue/build source or target mismatch: " + row["id"])
            raw = archive.read(row["member"])[row["offset"]:row["offset"] + row["capacity"]]
            expected = encode_text(row["target"], manifest["font"]["mapping"])
            reference = encode_text(row["target"], reference_mapping)
            actual = runtime_display(reference, manifest["font"]["mapping"], glyph_codes)
            result.append({"id": row["id"], "source": row["source"], "target": row["target"],
                           "resource": resource, "member": row["member"],
                           "actual_field_hex": raw.hex(), "field_readback": raw == expected.ljust(row["capacity"], b"\0"),
                           "encoded_bytes": len(expected), "save_slot_capacity": saved_capacity,
                           "save_slot_fits": len(expected) < saved_capacity,
                           "reference_saved_hex": reference.hex(), "reference_display": actual,
                           "reference_compatible": actual == row["target"]})
    return result
