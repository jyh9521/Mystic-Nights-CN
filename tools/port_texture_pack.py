#!/usr/bin/env python3
"""Port an external pack without replacing the established localized artwork.

Inputs are the supported original disc, its verified localized build, the
external replacement folder and freshly rebuilt authored artwork/font packs.
The output is new and self-contained; all external inputs remain read-only.
"""
from __future__ import annotations

import argparse
from collections import Counter, OrderedDict
import json
from pathlib import Path
import shutil
import tempfile

from _bootstrap import ROOT
from mysticnights.iso9660 import IsoImage, sha256_file
from mysticnights.resources import parse_res
from mysticnights.hd_font import tim2_replacement_identity
from mysticnights.texture_install import _plain_path, _json
from mysticnights.texture_port import (TexturePortError, native_group, classify_files,
                                      parse_name, dds_info, sha, verify_png, bind_material_review)
from mysticnights.texture_bundle import check_rows, check_source, MANIFEST


def bind_native(original, localized, review):
    caches = [OrderedDict(), OrderedDict()]; images = [original, localized]; result = []
    for row in review['textures']:
        sources = [None, None]
        for reference in row['references']:
            resource = reference['resource']
            for index, image in enumerate(images):
                if resource not in caches[index]:
                    data = image.read(resource)
                    if index == 0 and sha(data) != reference['resource_sha256']:
                        raise TexturePortError('Source RES differs from reviewed version')
                    caches[index][resource] = parse_res(data)
                    if len(caches[index]) > 16:
                        caches[index].popitem(last=False)
                else:
                    caches[index].move_to_end(resource)
                archive = caches[index][resource]
                matches = [e for e in archive.entries if (e.name, e.offset, e.size) ==
                           (reference['member'], reference['offset'], reference['size'])]
                if len(matches) != 1:
                    raise TexturePortError('Source/localized member reference differs')
                data = archive.read(matches[0])
                if index == 0 and sha(data) != row['sha256']:
                    raise TexturePortError('Source TIM2 differs from reviewed SHA')
                if sources[index] is not None and sources[index] != data:
                    raise TexturePortError('Shared native references have divergent payloads')
                sources[index] = data
        if sources[0] is None:
            raise TexturePortError('Reviewed native texture has no references')
        before, after = sources
        result.append({'source_sha256': row['sha256'], 'localized_sha256': sha(after),
                       'disposition': row['disposition'], 'reference': row['references'][0],
                       'physical_references': len(row['references']),
                       'source_group': list(native_group(before)),
                       'localized_group': list(native_group(after))})
    return result


def inventory(folder):
    folder = _plain_path(folder)
    if not folder.is_dir():
        raise TexturePortError('External replacements directory missing')
    rows = []
    for path in sorted(folder.iterdir(), key=lambda p: p.name):
        checked = _plain_path(path)
        if checked.parent != folder or not checked.is_file() or checked.suffix != '.dds':
            raise TexturePortError('External input must contain only flat regular DDS files')
        name = parse_name(path.name)
        size = path.stat().st_size
        with path.open('rb') as stream:
            header = dds_info(stream.read(128), size)
        if (header['width'], header['height']) != (name['width'] * 4, name['height'] * 4):
            raise TexturePortError('External DDS is not exact 4x native dimensions')
        rows.append({'filename': path.name, 'size': size, 'sha256': sha256_file(path), **header})
    if not rows:
        raise TexturePortError('External pack is empty')
    return rows


def authored_packages(packages, manifest_bytes, manifest, bindings, image, serial):
    records = []; source_hashes = {r['localized_sha256']: r for r in bindings}
    seen = set(); types = set()
    formats = {'hd-font-manifest.json': 'pcsx2-hd-main-font-pack',
               'hd-artwork-manifest.json': 'pcsx2-hd-artwork-pack'}
    for folder in packages:
        folder = _plain_path(folder)
        candidates = [f for f in formats if (folder / f).is_file()]
        if len(candidates) != 1:
            raise TexturePortError('Expected one authored font/artwork manifest')
        metadata = _json((folder / candidates[0]).read_bytes())
        if (metadata.get('format') != formats[candidates[0]] or metadata.get('version') != 1
                or metadata.get('source_iso') != manifest['modified']
                or metadata.get('source_manifest_sha256') != sha(manifest_bytes)
                or metadata.get('scale') != 4 or metadata.get('serial') != serial
                or metadata['format'] in types):
            raise TexturePortError('Authored pack differs from this final native build')
        types.add(metadata['format'])
        for row in metadata['textures']:
            native = source_hashes.get(row['source_sha256'])
            parsed = parse_name(row['filename'])
            if (native is None or list((parsed['texture_hash'], parsed['bits'])) != native['localized_group']
                    or row['path'] != f"{metadata['serial']}/replacements/{row['filename']}"):
                raise TexturePortError('Authored key differs from exact localized native surface')
            expected = ('runtime-font-atlas' if 'font' in metadata['format'] else 'localized-readable-text')
            if native['disposition'] != expected:
                raise TexturePortError('Authored package contains unexpected native surface')
            ref = native['reference']
            archive = parse_res(image.read(ref['resource']))
            members = [e for e in archive.entries if (e.name, e.offset, e.size) ==
                       (ref['member'], ref['offset'], ref['size'])]
            if len(members) != 1:
                raise TexturePortError('Authored native member no longer matches')
            exact = tim2_replacement_identity(archive.read(members[0]), clut16_texa=row.get('clut16_texa'))
            if exact['filename'] != row['filename']:
                raise TexturePortError('Authored PNG palette key differs from final native source')
            path = _plain_path(folder / row['path'])
            if not path.is_relative_to(folder) or row['filename'] in seen:
                raise TexturePortError('Duplicate/escaping authored replacement key')
            seen.add(row['filename']); verify_png(path.read_bytes(), row)
            records.append((path, {'filename': row['filename'], 'path': row['path'],
                                    'file': row['png'], 'role': 'existing-authored-font' if 'font' in metadata['format']
                                    else 'existing-authored-artwork', 'native_source_sha256': row['source_sha256'],
                                    'original_source_sha256': native['source_sha256']}))
    if types != set(formats.values()):
        raise TexturePortError('Both existing font and artwork packs are required')
    return records


def build(source: Path, original_path: Path, iso_path: Path, manifest_path: Path,
          packages: list[Path], output: Path, material_review_path: Path):
    source, output = _plain_path(source), _plain_path(output)
    if output.exists():
        raise FileExistsError('Port output must be a new directory')
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise TexturePortError('Port output overlaps external source')
    version = _json((ROOT / 'assets/game-version.json').read_bytes())
    review = _json((ROOT / 'assets/graphics-source-review.json').read_bytes())
    manifest_bytes = manifest_path.read_bytes(); manifest = _json(manifest_bytes)
    if manifest.get('original') != version['iso'] or review['source_iso_sha256'] != version['iso']['sha256']:
        raise TexturePortError('Unsupported original/build/review identity')
    for path, expected in ((original_path, version['iso']), (iso_path, manifest['modified'])):
        if path.stat().st_size != expected['size'] or sha256_file(path) != expected['sha256']:
            raise TexturePortError('Original/localized ISO differs from selected build')
    original_image, localized_image = IsoImage(original_path), IsoImage(iso_path)
    bindings = bind_native(original_image, localized_image, review)
    files = inventory(source)
    material_review = _json(material_review_path.read_bytes())
    if material_review.get('source_iso_sha256') != version['iso']['sha256']:
        raise TexturePortError('External material review differs from supported original disc')
    exclusions = bind_material_review(material_review, files, bindings)
    kept, retired = classify_files(files, bindings, native_exclusions=exclusions)
    authored = authored_packages(packages, manifest_bytes, manifest, bindings, localized_image, version['serial'])
    authored_sources = {r['original_source_sha256'] for _, r in authored}
    native_fallback = [r for r in bindings if r['disposition'] == 'localized-readable-text'
                       and r['source_sha256'] not in authored_sources]
    report = {'format': 'pcsx2-source-bound-texture-port', 'version': 1, 'serial': version['serial'],
              'scale': 4, 'locale': manifest['locale'], 'source_iso': manifest['original'],
              'localized_iso': manifest['modified'], 'build_manifest_sha256': sha(manifest_bytes),
              'source_review_sha256': sha((ROOT / 'assets/graphics-source-review.json').read_bytes()),
              'material_review_sha256': sha(material_review_path.read_bytes()),
              'policy': 'unchanged bound materials only; existing authored localized packs win; '
                        'all other localized text stays exactly native, without a new replacement',
              'summary': {'external_input': len(files), 'external_preserved': len(kept),
                          'external_retired': len(retired),
                          'retirement_reasons': dict(Counter(r['reason'] for r in retired)),
                          'existing_authored_artwork': sum(r['role'] == 'existing-authored-artwork' for _, r in authored),
                          'existing_authored_font': sum(r['role'] == 'existing-authored-font' for _, r in authored),
                          'native_localized_text_surfaces': len(native_fallback),
                          'native_retained_artwork_surfaces': sum(r['disposition'] in
                              ('retain-original-user-request', 'retain-unreadable-or-identifier') for r in bindings),
                          'native_reviewed_material_surfaces': len(exclusions)},
              'native_fallback': native_fallback,
              'native_preserved_materials': [r for r in bindings if r['source_sha256'] in exclusions
                  or r['disposition'] in ('retain-original-user-request', 'retain-unreadable-or-identifier')],
              'runtime': 'replacement loading and visual acceptance require user testing; no emulator launched',
              'textures': []}
    diff = {'format': 'texture-pack-port-diff', 'version': 1, 'serial': version['serial'],
            'source_files': files, 'retired': retired, 'native_bindings': bindings, 'material_review': material_review,
            'original_iso': manifest['original'], 'localized_iso': manifest['modified'],
            'rollback': 'ROLLBACK.sh <installation-receipt>; restores pre-install files, not the ISO'}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f'.{output.name}-', dir=output.parent) as temporary:
        stage = Path(temporary) / 'pack'; target_root = stage / version['serial'] / 'replacements'
        target_root.mkdir(parents=True)
        for row in kept:
            target = target_root / row['filename']; shutil.copyfile(source / row['filename'], target)
            record = {'filename': row['filename'], 'path': target.relative_to(stage).as_posix(),
                      'file': {k: row[k] for k in ('size', 'sha256', 'width', 'height')},
                      'role': 'unchanged-external-material', 'native_sources': row['source_members']}
            check_source(target, record); report['textures'].append(record)
        for path, record in authored:
            target = stage / record['path']; shutil.copyfile(path, target)
            check_source(target, record); report['textures'].append(record)
        report['textures'].sort(key=lambda row: row['filename'])
        check_rows(report)
        for name, value in ((MANIFEST, report), ('DIFF_FILE.json', diff)):
            path = stage / name
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
            if _json(path.read_bytes()) != value:
                raise TexturePortError('Published texture-port metadata readback differs')
        stage.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'original', 'iso', 'manifest', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--authored-package', type=Path, action='append', required=True)
    parser.add_argument('--material-review', type=Path, default=ROOT / 'assets/external-hd-material-review.json')
    args = parser.parse_args()
    report = build(args.source, args.original, args.iso, args.manifest, args.authored_package, args.output,
                   args.material_review)
    s = report['summary']
    print(f"TEXTURE_PORT PASS files={len(report['textures'])} dds={s['external_preserved']} "
          f"authored={s['existing_authored_artwork'] + s['existing_authored_font']} "
          f"native_text={s['native_localized_text_surfaces']} original=unchanged runtime=user-test")
    print(args.output.resolve() / MANIFEST)


if __name__ == '__main__':
    main()
