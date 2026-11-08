"""Conservative, source-bound migration of a captured PCSX2 texture pack.

Only unchanged, identified native surfaces may retain external replacements.
Localized artwork and font surfaces are retired as complete texture/PSM groups,
including every captured lighting palette. Their replacements must come from
the project's existing source-bound authored packs, never reconstructed text.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
from pathlib import Path
import re
import struct

from .hd_font import indexed_hash_payload, replacement_bits, _xxh3


class TexturePortError(ValueError):
    """An external replacement cannot be bound to the selected native source."""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_name(name: str) -> dict:
    match = re.fullmatch(r'([0-9a-f]{1,16})(?:-([0-9a-f]{1,16}))?-([0-9a-f]{8})\.(dds|png)', name)
    if not match:
        raise TexturePortError('Unsupported/noncanonical replacement filename')
    texture, palette, bits, extension = match.groups()
    texture_value, bits_value = int(texture, 16), int(bits, 16)
    palette_value = int(palette, 16) if palette is not None else None
    canonical = f'{texture_value:x}'
    if palette_value is not None:
        canonical += f'-{palette_value:x}'
    if name != f'{canonical}-{bits_value:08x}.{extension}':
        raise TexturePortError('Replacement filename contains noncanonical zero padding')
    psm = bits_value & 63
    # These are the only source profiles independently checked in this project.
    if psm not in (0, 19) or (palette is not None) != (psm == 19) or bits_value >> 14:
        raise TexturePortError('Unsupported PSM/palette/TEXA replacement profile')
    return {'texture_hash': f'{texture_value:016x}',
            'palette_hash': None if palette_value is None else f'{palette_value:016x}',
            'bits': bits, 'psm': psm, 'width': 1 << ((bits_value >> 6) & 15),
            'height': 1 << ((bits_value >> 10) & 15), 'extension': extension}


def dds_info(header: bytes, size: int) -> dict:
    """Validate the complete single-level BC3 carrier, not just its extension."""
    if len(header) < 128 or header[:4] != b'DDS ':
        raise TexturePortError('DDS header missing')
    if struct.unpack_from('<I', header, 4)[0] != 124 or struct.unpack_from('<I', header, 76)[0] != 32:
        raise TexturePortError('DDS header sizes disagree')
    height, width = struct.unpack_from('<II', header, 12)
    depth, mips = struct.unpack_from('<II', header, 24)
    if (not width or not height or max(width, height) > 16384 or depth not in (0, 1)
            or mips not in (0, 1) or header[84:88] != b'DXT5'
            or struct.unpack_from('<I', header, 80)[0] != 4
            or struct.unpack_from('<I', header, 112)[0] != 0):
        raise TexturePortError('Expected a bounded single-level BC3/DXT5 DDS')
    expected = 128 + ((width + 3) // 4) * ((height + 3) // 4) * 16
    if size != expected:
        raise TexturePortError('DDS BC3 payload length differs')
    return {'width': width, 'height': height, 'fourcc': 'DXT5', 'mipmaps': mips}


def rgba32_hash_payload(pixels: bytes, width: int, height: int) -> bytes:
    """Full PSMCT32 logical block rows; 8x8 blocks of 32-bit words.

    All eight matching external PSMCT32 textures were independently verified.
    This is not a general TIM2 uploader or a whole GS-memory page swizzle.
    """
    if (min(width, height) < 8 or width % 8 or height % 8
            or len(pixels) != width * height * 4):
        raise TexturePortError('PSMCT32 requires complete 8x8 blocks')
    out = bytearray(len(pixels)); position = 0
    for top in range(0, height, 8):
        for left in range(0, width, 8):
            for y in range(8):
                for x in range(8):
                    word = (x & 1) | ((x & 6) << 1) | ((y & 1) << 1) | ((y & 6) << 3)
                    source = ((top + y) * width + left + x) * 4
                    out[position + word * 4:position + word * 4 + 4] = pixels[source:source + 4]
            position += 256
    return bytes(out)


def native_group(data: bytes, *, digest=None) -> tuple[str, str]:
    """Texture hash and packed fields; deliberately independent of CLUT/TEXA.

    No CLUT16 alpha profile is guessed here. Captured palette keys are kept
    byte-for-byte only for unchanged surfaces; localized groups are retired.
    """
    if data[:8] != b'TIM2\x04\x00\x01\x00' or len(data) < 64:
        raise TexturePortError('Unsupported native TIM2 header')
    total, clut_size, pixel_size = struct.unpack_from('<III', data, 16)
    header_size, colors = struct.unpack_from('<HH', data, 28)
    picture_format, mips, clut_type, image_type = data[32:36]
    width, height = struct.unpack_from('<HH', data, 36)
    tex0, = struct.unpack_from('<Q', data, 40)
    psm, tw, th = (tex0 >> 20) & 63, (tex0 >> 26) & 15, (tex0 >> 30) & 15
    if (header_size != 48 or picture_format or mips != 1
            or (1 << tw, 1 << th) != (width, height)
            or total != header_size + clut_size + pixel_size or len(data) != 16 + total):
        raise TexturePortError('Unsupported native TIM2 dimensions/layout')
    pixels = data[64:64 + pixel_size]
    if psm == 19 and image_type == 5 and colors == 256 and clut_size in (512, 1024):
        payload = indexed_hash_payload(pixels, width, height)
    elif psm == 0 and image_type == 3 and colors == clut_size == 0:
        payload = rgba32_hash_payload(pixels, width, height)
    else:
        raise TexturePortError('Unsupported native TIM2 texture hash profile')
    return f'{(digest or _xxh3)(payload):016x}', f'{replacement_bits(psm, tw, th):08x}'


def classify_files(files: list[dict], bindings: list[dict], *, native_exclusions=()) -> tuple[list[dict], list[dict]]:
    """Partition all input files, excluding every localized/shared source group."""
    groups = defaultdict(list)
    excluded = set(native_exclusions)
    if excluded - {r['source_sha256'] for r in bindings}:
        raise TexturePortError('Material review excludes an unknown native source')
    for row in bindings:
        groups[tuple(row['source_group'])].append(row)
    kept, retired = [], []
    seen = set()
    for row in files:
        name = row['filename']; identity = parse_name(name)
        key = (identity['texture_hash'], identity['bits'])
        if name in seen:
            raise TexturePortError('Duplicate external texture filename')
        seen.add(name)
        owners = groups.get(key, [])
        sensitive = any(o['disposition'] in ('localized-readable-text', 'runtime-font-atlas') for o in owners)
        preserve = any(o['disposition'] in ('retain-original-user-request', 'retain-unreadable-or-identifier')
                       for o in owners)
        reviewed = any(o['source_sha256'] in excluded for o in owners)
        changed = any(o['source_sha256'] != o['localized_sha256'] for o in owners)
        reason = ('localized-or-font-group' if sensitive else 'native-preserved-artwork-group' if preserve
                  else 'reviewed-material-geometry-group' if reviewed else 'changed-native-group' if changed
                  else 'unbound-source-group' if not owners else None)
        record = {**row, 'source_group': list(key),
                  'source_members': sorted(o['source_sha256'] for o in owners)}
        if reason:
            retired.append({**record, 'reason': reason})
        else:
            kept.append(record)
    return kept, retired


def bind_material_review(policy: dict, files: list[dict], bindings: list[dict]) -> set[str]:
    """Bind visual exclusions to this exact external inventory and original disc."""
    import json
    digest = sha(json.dumps(files, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf8'))
    if (policy.get('format') != 'external-hd-material-review' or policy.get('version') != 1
            or type(policy.get('version')) is not int
            or policy.get('external_inventory_sha256') != digest):
        raise TexturePortError('External HD material review differs from exact input inventory')
    rows = policy.get('native_exclusions')
    if not isinstance(rows, list):
        raise TexturePortError('Material review native exclusions missing')
    sources = {r['source_sha256'] for r in bindings}; result = set()
    for row in rows:
        key = row.get('source_sha256')
        if key not in sources or key in result or not isinstance(row.get('reason'), str) or not row['reason']:
            raise TexturePortError('Material review native source unknown/duplicate or reason missing')
        result.add(key)
    return result


def verify_png(data: bytes, row: dict) -> None:
    import io
    from PIL import Image
    if len(data) != row['png']['size'] or sha(data) != row['png']['sha256']:
        raise TexturePortError('Authored PNG identity changed')
    with Image.open(io.BytesIO(data)) as image:
        image.load()
        if (image.format != 'PNG' or image.mode != 'RGBA'
                or image.size != (row['png']['width'], row['png']['height'])):
            raise TexturePortError('Authored PNG profile changed')


def verify_external_partition(rows: list[dict], kept: list[dict]) -> None:
    """Compare output content with immutable input identities, not self-reports."""
    external = [r for r in rows if r.get('role') == 'unchanged-external-material']
    if len(external) != len(kept) or {r['filename'] for r in external} != {r['filename'] for r in kept}:
        raise TexturePortError('External material file closure differs')
    sources = {r['filename']: r for r in kept}
    for row in external:
        original = sources[row['filename']]
        if row['file'] != {k: original[k] for k in ('size', 'sha256', 'width', 'height')}:
            raise TexturePortError('External material bytes differ from original DDS')
        if row.get('native_sources') != original['source_members']:
            raise TexturePortError('External material native source closure differs')
