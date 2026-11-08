#!/usr/bin/env python3
"""Audit real card slots, historical byte profiles and every installed room name.

This is read-only for ISOs, cards, profiles and installed textures. It emits a
new self-contained report directory and never launches the game/emulator.
"""
import argparse
import csv
import html
import json
from pathlib import Path
import re
import sys
import tempfile

from _bootstrap import ROOT
from mysticnights.font import parse_fnt, render_preview
from mysticnights.font_mapping import read_font_mapping
from mysticnights.iso9660 import IsoImage, sha256_file
from mysticnights.ps2_memory_card import MemoryCard, MemoryCardError
from mysticnights.resources import parse_res
from mysticnights.save_audit import (audit_card, audit_room_fields, digest, runtime_display,
                                    validate_history)


def check_hd(package, profile, iso_identity, textures):
    from PIL import Image
    from mysticnights.hd_font import tim2_replacement_identity
    from mysticnights.texture_install import profile_textures
    metadata = json.loads((package / "hd-font-manifest.json").read_text(encoding="utf-8"))
    if metadata["source_iso"] != iso_identity:
        raise ValueError("HD font and audited ISO belong to different builds")
    _root, folder = profile_textures(profile)
    if len(metadata["textures"]) != len(textures):
        raise ValueError("Incomplete HD font page closure")
    seen = set()
    for row in metadata["textures"]:
        member = row["source_member"]
        if member in seen or member not in textures:
            raise ValueError("Duplicate/unknown HD font member")
        seen.add(member)
        key = tim2_replacement_identity(textures[member])
        if key["filename"] != row["filename"]:
            raise ValueError("HD font key does not match the actual native page")
        path = (folder / row["path"]).resolve()
        if not path.is_relative_to(folder.resolve()) or sha256_file(path) != row["png"]["sha256"]:
            raise ValueError("Installed HD font page differs from its exact-key package")
        with Image.open(path) as image:
            image.load()
            if image.mode != "RGBA" or image.size != (row["png"]["width"], row["png"]["height"]):
                raise ValueError("Installed HD font PNG profile differs")
    return {"pages": len(seen), "native_keys": "exact", "installed_files": "exact",
            "textures_directory": str(folder), "game_executed": False}


def render_html(report, output, fnt, textures, mapping, previews):
    from PIL import Image
    esc = lambda value: html.escape(str(value), quote=True)
    parts = ['<!doctype html><meta charset="utf-8"><title>旧存档与房间名复核</title>',
             '<style>body{font:16px system-ui;background:#131b20;color:#e4ebed;margin:30px}table{border-collapse:collapse;width:100%;margin:20px 0}td,th{border:1px solid #52616b;padding:8px;text-align:left}code{word-break:break-all}img{max-width:100%;image-rendering:pixelated}small{color:#a5bac5}.bad{color:#ffb29e}.ok{color:#9ad6ac}</style>',
             '<h1>旧存档与全部房间名复核</h1>',
             '<p>只读离线检查；有效目录/FAT成员、空槽和备份块残留分别计数。字形预览来自实际 ISO 图集，不是游戏截图。</p>',
             '<pre>' + esc(json.dumps(report["summary"], ensure_ascii=False, indent=2)) + '</pre>',
             '<h2>实际卡槽</h2><table><tr><th>卡文件</th><th>状态</th><th>目标目录</th><th>活跃/空槽</th></tr>']
    for card in report["cards"]:
        slots = card.get("slots", [])
        parts.append('<tr><td>' + esc(Path(card["path"]).name) + '</td><td>' + esc(card["status"])
                     + '</td><td>' + esc(card.get("target_directories", 0)) + '</td><td>'
                     + esc(sum(s.get("active", False) for s in slots)) + '/' + esc(sum(s["status"] == "empty" for s in slots)) + '</td></tr>')
    parts += ['</table><h2>实际存档字段</h2><table><tr><th>卡/槽</th><th>类型</th><th>当前显示</th><th>期望</th><th>判定</th></tr>']
    for card in report["cards"]:
        for kind, fields in (("房间", card.get("slots", [])), ("快捷语", card.get("macros", []))):
            for field in fields:
                if field["status"] == "empty":
                    continue
                parts.append('<tr><td>' + esc(Path(card["path"]).name) + '/' + esc(field.get("slot", field.get("index")))
                             + '</td><td>' + kind + '</td><td>' + esc(field.get("display", "")) + '</td><td>'
                             + esc(' / '.join(field.get("expected", []))) + '</td><td>' + esc(field["status"]) + '</td></tr>')
    parts += ['</table><h2>历史编码族（不代表对应旧存档目前存在）</h2><table><tr><th>族</th><th>已译房间</th><th>不兼容房间字节</th><th>不兼容快捷语</th></tr>']
    for row in report["historical_matrix"]:
        parts.append('<tr><td>' + esc(row["id"]) + '</td><td>' + esc(row["translated_rooms"]) + '</td><td>'
                     + esc(row["room_display_mismatches"]) + '</td><td>' + esc(row["macro_display_mismatches"]) + '</td></tr>')
    parts += ['</table><h2>全部房间：实装字段与旧字节回放</h2><table><tr><th>ID</th><th>目标</th><th>原生字段</th><th>固定码本旧字节当前显示</th><th>实际图集预览</th></tr>']
    for index, row in enumerate(report["rooms"]):
        picture = ""
        if previews:
            pixels = render_preview(fnt, textures, row["target"], mapping, scale=4)
            background = Image.new("RGBA", pixels.size, (20, 30, 36, 255))
            background.alpha_composite(pixels)
            path = output / "previews" / f"room-{index:03d}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            background.convert("RGB").save(path)
            with Image.open(path) as reopened:
                reopened.load()
                if reopened.size != pixels.size:
                    raise AssertionError("Room preview readback mismatch")
            picture = '<img alt="native atlas" src="previews/' + path.name + '">'
        parts.append('<tr><td><small>' + esc(row["id"]) + '</small></td><td>' + esc(row["target"])
                     + '</td><td>' + esc(row["field_readback"]) + '</td><td>' + esc(row["reference_display"])
                     + '</td><td>' + picture + '</td></tr>')
    parts += ['</table><p>原始卡镜像、ISO、安装配置与纹理均保持。此报告不将离线通过等同于游戏内读档成功。</p>']
    content = '\n'.join(parts)
    (output / "index.html").write_text(content, encoding="utf-8")
    if (output / "index.html").read_text(encoding="utf-8") != content:
        raise AssertionError("HTML report readback differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locale", default="zh-CN")
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--card", action="append", default=[], type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--previews", action="store_true")
    parser.add_argument("--hd-package", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--fail-on-room-issues", action="store_true")
    parser.add_argument("--fail-on-any-issues", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9-]+", args.locale) or args.output.exists():
        raise ValueError("Invalid locale or existing report output")
    if bool(args.hd_package) != bool(args.profile):
        parser.error("HD package and profile must be supplied together")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    version = json.loads((ROOT / "assets/game-version.json").read_text(encoding="utf-8"))
    if manifest["locale"] != args.locale or manifest["original"] != version["iso"]:
        raise ValueError("Unsupported build/locale/original disc")
    if sha256_file(args.iso) != manifest["modified"]["sha256"]:
        raise ValueError("Actual audited ISO differs from build manifest")
    locale = ROOT / "locales" / args.locale
    config = json.loads((locale / "config.json").read_text(encoding="utf-8"))
    reference = read_font_mapping(locale / config["font_mapping"], locale=args.locale,
                                  original_iso_sha256=version["iso"]["sha256"])["mapping"]
    rooms = json.loads((locale / "text/other.json").read_text(encoding="utf-8"))["entries"]
    layout = json.loads((ROOT / "assets/save-data-layout.json").read_text(encoding="utf-8"))
    if layout["original_iso_sha256"] != version["iso"]["sha256"]:
        raise ValueError("Save-layout source version mismatch")
    image = IsoImage(args.iso)
    elf = image.read("SCKA_200.55")
    for anchor in layout["anchors"]:
        expected = bytes.fromhex(anchor["expected_hex"])
        if elf[anchor["offset"]:anchor["offset"] + len(expected)] != expected:
            raise ValueError("Save-layout source anchor mismatch: " + anchor["name"])
    selected = {r["id"]: r for r in manifest["entries"]}
    macro_fields = [selected[key] for key in layout["macro"]["default_field_ids"]]
    history_path = args.history or locale / "save-text-history.json"
    history = json.loads(history_path.read_text(encoding="utf-8"))
    validate_history(history, rooms, macro_fields, version["iso"]["sha256"], args.locale)
    system = parse_res(image.read("RES/SYSTEM.RES"))
    fnt = system.read("FONT.FNT")
    glyph_codes = {g.code for g in parse_fnt(fnt)}
    textures = {f"FONT_{i}.TM2": system.read(f"FONT_{i}.TM2") for i in range(1, 9)}
    mapping = manifest["font"]["mapping"]
    room_results = audit_room_fields(image, manifest, rooms, reference, glyph_codes,
                                     saved_capacity=layout["header"]["position_capacity"])
    cards = []
    for path in args.card:
        raw = path.read_bytes()
        try:
            card = MemoryCard(raw)
            result = audit_card(card, layout, rooms, macro_fields, history, mapping, glyph_codes)
        except (MemoryCardError, ValueError) as exc:
            result = {"status": "parse-error", "error": str(exc), "slots": [], "macros": []}
        result.update(path=str(path.resolve()), size=len(raw), sha256=digest(raw))
        if sha256_file(path) != result["sha256"]:
            raise ValueError("Memory card changed during read-only audit")
        cards.append(result)
    current_targets = {r["id"]: r["target"] for r in rooms + macro_fields}
    matrix = []
    for profile in history["profiles"]:
        record = {"id": profile["id"], "translated_rooms": profile["translated_fields"]["rooms"],
                  "room_display_mismatches": 0, "macro_display_mismatches": 0,
                  "glyph_counts": sorted({p["font_glyphs"] for p in profile["provenance"]}),
                  "evidence_contexts": sorted({p["context"] for p in profile["provenance"]})}
        for kind, counter in (("rooms", "room_display_mismatches"), ("macros", "macro_display_mismatches")):
            record[counter] = sum(runtime_display(bytes.fromhex(row["hex"]), mapping, glyph_codes)
                                  != (row["text"] if row["mode"] == "translated" else current_targets[row["id"]])
                                  for row in profile[kind])
        matrix.append(record)
    slots = [row for card in cards for row in card.get("slots", [])]
    macros = [row for card in cards for row in card.get("macros", [])]
    slot_issues = sum(row["status"] not in {"compatible", "empty"} for row in slots)
    room_issues = sum(not row["field_readback"] or not row["reference_compatible"] or not row["save_slot_fits"]
                      for row in room_results)
    macro_issues = sum(row["status"] != "compatible" for row in macros)
    errors = sum(card["status"] == "parse-error" for card in cards)
    summary = {"room_fields": len(room_results), "room_field_readback_pass": sum(row["field_readback"] for row in room_results),
               "reference_room_incompatibilities": room_issues, "card_files": len(cards),
               "formatted_cards": sum(c["status"] == "formatted" for c in cards),
               "unformatted_cards": sum(c["status"] == "unformatted" for c in cards), "card_parse_errors": errors,
               "inspected_slots": len(slots), "active_slots": sum(row["active"] for row in slots),
               "empty_slots": sum(row["status"] == "empty" for row in slots), "active_slot_issues": slot_issues,
               "persisted_macros": len(macros), "persisted_macro_issues": macro_issues,
               "room_save_slot_overflows": sum(not row["save_slot_fits"] for row in room_results),
               "maximum_room_encoded_bytes": max(row["encoded_bytes"] for row in room_results),
               "historical_byte_profiles": len(matrix), "historical_glyph_tables": history["unique_glyph_tables"],
               "controlled_fixture_only_profiles": sum(p["evidence_contexts"] == ["controlled-test-fixture"] for p in matrix),
               "result": "findings-present" if room_issues or slot_issues or macro_issues or errors else "no-findings-in-inspected-inputs"}
    report = {"format": "save-text-audit", "version": 1, "locale": args.locale,
              "iso": {"path": str(args.iso.resolve()), **manifest["modified"]},
              "build_manifest": {"path": str(args.manifest.resolve()), "sha256": sha256_file(args.manifest)},
              "history_registry": {"path": str(history_path.resolve()), "sha256": sha256_file(history_path)},
              "summary": summary, "cards": cards, "rooms": room_results, "historical_matrix": matrix,
              "game_executed": False, "card_ecc": "spare data preserved; no correction or ECC-health assertion",
              "command": [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), *sys.argv[1:]]}
    if args.hd_package:
        report["installed_hd_font"] = check_hd(args.hd_package, args.profile, manifest["modified"], textures)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".save-audit-", dir=args.output.parent) as name:
        stage = Path(name) / "report"
        stage.mkdir()
        render_html(report, stage, fnt, textures, mapping, args.previews)
        with (stage / "rooms.tsv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(room_results[0]), delimiter="\t")
            writer.writeheader()
            writer.writerows(room_results)
        (stage / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if json.loads((stage / "audit.json").read_text(encoding="utf-8")) != report:
            raise AssertionError("Published audit JSON differs")
        if args.output.exists():
            raise FileExistsError("Audit output appeared during generation")
        stage.rename(args.output)
    print(f"SAVE_AUDIT COMPLETE rooms={len(room_results)} room_issues={room_issues} cards={len(cards)} "
          f"active_slots={summary['active_slots']} slot_issues={slot_issues} macro_issues={macro_issues} parse_errors={errors}")
    print(args.output.resolve() / "index.html")
    if errors:
        raise SystemExit(2)
    if ((args.fail_on_room_issues and (room_issues or slot_issues))
            or (args.fail_on_any_issues and (room_issues or slot_issues or macro_issues))):
        raise SystemExit(1)


if __name__ == "__main__": main()
