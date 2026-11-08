"""Bounded-memory, file-backed transactions for large DDS/PNG texture bundles."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile

from .iso9660 import sha256_file
from .texture_install import (_plain_path, _atomic_write, _json, _mkdir_chain,
                              _prune_created, profile_textures, TextureInstallError)
from .texture_port import parse_name, dds_info, verify_png


MANIFEST = 'texture-port-manifest.json'


def identity(path: Path):
    path = _plain_path(path)
    if not path.exists():
        return None
    if not path.is_file():
        raise TextureInstallError('Bundle path is not a regular file')
    return {'size': path.stat().st_size, 'sha256': sha256_file(path)}


def check_rows(metadata: dict) -> tuple[str, list[dict]]:
    import re
    if (metadata.get('format') != 'pcsx2-source-bound-texture-port' or metadata.get('version') != 1
            or type(metadata.get('version')) is not int or metadata.get('scale') != 4
            or type(metadata.get('scale')) is not int):
        raise TextureInstallError('Unknown texture bundle format/scale')
    serial = metadata.get('serial')
    if not isinstance(serial, str) or not re.fullmatch(r'[A-Z]{4}-[0-9]{5}', serial):
        raise TextureInstallError('Invalid texture bundle serial')
    rows = metadata.get('textures'); seen = set()
    if not isinstance(rows, list) or not rows:
        raise TextureInstallError('Texture bundle has no owned files')
    for row in rows:
        name = row.get('filename'); parsed = parse_name(name)
        path = f'{serial}/replacements/{name}'
        # DDS and PNG with the same key are a loader collision, not two files.
        key = name.rsplit('.', 1)[0]
        if row.get('path') != path or key in seen:
            raise TextureInstallError('Duplicate/escaping texture bundle path or loader key')
        seen.add(key)
        media = row.get('file')
        if (not isinstance(media, dict) or type(media.get('size')) is not int or media['size'] < 1
                or not re.fullmatch(r'[0-9a-f]{64}', str(media.get('sha256', '')))
                or any(type(media.get(k)) is not int or media[k] != parsed[k] * 4 or media[k] > 16384
                       for k in ('width', 'height'))):
            raise TextureInstallError('Invalid texture bundle file identity/dimensions')
    return serial, rows


def check_source(path: Path, row: dict) -> None:
    media = row['file']
    if identity(path) != {k: media[k] for k in ('size', 'sha256')}:
        raise TextureInstallError('Texture bundle source integrity changed')
    if path.suffix == '.dds':
        with path.open('rb') as stream:
            info = dds_info(stream.read(128), media['size'])
        if (info['width'], info['height']) != (media['width'], media['height']):
            raise TextureInstallError('DDS bundle dimensions changed')
    else:
        verify_png(path.read_bytes(), {'png': media})


def copy_atomic(source: Path, target: Path, expected: dict) -> None:
    _plain_path(source); _plain_path(target); _plain_path(target.parent)
    descriptor, temporary = tempfile.mkstemp(prefix='.texture-bundle-', dir=target.parent)
    try:
        with os.fdopen(descriptor, 'wb') as output, source.open('rb') as stream:
            shutil.copyfileobj(stream, output, length=1024 * 1024)
            output.flush(); os.fsync(output.fileno())
        temporary = Path(temporary)
        if identity(temporary) != expected:
            raise TextureInstallError('Texture copy hash changed during transaction')
        os.replace(temporary, target)
        if identity(target) != expected:
            raise TextureInstallError('Texture copy readback changed')
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def save(receipt: Path, report: dict):
    data = (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode('utf8')
    _atomic_write(receipt / 'receipt.json', data)
    if (receipt / 'receipt.json').read_bytes() != data:
        raise TextureInstallError('Bundle receipt readback changed')


def _restore_before(receipt: Path, records: list[dict]):
    for row in records:
        actual = identity(Path(row['target']))
        if actual not in (row['before'], row['after']):
            raise TextureInstallError('Bundle recovery target concurrently changed')
    for row in reversed(records):
        target = Path(row['target'])
        if identity(target) == row['before']:
            continue
        if row['before'] is None:
            target.unlink()
        else:
            copy_atomic(receipt / row['backup'], target, row['before'])


def install(package: Path, profile: Path, receipt: Path) -> dict:
    package, receipt = _plain_path(package), _plain_path(receipt)
    root, folder = profile_textures(profile)
    if receipt.exists():
        raise FileExistsError('Texture bundle receipt must be new')
    if any(a.is_relative_to(b) or b.is_relative_to(a)
           for a, b in ((receipt, package), (receipt, folder), (package, folder))):
        raise TextureInstallError('Bundle source/receipt/destination overlap')
    metadata_bytes = (package / MANIFEST).read_bytes(); metadata = _json(metadata_bytes)
    serial, rows = check_rows(metadata); records = []
    ini = root / 'inis/PCSX2.ini'; ini_before = identity(ini)
    # Every source and destination is preflighted without retaining image bytes.
    for index, row in enumerate(rows):
        source = _plain_path(package / row['path']); target = _plain_path(folder / row['path'])
        if not source.is_relative_to(package) or target.parent != folder / serial / 'replacements':
            raise TextureInstallError('Texture bundle source/target escaped')
        check_source(source, row)
        # A stale other-extension key would otherwise make lookup ambiguous.
        alternate = target.with_suffix('.png' if target.suffix == '.dds' else '.dds')
        if alternate.exists():
            raise TextureInstallError('Another extension already owns this replacement key')
        before = identity(target)
        after = {k: row['file'][k] for k in ('size', 'sha256')}
        records.append({'path': row['path'], 'target': str(target), 'before': before,
                        'after': after,
                        'backup': None if before is None or before == after else f'before/{index}.bin'})
    receipt.mkdir(parents=True); (receipt / 'before').mkdir()
    _atomic_write(receipt / 'package-manifest.json', metadata_bytes)
    for row in records:
        if row['backup'] is not None:
            copy_atomic(Path(row['target']), receipt / row['backup'], row['before'])
    from .texture_port import sha
    report = {'format': 'texture-bundle-install-receipt', 'version': 1, 'state': 'prepared',
              'profile': str(root), 'textures_directory': str(folder), 'serial': serial,
              'package': str(package), 'manifest_sha256': sha(metadata_bytes),
              'global_ini': ini_before, 'created_directories': [], 'files': records}
    save(receipt, report); attempted = []; created = []
    try:
        if identity(ini) != ini_before or profile_textures(root)[1] != folder:
            raise TextureInstallError('PCSX2 profile changed during bundle installation')
        created = _mkdir_chain(folder / serial / 'replacements')
        report['created_directories'] = [str(p) for p in created]; save(receipt, report)
        for row in records:
            target = Path(row['target'])
            if identity(target) != row['before']:
                raise TextureInstallError('Bundle target changed during installation')
            attempted.append(row)
            if row['before'] != row['after']:
                copy_atomic(package / row['path'], target, row['after'])
        if identity(ini) != ini_before:
            raise TextureInstallError('PCSX2 INI changed during bundle installation')
        report['state'] = 'installed'; save(receipt, report)
    except BaseException:
        try:
            _restore_before(receipt, attempted); _prune_created(created)
            report['state'] = 'aborted-restored'; save(receipt, report)
        except BaseException:
            report['state'] = 'recovery-blocked'; save(receipt, report)
            raise
        raise
    return report


def rollback(receipt: Path) -> dict:
    from .texture_port import sha
    receipt = _plain_path(receipt); report = _json((receipt / 'receipt.json').read_bytes())
    if (report.get('format') != 'texture-bundle-install-receipt' or report.get('version') != 1
            or report.get('state') not in ('installed', 'prepared', 'rolling-back')):
        raise TextureInstallError('Invalid texture bundle rollback state/format')
    previous_state = report['state']
    metadata_bytes = (receipt / 'package-manifest.json').read_bytes()
    if sha(metadata_bytes) != report.get('manifest_sha256'):
        raise TextureInstallError('Bundle rollback manifest changed')
    serial, sources = check_rows(_json(metadata_bytes))
    root, folder = profile_textures(report['profile'])
    if str(folder) != report.get('textures_directory') or serial != report.get('serial'):
        raise TextureInstallError('Bundle rollback profile changed')
    ini = root / 'inis/PCSX2.ini'; ini_before = identity(ini)
    records = report.get('files')
    if not isinstance(records, list) or len(records) != len(sources):
        raise TextureInstallError('Incomplete bundle rollback file list')
    initial = []
    for index, (row, source) in enumerate(zip(records, sources)):
        expected = _plain_path(folder / source['path'])
        actual = identity(expected)
        if (row.get('path') != source['path'] or row.get('target') != str(expected)
                or row.get('after') != {k: source['file'][k] for k in ('size', 'sha256')}
                or (actual != row['after'] if previous_state == 'installed'
                    else actual not in (row.get('before'), row['after']))):
            raise TextureInstallError('Bundle rollback target changed')
        initial.append(actual)
        if row.get('before') == row['after'] and row.get('backup') is None:
            # An unchanged file was never written. Its original bytes are the
            # already-verified after bytes, so a second multi-GiB copy is not a
            # rollback dependency. Legacy receipts with backups remain valid.
            pass
        elif row.get('before') is not None:
            if (row.get('backup') != f'before/{index}.bin'
                    or identity(receipt / row['backup']) != row['before']):
                raise TextureInstallError('Bundle rollback backup changed')
        elif row.get('backup') is not None:
            raise TextureInstallError('Invalid bundle rollback backup')
    allowed = {folder, folder / serial, folder / serial / 'replacements', *folder.parents}
    created = [_plain_path(p) for p in report.get('created_directories', [])]
    if len(created) != len(set(created)) or any(p not in allowed for p in created):
        raise TextureInstallError('Invalid bundle rollback directories')
    attempted = []
    try:
        report['state'] = 'rolling-back'; save(receipt, report)
        for row, expected_initial in zip(records, initial):
            if identity(Path(row['target'])) != expected_initial:
                raise TextureInstallError('Bundle rollback target concurrently changed')
            attempted.append((row, expected_initial))
            _restore_before(receipt, [row])
        if identity(ini) != ini_before or profile_textures(root)[1] != folder:
            raise TextureInstallError('Bundle profile concurrently changed during rollback')
        report['state'] = 'rolled-back'; save(receipt, report)
    except BaseException:
        package = _plain_path(report['package'])
        try:
            for row, expected_initial in reversed(attempted):
                if identity(Path(row['target'])) not in (row['before'], row['after']):
                    raise TextureInstallError('Bundle rollback recovery target changed')
                if expected_initial == row['before']:
                    _restore_before(receipt, [row])
                else:
                    copy_atomic(package / row['path'], Path(row['target']), row['after'])
            report['state'] = previous_state; save(receipt, report)
        except BaseException:
            report['state'] = 'recovery-blocked'; save(receipt, report)
            raise
        raise
    _prune_created(created)
    return report
