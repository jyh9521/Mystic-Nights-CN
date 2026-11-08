#!/usr/bin/env python3
"""Independently check a texture-port transaction and its isolated rollback."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from _bootstrap import ROOT
from mysticnights.iso9660 import sha256_file, IsoImage
from mysticnights.texture_install import _plain_path, _json, profile_textures
from mysticnights.texture_bundle import MANIFEST, check_rows, check_source, identity
from mysticnights.texture_port import classify_files, parse_name, verify_external_partition, bind_material_review
from port_texture_pack import inventory, bind_native


def tree(folder: Path):
    if not folder.exists():
        return {}
    return {path.relative_to(folder).as_posix(): identity(path)
            for path in sorted(folder.rglob('*')) if path.is_file()}


def snapshot_profile(profile: Path, serial: str):
    root, folder = profile_textures(profile)
    protected = {}
    for name in ('inis', 'gamesettings', 'bios', 'memcards', 'sstates', 'cheats', 'patches'):
        protected.update({name + '/' + k: v for k, v in tree(root / name).items()})
    other_games = {k: v for k, v in tree(folder).items() if not k.startswith(serial + '/')}
    return {'profile': str(root), 'textures_directory': str(folder), 'serial': serial,
            'installed': tree(folder / serial / 'replacements'),
            'protected': protected, 'other_games': other_games}


def write_new(path, data):
    if path.exists():
        raise FileExistsError('Verification output must be a new file')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
    if _json(path.read_bytes()) != data:
        raise ValueError('Verification snapshot readback differs')


def verify_discs(snapshot):
    for label in ('original', 'localized'):
        row = snapshot[label]
        if identity(Path(row['path'])) != row['identity']:
            raise ValueError('Disc changed during texture-port transaction: ' + label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('baseline', 'snapshot', 'modified', 'rollback'))
    for name in ('source', 'profile', 'original', 'iso', 'manifest', 'output', 'package',
                 'snapshot', 'receipt', 'rollback-script', 'bash'):
        parser.add_argument('--' + name, type=Path)
    args = parser.parse_args(); version = _json((ROOT / 'assets/game-version.json').read_bytes()); serial = version['serial']
    required = {'baseline': ('manifest', 'original', 'iso', 'source', 'profile', 'output'),
                'snapshot': ('profile', 'output'),
                'modified': ('snapshot', 'package', 'profile', 'output'),
                'rollback': ('snapshot', 'receipt', 'rollback_script', 'bash', 'output')}
    if any(getattr(args, name) is None for name in required[args.phase]):
        parser.error('Missing inputs for phase ' + args.phase)
    if args.phase == 'baseline':
        manifest = _json(args.manifest.read_bytes())
        original, localized = identity(args.original), identity(args.iso)
        if original != manifest['original'] or original != version['iso'] or localized != manifest['modified']:
            raise ValueError('Baseline discs differ from selected build')
        files = inventory(args.source)
        report = {**snapshot_profile(args.profile, serial), 'source': str(args.source.resolve()),
                  'source_files': files, 'original': {'path': str(args.original.resolve()), 'identity': original},
                  'localized': {'path': str(args.iso.resolve()), 'identity': localized}}
        write_new(args.output, report)
        print(f"BASELINE PASS source={len(files)} installed={len(report['installed'])} original=verified localized=verified")
    elif args.phase == 'snapshot':
        report = snapshot_profile(args.profile, serial); write_new(args.output, report)
        print(f"SNAPSHOT PASS installed={len(report['installed'])} protected={len(report['protected'])}")
    elif args.phase == 'modified':
        before = _json(args.snapshot.read_bytes()); package = _plain_path(args.package)
        metadata = _json((package / MANIFEST).read_bytes()); _, rows = check_rows(metadata)
        diff = _json((package / 'DIFF_FILE.json').read_bytes())
        files = inventory(Path(before['source']))
        if files != before['source_files'] or files != diff['source_files']:
            raise ValueError('Original external DDS source changed')
        verify_discs(before)
        review = _json((ROOT / 'assets/graphics-source-review.json').read_bytes())
        bindings = bind_native(IsoImage(before['original']['path']), IsoImage(before['localized']['path']), review)
        if bindings != diff['native_bindings']:
            raise ValueError('Native source mapping changed')
        policy_bytes = (ROOT / 'assets/external-hd-material-review.json').read_bytes()
        policy = _json(policy_bytes)
        from mysticnights.texture_port import sha
        if (diff.get('material_review') != policy or policy.get('source_iso_sha256') != version['iso']['sha256']
                or metadata.get('material_review_sha256') != sha(policy_bytes)):
            raise ValueError('External visual material review binding differs')
        exclusions = bind_material_review(policy, files, bindings)
        kept, retired = classify_files(files, bindings, native_exclusions=exclusions)
        if retired != diff['retired']:
            raise ValueError('Retired source-group partition differs')
        verify_external_partition(rows, kept)
        allowed_roles = {'unchanged-external-material', 'existing-authored-font', 'existing-authored-artwork'}
        if any(row.get('role') not in allowed_roles for row in rows):
            raise ValueError('Unknown texture output role')
        by_original = {r['source_sha256']: r for r in bindings}
        authored = [r for r in rows if r['role'].startswith('existing-authored-')]
        if len(authored) != len(before['installed']) or {r['filename'] for r in authored} != set(before['installed']):
            raise ValueError('Authored PNG ownership differs from existing approved pack')
        for row in authored:
            native = by_original.get(row.get('original_source_sha256'))
            expected_disposition = ('runtime-font-atlas' if row['role'] == 'existing-authored-font'
                                    else 'localized-readable-text')
            if (native is None or native['disposition'] != expected_disposition
                    or row.get('native_source_sha256') != native['localized_sha256']):
                raise ValueError('Authored PNG native binding differs')
        native_fallback = metadata['native_fallback']
        authored_sources = {r['original_source_sha256'] for r in rows if r['role'].startswith('existing-authored-')}
        expected_fallback = [r for r in bindings if r['disposition'] == 'localized-readable-text'
                             and r['source_sha256'] not in authored_sources]
        if native_fallback != expected_fallback:
            raise ValueError('Native-localized text fallback closure differs')
        preserved_materials = [r for r in bindings if r['source_sha256'] in exclusions
            or r['disposition'] in ('retain-original-user-request', 'retain-unreadable-or-identifier')]
        if metadata.get('native_preserved_materials') != preserved_materials:
            raise ValueError('Native-preserved material closure differs')
        output_groups = {(parse_name(r['filename'])['texture_hash'], parse_name(r['filename'])['bits']) for r in rows}
        for row in native_fallback + preserved_materials:
            if tuple(row['localized_group']) in output_groups:
                raise ValueError('An unauthored texture would cover a native-localized text surface')
        for row in rows:
            check_source(package / row['path'], row)
        current = snapshot_profile(args.profile, serial)
        expected = {r['filename']: {k: r['file'][k] for k in ('size', 'sha256')} for r in rows}
        if tree(package / serial / 'replacements') != expected:
            raise ValueError('Package contains unowned replacement files')
        if current['installed'] != expected:
            raise ValueError('Installed files differ from exact package ownership closure')
        if current['protected'] != before['protected'] or current['other_games'] != before['other_games']:
            raise ValueError('Player profile or another game changed')
        for name, expected_identity in before['installed'].items():
            if current['installed'].get(name) != expected_identity:
                raise ValueError('Previously authored Chinese PNG changed')
        report = {'phase': 'modified', 'files': len(rows), 'source_files': len(files),
                  'native_text': len(native_fallback), 'native_material': len(preserved_materials),
                  'authored_unchanged': len(before['installed']),
                  'originals': 'unchanged', 'protected': 'unchanged', 'package': str(package),
                  'package_manifest': identity(package / MANIFEST), 'installed': current}
        write_new(args.output, report)
        print(f"MODIFIED PASS files={len(rows)} source={len(files)} authored={len(before['installed'])} "
              f"native_text={len(native_fallback)} native_material={len(preserved_materials)} "
              f"originals=unchanged protected=unchanged")
    else:
        before = _json(args.snapshot.read_bytes())
        command = [str(args.bash), str(args.rollback_script), str(args.receipt)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
        if result.returncode:
            print(result.stdout, end=''); print(result.stderr, end=''); raise SystemExit(result.returncode)
        current = snapshot_profile(Path(before['profile']), serial)
        if current != before:
            raise ValueError('Isolated rollback did not restore the complete previous profile')
        receipt = _json((args.receipt / 'receipt.json').read_bytes())
        if receipt['state'] != 'rolled-back':
            raise ValueError('Rollback receipt has not reached restored state')
        report = {'phase': 'rollback', 'command': subprocess.list2cmdline(command),
                  'stdout': result.stdout, 'stderr': result.stderr, 'exit_status': result.returncode,
                  'restored_files': len(before['installed']), 'profile_exact': True, 'state': receipt['state']}
        write_new(args.output, report)
        print(f"ROLLBACK PASS restored={len(before['installed'])} profile=byte-identical state=rolled-back modified_pack=retained")


if __name__ == '__main__':
    main()
