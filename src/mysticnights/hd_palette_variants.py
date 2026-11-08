"""Recover captured PSMT8 CLUT variants without approximating colors or keys.

The verified input pack uses exact original CLUT32 palettes and CLUT16 palettes
expanded with TA0=0, AEM=false, TA1 in the complete byte range 0..255. Each
candidate must reproduce the *entire* captured CLUT's XXH3 hash before use.

Only native index pixels may differ between original/modified TIM2 inputs.
Captured DDS names select old texture/packed-bits groups, not resource names.
A shared old group may have multiple modified index hashes: each source gets
its own output names. Full RGBA tables are returned once per palette hash.

The library edits no image and reads no path. Its optional CLI reads a
hash-bound source-file recipe and writes new JSON metadata. Neither route
infers that a captured palette/source combination was reached in gameplay.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import re
from typing import Callable, Mapping, Sequence

from .hd_font import _replacement_info, _xxh3, tim2_replacement_identity


class PaletteVariantError(ValueError):
    """A captured key, native source, or exact palette profile does not bind."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _name(value: str) -> tuple[str, str, str]:
    if not isinstance(value, str):
        raise PaletteVariantError('Captured DDS name must be a string')
    match = re.fullmatch(r'([0-9a-f]{1,16})-([0-9a-f]{1,16})-([0-9a-f]{8})\.dds', value)
    if match is None:
        raise PaletteVariantError('Expected a flat canonical full-region captured PSMT8 DDS name')
    texture, palette, bits = match.groups()
    if value != f'{int(texture, 16):x}-{int(palette, 16):x}-{int(bits, 16):08x}.dds':
        raise PaletteVariantError('Captured DDS name is not canonical')
    if int(bits, 16) & 63 != 19 or int(bits, 16) >> 14:
        raise PaletteVariantError('Captured DDS key is outside the verified indexed profile')
    return f'{int(texture, 16):016x}', f'{int(palette, 16):016x}', bits


def _source(source_id: str, pair, digest):
    if (not isinstance(source_id, str) or not source_id
            or any(ord(c) < 32 for c in source_id)
            or not isinstance(pair, (tuple, list)) or len(pair) != 2
            or any(not isinstance(data, bytes) for data in pair)):
        raise PaletteVariantError('Sources require stable ids and original/modified TIM2 byte pairs')
    original, modified = pair
    if len(original) != len(modified) or original[:64] != modified[:64]:
        raise PaletteVariantError(f'Native header/length changed: {source_id}')
    profile = {'ta0': 0, 'ta1': 128, 'aem': False} if len(original) >= 35 and original[34] in (1, 0x81) else None
    try:
        info = _replacement_info(original, profile)
        before = tim2_replacement_identity(original, hash_function=digest, clut16_texa=profile)
        after = tim2_replacement_identity(modified, hash_function=digest, clut16_texa=profile)
    except (ValueError, IndexError) as error:
        raise PaletteVariantError(f'Unsupported native TIM2 source: {source_id}: {error}') from error
    if original[info.palette_offset:] != modified[info.palette_offset:]:
        raise PaletteVariantError(f'Original CLUT changed: {source_id}')
    palette = bytes(channel for color in info.palette for channel in color)
    return {'id': source_id, 'source_sha256': _sha(original), 'modified_sha256': _sha(modified),
            'old_texture_hash': before['texture_hash'], 'new_texture_hash': after['texture_hash'],
            'bits': before['bits'], 'width': info.width, 'height': info.height,
            'clut_storage_bits': 16 if profile else 32, 'variants': [],
            '_palette': palette,
            '_old_indices': original[info.pixel_offset:info.palette_offset],
            '_new_indices': modified[info.pixel_offset:info.palette_offset]}


def recover_palette_variants(
        sources: Mapping[str, tuple[bytes, bytes]], captured_dds_names: Sequence[str], *,
        hash_function: Callable[[bytes], int] | None = None) -> dict:
    """Return exact captured palettes and source-specific replacement mappings.

    ``sources`` maps an arbitrary stable source id to original/modified bytes.
    The caller must bind these bytes to its supported game/build separately.
    ``captured_dds_names`` contains only intended text-bearing captured names;
    unknown old groups or unrecognized palette hashes raise before a result.

    The JSON-serializable return has ``sources[id]['variants']`` entries with
    ``captured_dds``, new ``filename``, and ``palette_hash``. Full 256-entry raw
    RGBA tables are in ``palettes[palette_hash]['rgba']``; their ``matches``
    records include each native owner and the exact expansion parameters.

    Sources with no captured names are retained with empty variant lists. No
    wildcard or speculative canonical key is manufactured for those sources.
    """
    if not isinstance(sources, Mapping) or not sources:
        raise PaletteVariantError('At least one native source is required')
    if (not isinstance(captured_dds_names, Sequence) or isinstance(captured_dds_names, (str, bytes))
            or not captured_dds_names):
        raise PaletteVariantError('Captured DDS names must be a nonempty sequence')
    if hash_function is not None and not callable(hash_function):
        raise PaletteVariantError('Palette hash function must be callable')
    selected = hash_function or _xxh3

    def digest(data):
        value = selected(data)
        if type(value) is not int or not 0 <= value < (1 << 64):
            raise PaletteVariantError('Palette hash function must return a u64 integer')
        return value

    bound = {}; groups = defaultdict(list)
    for source_id, pair in sources.items():
        record = _source(source_id, pair, digest)
        bound[source_id] = record
        group = (record['old_texture_hash'], record['bits'])
        # A hash collision or inconsistent test digest must not silently merge
        # physically different native source indices into one captured group.
        if groups[group] and groups[group][0]['_old_indices'] != record['_old_indices']:
            raise PaletteVariantError('Old texture hash aliases different source index payloads')
        groups[group].append(record)

    captured = defaultdict(list); seen = set()
    for value in captured_dds_names:
        texture, palette, bits = _name(value)
        if value in seen:
            raise PaletteVariantError('Duplicate captured DDS filename')
        seen.add(value)
        group = (texture, bits)
        if group not in groups:
            raise PaletteVariantError(f'Captured DDS has no original native source: {value}')
        captured[group].append((value, palette))

    palettes = {}; output_owners = defaultdict(list); output_payloads = {}
    for group, filenames in captured.items():
        targets = {palette for _, palette in filenames}; recovered = {}

        def consider(owner, raw, profile):
            raw = bytes(raw); key = f'{digest(raw):016x}'
            if key not in targets:
                return
            previous = recovered.get(key) or palettes.get(key)
            if previous is not None and previous['raw_rgba_sha256'] != _sha(raw):
                raise PaletteVariantError('Captured palette hash aliases different raw RGBA tables')
            if key not in recovered:
                recovered[key] = {'raw_rgba_sha256': _sha(raw),
                                  'rgba': [list(raw[offset:offset + 4]) for offset in range(0, 1024, 4)],
                                  'matches': []}
            match = {'source_id': owner['id'], **profile}
            if match not in recovered[key]['matches']:
                recovered[key]['matches'].append(match)

        for owner in groups[group]:
            native = owner['_palette']
            if owner['clut_storage_bits'] == 32:
                consider(owner, native, {'kind': 'source-clut32'})
            else:
                flags = bytes(int(alpha != 0) for alpha in native[3::4])
                candidate = bytearray(native)
                for ta1 in range(256):
                    candidate[3::4] = flags.translate(bytes.maketrans(b'\0\1', bytes((0, ta1))))
                    consider(owner, candidate, {'kind': 'clut16-texa', 'ta0': 0, 'ta1': ta1, 'aem': False})
        missing = targets - recovered.keys()
        if missing:
            raise PaletteVariantError('Captured CLUT hash not recovered from native palette/profile: '
                                      + ', '.join(sorted(missing)))
        for key, recovered_palette in recovered.items():
            if key in palettes:
                assert palettes[key]['raw_rgba_sha256'] == recovered_palette['raw_rgba_sha256']
                for match in recovered_palette['matches']:
                    if match not in palettes[key]['matches']:
                        palettes[key]['matches'].append(match)
            else:
                palettes[key] = recovered_palette

        for owner in groups[group]:
            native_rgb = bytes(c for offset, c in enumerate(owner['_palette']) if offset % 4 != 3)
            for filename, palette_hash in sorted(filenames):
                output = (f'{int(owner["new_texture_hash"], 16):x}-{int(palette_hash, 16):x}'
                          f'-{owner["bits"]}.png')
                palette = palettes[palette_hash]
                actual_rgb = bytes(c for color in palette['rgba'] for c in color[:3])
                differences = [abs(a - b) for a, b in zip(native_rgb, actual_rgb)]
                if output in output_payloads and output_payloads[output] != owner['_new_indices']:
                    raise PaletteVariantError('Modified key aliases different target index payloads')
                output_payloads[output] = owner['_new_indices']
                output_owners[output].append(owner['id'])
                owner['variants'].append({'captured_dds': filename, 'filename': output,
                                          'palette_hash': palette_hash,
                                          'raw_palette_sha256': palette['raw_rgba_sha256'],
                                          'matching_profiles': list(palette['matches']),
                                          'rgb_matches_owner_native': native_rgb == actual_rgb,
                                          'max_rgb_difference_from_owner_native': max(differences, default=0)})

    records = {source_id: {key: value for key, value in record.items() if not key.startswith('_')}
               for source_id, record in bound.items()}
    return {'format': 'exact-hd-palette-variants', 'version': 1,
            'profile': 'full PSMT8; exact source CLUT32 or CLUT16 TA0=0/AEM=false/TA1-byte',
            'sources': records, 'palettes': palettes, 'output_owners': dict(output_owners),
            'summary': {'native_sources': len(records), 'captured_groups': len(captured),
                        'captured_files': len(seen),
                        'expanded_output_keys': sum(len(r['variants']) for r in records.values()),
                        'unique_output_keys': len(output_owners), 'unique_palettes': len(palettes),
                        'unrecovered': 0}}


def main(argv=None):
    """CLI: hash-bound ``hd-palette-variant-inputs`` v1 recipe -> new result JSON.

    The recipe has ``sources`` entries with ``id``, ``original``, ``modified``,
    ``original_sha256`` and ``modified_sha256``; relative file paths resolve
    beside the recipe. ``captured_dds_names`` is the filename array supplied
    to the pure library. Unknown hashes or existing output files are rejected.
    """
    import argparse
    import json
    import os
    from pathlib import Path

    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument('--recipe', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError('Palette-variant output must be a new file')

    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise PaletteVariantError('Duplicate palette-variant recipe field')
            result[key] = value
        return result

    recipe_path = args.recipe.resolve()
    recipe = json.loads(recipe_path.read_text('utf8'), object_pairs_hook=unique_fields)
    if (not isinstance(recipe, dict) or recipe.get('format') != 'hd-palette-variant-inputs'
            or type(recipe.get('version')) is not int or recipe['version'] != 1
            or not isinstance(recipe.get('sources'), list)):
        raise PaletteVariantError('Unsupported palette-variant input recipe')
    sources = {}
    for row in recipe['sources']:
        source_id = row.get('id') if isinstance(row, dict) else None
        if not isinstance(source_id, str) or source_id in sources:
            raise PaletteVariantError('Invalid/duplicate palette-variant source id')
        pair = []
        for kind in ('original', 'modified'):
            expected = row.get(kind + '_sha256'); filename = row.get(kind)
            if (not isinstance(filename, str) or not filename
                    or not re.fullmatch(r'[0-9a-f]{64}', str(expected))):
                raise PaletteVariantError('Source file paths require exact SHA-256 bindings')
            path = Path(filename)
            if not path.is_absolute():
                path = recipe_path.parent / path
            data = path.read_bytes()
            if _sha(data) != expected:
                raise PaletteVariantError('Original/modified source file SHA-256 differs')
            pair.append(data)
        sources[source_id] = tuple(pair)
    result = recover_palette_variants(sources, recipe.get('captured_dds_names'))
    serialized = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(serialized); stream.flush(); os.fsync(stream.fileno())
    if json.loads(output.read_text('utf8')) != result:
        raise PaletteVariantError('Palette-variant output readback differs')
    summary = result['summary']
    print(f"HD_PALETTE_VARIANTS PASS sources={summary['native_sources']} captured={summary['captured_files']} "
          f"expanded={summary['expanded_output_keys']} palettes={summary['unique_palettes']} recovered=exact")
    print(output)


if __name__ == '__main__':
    main()
