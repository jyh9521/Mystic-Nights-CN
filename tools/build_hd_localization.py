#!/usr/bin/env python3
"""Build actual localized HD artwork on supplied HD textures, with no native-text fallback.

Every text carrier is painted from the same selected high-resolution mothers or
current outline recipes as its native localization. Every captured palette key
is reconstructed exactly and expanded to its source-specific new texture hash.
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping
import copy
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile

from PIL import Image

from _bootstrap import ROOT
from mysticnights.hd_font import _replacement_info, tim2_replacement_identity
from mysticnights.hd_image_localization import (compose_localized_surface, decode_guide_regions,
                                               verify_surface)
from mysticnights.hd_palette_variants import recover_palette_variants
from mysticnights.iso9660 import IsoImage, sha256_file
from mysticnights.resources import parse_res
from mysticnights.texture_bundle import MANIFEST, check_rows, check_source
from mysticnights.texture_install import _json, _plain_path
from mysticnights.texture_port import sha, dds_info
from port_texture_pack import bind_native


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode('utf8')


def read_region_recipe(path, row):
    data = path.read_bytes()
    if sha(data) != row.get('sha256'):
        raise ValueError('HD guide recipe changed')
    encoding = row.get('encoding', 'json')
    if encoding == 'gzip-json':
        # Read one bounded region recipe, not the complete locale in memory.
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            data = stream.read(64*1024*1024+1)
        if len(data)>64*1024*1024 or len(data)!=row.get('decoded_size'):
            raise ValueError('Compressed HD guide exceeds its exact decoded bound')
    elif encoding != 'json':
        raise ValueError('Unknown HD guide recipe storage encoding')
    recipe = _json(data)
    if (recipe.get('source_sha256') != row.get('source_sha256')
            or recipe.get('localized_native_sha256') != row.get('localized_native_sha256')):
        raise ValueError('HD guide source identities differ from catalogue')
    return recipe


class GuideRecipes(Mapping):
    """Reopen/hash each source on access without retaining all raster RLE lists."""
    def __init__(self, rows):
        self.rows = rows

    def __getitem__(self, key):
        row,path = self.rows[key]
        return row,read_region_recipe(path,row)

    def __iter__(self):
        return iter(self.rows)

    def __len__(self):
        return len(self.rows)


def read_catalogue(path, native_graphics):
    payload = path.read_bytes(); catalogue = _json(payload)
    if (catalogue.get('format') != 'hd-image-localization-catalogue'
            or type(catalogue.get('version')) is not int or catalogue['version'] != 1
            or catalogue.get('scale') != 4 or catalogue.get('locale') != native_graphics['locale']
            or catalogue.get('native_graphics_catalogue_sha256') != sha(json_bytes_source(native_graphics))):
        # The native catalogue binds original bytes, not a fresh serializer.
        raise ValueError('HD locale guide catalogue differs from selected native graphics')
    rows = catalogue.get('textures'); result = {}; root = _plain_path(path.parent)
    if not isinstance(rows, list) or not rows:
        raise ValueError('HD locale guide catalogue is empty')
    for row in rows:
        name = row.get('path'); key = row.get('source_sha256')
        if (not isinstance(name, str) or str(PurePosixPath(name)) != name
                or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts or '\\' in name
                or ':' in name or key in result):
            raise ValueError('Duplicate/noncanonical HD guide recipe reference')
        recipe_path = _plain_path(root/name)
        if not recipe_path.is_relative_to(root) or sha(recipe_path.read_bytes()) != row.get('sha256'):
            raise ValueError('HD guide recipe escaped or changed')
        read_region_recipe(recipe_path,row)
        result[key] = (row, recipe_path)
    return catalogue, GuideRecipes(result)


def json_bytes_source(native_graphics):
    # Callers supply the actual byte hash under a private non-serialized key.
    return native_graphics['_source_bytes']


def read_native_pair(original, localized, reference):
    pair = []
    for image in (original, localized):
        archive = parse_res(image.read(reference['resource']))
        matches = [e for e in archive.entries if (e.name, e.offset, e.size) ==
                   (reference['member'], reference['offset'], reference['size'])]
        if len(matches) != 1:
            raise ValueError('HD localization native member reference differs')
        pair.append(archive.read(matches[0]))
    return tuple(pair)


def _require_numpy():
    try:
        import numpy as np
    except ImportError as exc:
        raise RuntimeError('optional HD build requires requirements-hd.txt (numpy)') from exc
    return np


def native_rgba(data, palette):
    width, height = int.from_bytes(data[36:38], 'little'), int.from_bytes(data[38:40], 'little')
    if (not isinstance(palette, (list, tuple)) or len(palette) != 256
            or any(not isinstance(c, (list, tuple)) or len(c) != 4
                   or any(type(v) is not int or not 0 <= v <= 255 for v in c) for c in palette)):
        raise ValueError('Full exact runtime RGBA palette required')
    if len(data) < 64 + width * height:
        raise ValueError('Truncated native TIM2 pixel indices')
    table = [bytes(c) for c in palette]
    indices = memoryview(data)[64:64 + width * height]
    return Image.frombytes('RGBA', (width, height), b''.join(table[i] for i in indices))


def load_dds(path):
    with path.open('rb') as stream:
        header = dds_info(stream.read(128), path.stat().st_size)
    with Image.open(path) as image:
        if image.format != 'DDS' or image.size != (header['width'], header['height']):
            raise ValueError('Source HD DDS decoder/header geometry differs')
        image.load(); return image.convert('RGBA')


def canonical_base(original_bytes, palette, variants, recovered_palettes, source_folder):
    """Use the exact HD capture if possible, otherwise convert its exact CLUT.

    A source with no external HD image still receives genuine HD lettering over
    its original background; it is not returned as unpainted native artwork.
    """
    if not variants:
        image = native_rgba(original_bytes, palette)
        return image.resize((image.width*4, image.height*4), Image.Resampling.NEAREST), {
            'kind': 'original-background-no-external-HD-capture', 'captured': False}
    wanted = bytes(c for color in palette for c in color)
    chosen = min(variants, key=lambda v: sum(abs(a-b) for a,b in zip(
        wanted, bytes(c for color in recovered_palettes[v['palette_hash']]['rgba'] for c in color))))
    filename = chosen['captured_dds']; path = source_folder/filename
    base = load_dds(path); source_palette = recovered_palettes[chosen['palette_hash']]['rgba']
    if list(palette) == [tuple(c) for c in source_palette]:
        return base, {'kind': 'captured-HD-DDS', 'path': filename, 'sha256': sha256_file(path),
                      'palette_conversion': 'none', 'captured': True}
    np = _require_numpy()
    source_native = np.asarray(native_rgba(original_bytes, source_palette)).astype(np.int16)
    target_native = np.asarray(native_rgba(original_bytes, palette)).astype(np.int16)
    delta = np.repeat(np.repeat(target_native-source_native, 4, axis=0), 4, axis=1)
    pixels = np.clip(np.asarray(base).astype(np.int16)+delta, 0, 255).astype(np.uint8)
    return Image.fromarray(pixels), {'kind': 'captured-HD-DDS-exact-native-CLUT-conversion',
        'path': filename, 'sha256': sha256_file(path), 'captured': False,
        'palette_conversion': 'per-native-source-index exact palette channel delta; no color guessing'}


def explicit_donor_base(donor, source_id, palette, source_folder):
    """Explicit, reviewed other-version UI map; never infer ownership from palette alone."""
    filename = donor.get('filename')
    if (donor.get('source_sha256') != source_id or not isinstance(filename, str)
            or Path(filename).name != filename or not filename.endswith('.dds')
            or donor.get('basis') not in ('layout-and-exact-full-CLUT', 'reviewed-warning-CG-layout')):
        raise ValueError('Unknown or unbound other-version HD donor')
    path = source_folder/filename
    if sha256_file(path) != donor.get('sha256'):
        raise ValueError('Other-version HD donor input changed')
    if donor['basis'] == 'layout-and-exact-full-CLUT':
        if sha(bytes(c for color in palette for c in color)) != donor.get('raw_palette_sha256'):
            raise ValueError('Other-version HD donor no longer matches the exact full native palette')
    image = load_dds(path)
    if list(image.size) != donor.get('size'):
        raise ValueError('Other-version HD donor geometry differs')
    return image, {'kind': 'explicit-other-version-HD-donor', 'path': filename,
                   'sha256': donor['sha256'], 'basis': donor['basis'], 'captured': False,
                   'runtime_capture_claim': False}


def publish_png(image, path):
    path.parent.mkdir(parents=True, exist_ok=True); image.save(path, format='PNG', compress_level=6)
    with Image.open(path) as reopened:
        reopened.load()
        if reopened.mode != 'RGBA' or reopened.tobytes() != image.tobytes():
            raise ValueError('Localized HD PNG pixel roundtrip differs')
    return {'size': path.stat().st_size, 'sha256': sha256_file(path),
            'width': image.width, 'height': image.height}


def build(source_folder, original_path, iso_path, manifest_path, base_package, catalogue_path, output,
          *, link_unchanged=False):
    source_folder, base_package, output = map(_plain_path, (source_folder, base_package, output))
    if output.exists():
        raise FileExistsError('Actual HD-localization output must be a new directory')
    if any(output.is_relative_to(p) or p.is_relative_to(output) for p in (source_folder, base_package)):
        raise ValueError('HD localization output overlaps an input')
    version = _json((ROOT/'assets/game-version.json').read_bytes())
    manifest_bytes = manifest_path.read_bytes(); manifest = _json(manifest_bytes)
    if manifest.get('original') != version['iso']:
        raise ValueError('HD localization build differs from supported original game')
    for path, expected in ((original_path, manifest['original']), (iso_path, manifest['modified'])):
        if path.stat().st_size != expected['size'] or sha256_file(path) != expected['sha256']:
            raise ValueError('HD localization original/localized disc differs')
    native_graphics_bytes = (ROOT/f"locales/{manifest['locale']}/graphics.json").read_bytes()
    native_graphics = _json(native_graphics_bytes); native_graphics['_source_bytes'] = native_graphics_bytes
    catalogue, guides = read_catalogue(catalogue_path, native_graphics)
    review = _json((ROOT/'assets/graphics-source-review.json').read_bytes())
    original, localized = IsoImage(original_path), IsoImage(iso_path)
    bindings = bind_native(original, localized, review)
    text_sources = [row for row in bindings if row['disposition'] == 'localized-readable-text']
    if set(guides) != {r['source_sha256'] for r in text_sources}:
        raise ValueError('HD localization guide closure is not every native-localized artwork source')
    pairs = {row['source_sha256']: read_native_pair(original, localized, row['reference']) for row in text_sources}
    base_meta_bytes = (base_package/MANIFEST).read_bytes(); base_meta = _json(base_meta_bytes)
    check_rows(base_meta)
    if base_meta.get('localized_iso') != manifest['modified'] or base_meta.get('locale') != manifest['locale']:
        raise ValueError('Material base package differs from current native localization')
    base_diff = _json((base_package/'DIFF_FILE.json').read_bytes())
    source_index = {r['filename']: r for r in base_diff['source_files']}
    text_groups = {tuple(r['source_group']) for r in text_sources}
    names = sorted(name for name in source_index if name.endswith('.dds') and
                   (name.split('-')[0].zfill(16), name.rsplit('-',1)[1][:-4]) in text_groups)
    for name in names:
        path = source_folder/name; expected = source_index[name]
        if path.stat().st_size != expected['size'] or sha256_file(path) != expected['sha256']:
            raise ValueError('Captured HD text source differs from original input: '+name)
    variants = recover_palette_variants(pairs, names)
    report = copy.deepcopy(base_meta)
    report.update({'kind': 'actual-HD-localization', 'build_manifest_sha256': sha(manifest_bytes),
                   'hd_localization_catalogue_sha256': sha(catalogue_path.read_bytes()),
                   'pixel_policy': 'real same-lettering HD mothers/outline recipes on supplied HD surfaces; exact native edit-cell means',
                   'policy': 'every localized text source is painted at HD resolution from the same lettering masters; no native-text fallback',
                   'native_fallback': [], 'textures': []})
    keep = [r for r in base_meta['textures'] if r['role'] in
            ('unchanged-external-material', 'existing-authored-font')]
    if len(keep)+sum(r['role'] == 'existing-authored-artwork' for r in base_meta['textures']) != len(base_meta['textures']):
        raise ValueError('Unexpected base-package ownership role')
    new_records = []; filenames = set(); source_records = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.'+output.name+'-', dir=output.parent) as temporary:
        stage = Path(temporary)/'pack'; stage.mkdir()
        for row in keep:
            source = _plain_path(base_package/row['path']); check_source(source, row)
            destination = stage/row['path']; destination.parent.mkdir(parents=True, exist_ok=True)
            if link_unchanged:
                try:
                    os.link(source, destination)
                except OSError:
                    shutil.copyfile(source, destination)
            else:
                shutil.copyfile(source, destination)
            if sha256_file(destination) != row['file']['sha256']:
                raise ValueError('Unchanged material/font copy readback differs')
            report['textures'].append(row); filenames.add(row['filename'])
        for number, source in enumerate(text_sources, 1):
            source_id = source['source_sha256']; original_bytes, modified_bytes = pairs[source_id]
            guide_row, recipe = guides[source_id]
            if (recipe['localized_native_sha256'] != sha(modified_bytes)
                    or recipe['targets'] != _json((ROOT/f"locales/{manifest['locale']}/artwork/{source_id[:12]}.json").read_bytes())['targets']):
                raise ValueError('Current native lettering or source-bound target words changed')
            guide = decode_guide_regions(recipe); rectangles = recipe['native_rectangles']
            current_variants = variants['sources'][source_id]['variants']
            profile = {'ta0': 0, 'ta1': 128, 'aem': False} if original_bytes[34] in (1, 0x81) else None
            info = _replacement_info(modified_bytes, profile)
            canonical_palette = list(info.palette)
            canonical = tim2_replacement_identity(modified_bytes, clut16_texa=profile)
            jobs = []
            for variant in current_variants:
                palette = variants['palettes'][variant['palette_hash']]['rgba']
                jobs.append({'filename': variant['filename'], 'palette': palette, 'variant': variant,
                             'background': {'kind': 'captured-HD-DDS', 'path': variant['captured_dds'],
                                            'sha256': source_index[variant['captured_dds']]['sha256'], 'captured': True}})
            if canonical['filename'] not in {job['filename'] for job in jobs}:
                jobs.append({'filename': canonical['filename'], 'palette': canonical_palette, 'variant': None,
                             'background': None})
            for job in jobs:
                filename, palette = job['filename'], job['palette']
                if filename in filenames:
                    raise ValueError('New HD artwork key collides with another owned replacement: '+filename)
                filenames.add(filename)
                if job['background'] is None:
                    if recipe.get('explicit_hd_donor'):
                        base_hd, background = explicit_donor_base(recipe['explicit_hd_donor'], source_id,
                                                                  palette, source_folder)
                    else:
                        base_hd, background = canonical_base(original_bytes, palette, current_variants,
                                                             variants['palettes'], source_folder)
                else:
                    background = job['background']; base_hd = load_dds(source_folder/background['path'])
                native = native_rgba(modified_bytes, palette)
                peak = max(color[3] for color in palette)
                image, proof = compose_localized_surface(base_hd, guide, native, rectangles, guide_alpha_peak=peak)
                relative = f"{version['serial']}/replacements/{filename}"; path = stage/relative
                media = publish_png(image, path)
                with Image.open(path) as reopened:
                    verification = verify_surface(reopened, base_hd, native, rectangles)
                record = {'filename': filename, 'path': relative, 'role': 'hd-localized-artwork', 'file': media,
                          'original_source_sha256': source_id, 'native_source_sha256': sha(modified_bytes),
                          'source_hd': background, 'captured_variant': job['variant'] is not None,
                          'palette_hash': filename.split('-')[1],
                          'raw_palette_sha256': sha(bytes(c for color in palette for c in color)),
                          'guide_recipe_sha256': guide_row['sha256'],
                          'proof': proof, 'readback': verification}
                report['textures'].append(record); new_records.append(record)
            source_records.append({'source_sha256': source_id, 'native_sha256': sha(modified_bytes),
                'reference': source['reference'], 'guide': guide_row, 'outputs': len(jobs),
                'captured_outputs': len(current_variants), 'canonical_filename': canonical['filename'],
                'native_fallback': False})
            if number % 10 == 0 or number == len(text_sources):
                print(f'HD_LOCALIZING sources={number}/{len(text_sources)} painted_outputs={len(new_records)}', flush=True)
        report['textures'].sort(key=lambda r: r['filename'])
        summary = report['summary']
        summary.update({'existing_authored_artwork': 0, 'native_localized_text_surfaces': 0,
                        'hd_localized_surface_sources': len(text_sources), 'hd_localized_outputs': len(new_records),
                        'captured_HD_text_inputs': len(names), 'captured_HD_text_outputs': variants['summary']['expanded_output_keys'],
                        'canonical_profile_outputs': sum(not r['captured_variant'] for r in new_records)})
        report['localized_sources'] = source_records
        check_rows(report)
        diff = {'format': 'actual-hd-localization-diff', 'version': 1,
                'original_iso': manifest['original'], 'localized_iso': manifest['modified'],
                'base_package_manifest_sha256': sha(base_meta_bytes),
                'hd_localization_catalogue_sha256': sha(catalogue_path.read_bytes()),
                'palette_recovery': variants, 'localized_sources': source_records,
                'changed_pngs': [{'path': r['path'], 'file': r['file'], 'source_hd': r['source_hd'],
                                  'guide_recipe_sha256': r['guide_recipe_sha256']} for r in new_records],
                'rollback': 'ROLLBACK.sh installation-receipt-directory; restores preceding compatibility pack'}
        for name, data in ((MANIFEST, report), ('DIFF_FILE.json', diff)):
            (stage/name).write_bytes(json_bytes(data))
            if _json((stage/name).read_bytes()) != data:
                raise ValueError('Actual HD localization metadata readback differs')
        stage.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-hd', 'original', 'iso', 'manifest', 'base-package', 'catalogue', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--link-unchanged', action='store_true',
                        help='Link immutable unchanged material/font copies locally; changed PNGs are new independent files')
    args = parser.parse_args()
    report = build(args.source_hd, args.original, args.iso, args.manifest, args.base_package, args.catalogue,
                   args.output, link_unchanged=args.link_unchanged)
    summary = report['summary']
    print(f"HD_LOCALIZATION PASS sources={summary['hd_localized_surface_sources']} "
          f"painted_pngs={summary['hd_localized_outputs']} captured_variants={summary['captured_HD_text_outputs']} "
          f"native_fallback=0 native_sample_grid=exact protected_HD=exact files={len(report['textures'])}")
    print(args.output.resolve()/MANIFEST)


if __name__ == '__main__':
    main()
