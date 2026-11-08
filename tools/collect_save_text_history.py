#!/usr/bin/env python3
"""Freeze persisted room/macro byte profiles from explicitly selected old builds.

Only JSON build metadata is read from archives; no archive member is extracted.
The resulting locale registry is standalone and needs no private build folder.
"""
import argparse
import json
from pathlib import Path
import re
import zipfile

from _bootstrap import ROOT
from mysticnights.save_audit import collect_history, validate_history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locale", default="zh-CN")
    parser.add_argument("--build-manifest", required=True, type=Path)
    parser.add_argument("--history-root", action="append", default=[], type=Path)
    parser.add_argument("--history-archive", action="append", default=[], type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9-]+", args.locale):
        raise ValueError("Invalid locale identifier")
    if args.output.exists():
        raise FileExistsError("Use a new registry output")
    current = json.loads(args.build_manifest.read_text(encoding="utf-8"))
    if current["locale"] != args.locale:
        raise ValueError("Build/locale mismatch")
    locale = ROOT / "locales" / args.locale
    rooms = json.loads((locale / "text/other.json").read_text(encoding="utf-8"))["entries"]
    layout = json.loads((ROOT / "assets/save-data-layout.json").read_text(encoding="utf-8"))
    selected = {r["id"]: r for r in current["entries"]}
    macro_fields = [selected[key] for key in layout["macro"]["default_field_ids"]]
    def manifests():
        yield args.build_manifest.name, args.build_manifest.read_bytes()
        for folder in args.history_root:
            for path in sorted(folder.rglob("manifest.json")):
                yield path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path), path.read_bytes()
        for path in args.history_archive:
            with zipfile.ZipFile(path) as archive:
                for name in sorted(archive.namelist()):
                    if name.endswith("/manifest.json"):
                        info = archive.getinfo(name)
                        if info.file_size > 128 * 1024 * 1024:
                            raise ValueError("Historical manifest exceeds size limit")
                        yield path.name + ":" + name, archive.read(name)
    history = collect_history(rooms, macro_fields, manifests(), current["original"]["sha256"], args.locale)
    validate_history(history, rooms, macro_fields, current["original"]["sha256"], args.locale)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(history, ensure_ascii=False, indent=2) + "\n")
    reopened = json.loads(args.output.read_text(encoding="utf-8"))
    if reopened != history:
        raise AssertionError("History registry readback differs")
    print(f"SAVE_HISTORY PASS profiles={len(history['profiles'])} glyph_tables={history['unique_glyph_tables']} "
          f"rooms={len(rooms)} macros={len(macro_fields)}")
    print(args.output.resolve())


if __name__ == "__main__": main()
