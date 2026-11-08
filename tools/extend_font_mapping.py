#!/usr/bin/env python3
"""Explicitly append glyph assignments; never renumber or overwrite a codebook.

The previous build supplies its source-bound replacement set, not its candidate
list: retained-source protection is recomputed from the verified original disc.
"""
import argparse
import json
from pathlib import Path

from _bootstrap import ROOT
from mysticnights.font import allocate_codes, parse_fnt
from mysticnights.font_mapping import read_font_mapping, mapping_digest
from mysticnights.font_usage import collect_full_protected_codes
from mysticnights.resources import parse_res
from mysticnights.versions import load_version, verify_original


def extend(iso: Path, manifest_path: Path, codebook_path: Path, characters: str, output: Path) -> dict:
    if output.exists():
        raise FileExistsError(f"Use a new codebook output: {output}")
    version = load_version(ROOT / "assets/game-version.json")
    image = verify_original(iso, version)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("profile") != "full-text" or manifest.get("original") != version["iso"]:
        raise ValueError("Codebook extension requires a source-bound full-text build manifest")
    locale = manifest["locale"]
    document = read_font_mapping(codebook_path, locale=locale, original_iso_sha256=version["iso"]["sha256"])
    config = json.loads((ROOT / "locales" / locale / "config.json").read_text(encoding="utf-8"))
    if config.get("locale") != locale or config.get("font_protection") != "retained-display-text":
        raise ValueError("Unsupported codebook locale/protection policy")
    full = manifest["full_text"]
    protected, _ = collect_full_protected_codes(
        iso, version, manifest["entries"],
        name_targets={row["id"]: row["target"] for row in full["names"]},
        plaintext_replacements={row["resource"]: row for row in full["auxiliary"]["agreement"]})
    system = parse_res(image.read("RES/SYSTEM.RES"))
    code_range = config["font_allowed_codes"]
    mapping = allocate_codes([characters], parse_fnt(system.read("FONT.FNT")), forbidden_codes=protected,
                             allowed_codes=range(code_range["first"], code_range["last"] + 1),
                             existing_mapping=document["mapping"])
    result = {**document, "mapping": mapping}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    reopened = read_font_mapping(output, locale=locale, original_iso_sha256=version["iso"]["sha256"])
    if reopened != result:
        raise AssertionError("Extended codebook readback mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", required=True, type=Path)
    parser.add_argument("--build-manifest", required=True, type=Path)
    parser.add_argument("--mapping", required=True, type=Path)
    parser.add_argument("--characters", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    before = json.loads(args.mapping.read_text(encoding="utf-8"))["mapping"]
    result = extend(args.iso, args.build_manifest, args.mapping, args.characters, args.output)
    print(f"FONT_MAPPING_EXTEND PASS retained={len(before)} added={len(result['mapping'])-len(before)} "
          f"sha256={mapping_digest(result)}")
    print(args.output.resolve())


if __name__ == "__main__":
    main()
