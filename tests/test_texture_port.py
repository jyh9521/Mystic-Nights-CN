"""Source-group migration, no invented CLUTs and bounded mixed DDS/PNG install."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from mysticnights.texture_port import (parse_name, dds_info, native_group, classify_files,
                                      rgba32_hash_payload, verify_external_partition, bind_material_review)
from mysticnights.texture_bundle import (check_rows, check_source, identity, install, rollback,
                                        copy_atomic, MANIFEST)


def dds(width=64, height=64):
    data = bytearray(128 + ((width + 3) // 4) * ((height + 3) // 4) * 16)
    data[:4] = b'DDS '
    for offset, value in ((4, 124), (12, height), (16, width), (76, 32), (80, 4)):
        struct.pack_into('<I', data, offset, value)
    data[84:88] = b'DXT5'
    return bytes(data)


class SourceGroupTests(unittest.TestCase):
    def test_indexed_and_no_palette_names(self):
        a = parse_name('123-a-00001113.dds'); b = parse_name('123-00001100.dds')
        self.assertEqual((a['psm'], a['palette_hash'], a['width']), (19, '000000000000000a', 16))
        self.assertEqual((b['psm'], b['palette_hash'], b['height']), (0, None, 16))

    def test_names_reject_aliases_unknown_psm_palette_and_paths(self):
        for name in ('../a-b-00001113.dds', '01-a-00001113.dds', 'a-00001113.dds',
                     'a-b-00001100.dds', 'a-b-00011113.dds', 'a-b-00001114.dds'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                parse_name(name)

    def test_dds_complete_length_and_profile(self):
        data = dds()
        self.assertEqual(dds_info(data[:128], len(data))['width'], 64)
        for corrupt in (data[:-1], data[:84] + b'DXT1' + data[88:], data[:28] + b'\x02\0\0\0' + data[32:]):
            with self.assertRaises(ValueError):
                dds_info(corrupt[:128], len(corrupt))

    def test_32bit_block_order_independent_known_first_rows(self):
        source = b''.join(i.to_bytes(4, 'little') for i in range(64))
        out = rgba32_hash_payload(source, 8, 8)
        words = struct.unpack('<64I', out)
        self.assertEqual(words[:16], (0, 1, 8, 9, 2, 3, 10, 11, 4, 5, 12, 13, 6, 7, 14, 15))
        self.assertEqual(set(words), set(range(64)))
        with self.assertRaises(ValueError):
            rgba32_hash_payload(source, 7, 8)

    def test_group_hash_does_not_invent_clut16_alpha(self):
        data = bytearray(64 + 256 + 512)
        data[:8] = b'TIM2\x04\0\x01\0'
        struct.pack_into('<IIIHH', data, 16, len(data) - 16, 512, 256, 48, 256)
        data[32:36] = bytes((0, 1, 1, 5))
        struct.pack_into('<HH', data, 36, 16, 16)
        struct.pack_into('<Q', data, 40, (19 << 20) | (4 << 26) | (4 << 30) | (2 << 51))
        seen = []
        self.assertEqual(native_group(bytes(data), digest=lambda x: seen.append(x) or 42),
                         ('000000000000002a', '00001113'))
        self.assertEqual(len(seen[0]), 256)  # index blocks only, never guessed palette RGBA

    def test_shared_group_and_all_lighting_palettes_retired(self):
        files = [{'filename': f'abc-{p:x}-00001113.dds'} for p in (1, 2, 3)]
        bindings = [{'source_group': ['0000000000000abc', '00001113'], 'source_sha256': 'a',
                     'localized_sha256': 'b', 'disposition': 'localized-readable-text'},
                    {'source_group': ['0000000000000abc', '00001113'], 'source_sha256': 'c',
                     'localized_sha256': 'd', 'disposition': 'localized-readable-text'}]
        kept, retired = classify_files(files, bindings)
        self.assertEqual(kept, []); self.assertEqual(len(retired), 3)
        self.assertTrue(all(r['source_members'] == ['a', 'c'] for r in retired))

    def test_unchanged_font_group_still_retires_external_font(self):
        files = [{'filename': 'abc-1-00001113.dds'}]
        binding = {'source_group': ['0000000000000abc', '00001113'], 'source_sha256': 'a',
                   'localized_sha256': 'a', 'disposition': 'runtime-font-atlas'}
        self.assertEqual(classify_files(files, [binding])[0], [])

    def test_unknown_and_changed_non_text_groups_do_not_silently_pass(self):
        files = [{'filename': 'abc-1-00001113.dds'}, {'filename': 'def-1-00001113.dds'}]
        binding = {'source_group': ['0000000000000abc', '00001113'], 'source_sha256': 'a',
                   'localized_sha256': 'b', 'disposition': 'no-readable-localizable-prose'}
        kept, retired = classify_files(files, [binding])
        self.assertFalse(kept)
        self.assertEqual([r['reason'] for r in retired], ['changed-native-group', 'unbound-source-group'])

    def test_valid_dds_and_synchronized_output_manifest_tamper_is_rejected(self):
        original = dds(); changed = bytearray(original); changed[-1] ^= 1
        # Both are valid same-size BC3 files; self-consistent destination metadata
        # is insufficient to demonstrate byte preservation from the source.
        self.assertEqual(dds_info(changed[:128], len(changed)), dds_info(original[:128], len(original)))
        name = 'abc-1-00001113.dds'
        source = {'filename': name, 'size': len(original), 'sha256': hashlib.sha256(original).hexdigest(),
                  'width': 64, 'height': 64, 'source_members': ['native-source']}
        row = {'filename': name, 'role': 'unchanged-external-material', 'native_sources': ['native-source'],
               'file': {k: source[k] for k in ('size', 'sha256', 'width', 'height')}}
        verify_external_partition([row], [source])
        row['file']['sha256'] = hashlib.sha256(changed).hexdigest()
        with self.assertRaisesRegex(ValueError, 'original DDS'):
            verify_external_partition([row], [source])

    def test_native_ownership_or_extra_duplicate_rows_cannot_pass_by_filename_set(self):
        source = {'filename': 'abc-1-00001113.dds', 'size': 128, 'sha256': 'a' * 64,
                  'width': 64, 'height': 64, 'source_members': ['a']}
        row = {'filename': source['filename'], 'role': 'unchanged-external-material',
               'native_sources': ['wrong-native'],
               'file': {k: source[k] for k in ('size', 'sha256', 'width', 'height')}}
        with self.assertRaisesRegex(ValueError, 'native source'):
            verify_external_partition([row], [source])
        row['native_sources'] = ['a']
        with self.assertRaisesRegex(ValueError, 'closure'):
            verify_external_partition([row, row], [source])

    def test_exact_original_and_unreadable_art_never_gain_external_new_ink(self):
        files = [{'filename': 'abc-1-00001113.dds'}, {'filename': 'def-1-00001113.dds'}]
        bindings = [{'source_group': [f'{key:016x}', '00001113'], 'source_sha256': str(key),
                     'localized_sha256': str(key), 'disposition': disposition}
                    for key, disposition in ((0xabc, 'retain-original-user-request'),
                                             (0xdef, 'retain-unreadable-or-identifier'))]
        kept, retired = classify_files(files, bindings)
        self.assertEqual(kept, [])
        self.assertEqual([r['reason'] for r in retired], ['native-preserved-artwork-group'] * 2)

    def test_reviewed_material_exclusion_retires_all_palettes_and_shared_sources(self):
        files = [{'filename': f'abc-{p:x}-00001113.dds'} for p in (1, 2, 3)]
        bindings = [{'source_group': ['0000000000000abc', '00001113'], 'source_sha256': value,
                     'localized_sha256': value, 'disposition': 'no-readable-localizable-prose'} for value in ('a', 'b')]
        kept, retired = classify_files(files, bindings, native_exclusions={'b'})
        self.assertFalse(kept); self.assertEqual(len(retired), 3)
        self.assertTrue(all(r['reason'] == 'reviewed-material-geometry-group' for r in retired))
        with self.assertRaisesRegex(ValueError, 'unknown native'):
            classify_files(files, bindings, native_exclusions={'unknown'})

    def test_visual_review_is_bound_to_exact_external_inventory_and_known_native_sources(self):
        files = [{'filename': 'abc-1-00001113.dds', 'sha256': 'a' * 64}]
        digest = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
        policy = {'format': 'external-hd-material-review', 'version': 1, 'external_inventory_sha256': digest,
                  'native_exclusions': [{'source_sha256': 'native-a', 'reason': 'mesh topology changed'}]}
        bindings = [{'source_sha256': 'native-a'}]
        self.assertEqual(bind_material_review(policy, files, bindings), {'native-a'})
        for mutation in (lambda p: p.update(external_inventory_sha256='bad'),
                         lambda p: p['native_exclusions'].append(dict(p['native_exclusions'][0])),
                         lambda p: p['native_exclusions'][0].update(source_sha256='unknown')):
            changed = json.loads(json.dumps(policy)); mutation(changed)
            with self.assertRaises(ValueError):
                bind_material_review(changed, files, bindings)


class BundleTransactionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.profile = self.root / 'profile'
        (self.profile / 'inis').mkdir(parents=True)
        self.ini = self.profile / 'inis/PCSX2.ini'
        self.ini.write_bytes(b'[Folders]\r\nTextures=../textures\r\n')
        self.folder = self.root / 'textures'; self.package = self.root / 'package'; self.package.mkdir()
        self.receipt = self.root / 'receipt'; self.rows = []
        for name in ('123-a-00001113.dds', '234-00001100.dds', '345-a-00001113.png'):
            relative = 'TEST-12345/replacements/' + name
            path = self.package / relative; path.parent.mkdir(parents=True, exist_ok=True)
            if name.endswith('.dds'):
                path.write_bytes(dds())
            else:
                Image.new('RGBA', (64, 64), (10, 80, 90, 128)).save(path)
            self.rows.append({'filename': name, 'path': relative,
                              'file': {**identity(path), 'width': 64, 'height': 64}})
        self.metadata = {'format': 'pcsx2-source-bound-texture-port', 'version': 1,
                         'serial': 'TEST-12345', 'scale': 4, 'textures': self.rows}
        self.save()

    def save(self):
        (self.package / MANIFEST).write_text(json.dumps(self.metadata), encoding='utf8')

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*')
                if p.is_file() and not p.is_relative_to(self.receipt)}

    def test_mixed_pack_install_and_rollback_exact(self):
        target = self.folder / self.rows[0]['path']; target.parent.mkdir(parents=True)
        target.write_bytes(b'old bytes')
        unrelated = self.folder / 'OTHER-11111/retain.dat'; unrelated.parent.mkdir(); unrelated.write_bytes(b'save')
        before = self.snapshot(); result = install(self.package, self.profile, self.receipt)
        self.assertEqual(result['state'], 'installed')
        for row in self.rows:
            self.assertEqual((self.folder / row['path']).read_bytes(), (self.package / row['path']).read_bytes())
        self.assertEqual(rollback(self.receipt)['state'], 'rolled-back')
        self.assertEqual(self.snapshot(), before)

    def test_identical_existing_material_is_never_copied_or_backed_up(self):
        target = self.folder / self.rows[0]['path']; target.parent.mkdir(parents=True)
        target.write_bytes((self.package / self.rows[0]['path']).read_bytes())
        before = self.snapshot(); report = install(self.package, self.profile, self.receipt)
        self.assertEqual(report['files'][0]['before'], report['files'][0]['after'])
        self.assertIsNone(report['files'][0]['backup'])
        self.assertFalse((self.receipt / 'before/0.bin').exists())
        self.assertEqual(rollback(self.receipt)['state'], 'rolled-back')
        self.assertEqual(self.snapshot(), before)

    def test_all_sources_preflight_before_any_target_or_receipt(self):
        (self.package / self.rows[-1]['path']).write_bytes(b'corrupt')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'integrity'):
            install(self.package, self.profile, self.receipt)
        self.assertFalse(self.receipt.exists()); self.assertEqual(self.snapshot(), before)

    def test_other_extension_loader_key_collision_rejected(self):
        target = (self.folder / self.rows[0]['path']).with_suffix('.png')
        target.parent.mkdir(parents=True); target.write_bytes(b'player file')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'extension'):
            install(self.package, self.profile, self.receipt)
        self.assertEqual(self.snapshot(), before); self.assertFalse(self.receipt.exists())

    def test_duplicate_key_in_manifest_is_not_resolved_by_extension_priority(self):
        row = dict(self.rows[0]); row['filename'] = row['filename'].replace('.dds', '.png')
        row['path'] = row['path'].replace('.dds', '.png'); self.metadata['textures'].append(row)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            check_rows(self.metadata)

    def test_last_target_tamper_prevents_all_rollback_writes(self):
        install(self.package, self.profile, self.receipt)
        (self.folder / self.rows[-1]['path']).write_bytes(b'player edit')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'target changed'):
            rollback(self.receipt)
        self.assertEqual(self.snapshot(), before)

    def test_backup_and_incomplete_receipt_cannot_restore_first_target(self):
        target = self.folder / self.rows[-1]['path']; target.parent.mkdir(parents=True); target.write_bytes(b'prior')
        result = install(self.package, self.profile, self.receipt)
        backup = self.receipt / result['files'][-1]['backup']; backup.write_bytes(b'bad')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'backup'):
            rollback(self.receipt)
        self.assertEqual(self.snapshot(), before)
        result['files'].pop(); (self.receipt / 'receipt.json').write_text(json.dumps(result))
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            rollback(self.receipt)
        self.assertEqual(self.snapshot(), before)

    def test_failure_during_copy_restores_prior_file_and_removes_created_files(self):
        target = self.folder / self.rows[0]['path']; target.parent.mkdir(parents=True); target.write_bytes(b'prior')
        before = self.snapshot(); calls = []
        def fail_on_second_material(source, target, expected):
            if target.parent == self.folder / 'TEST-12345/replacements':
                calls.append(target)
                if len(calls) == 2:
                    raise OSError('injected disk failure')
            return copy_atomic(source, target, expected)
        with patch('mysticnights.texture_bundle.copy_atomic', side_effect=fail_on_second_material):
            with self.assertRaisesRegex(OSError, 'injected'):
                install(self.package, self.profile, self.receipt)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(json.loads((self.receipt / 'receipt.json').read_text())['state'], 'aborted-restored')

    def test_ini_change_and_receipt_path_forgery_block_rollback(self):
        install(self.package, self.profile, self.receipt); self.ini.write_bytes(b'[Folders]\nTextures=../elsewhere\n')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'profile changed'):
            rollback(self.receipt)
        self.assertEqual(self.snapshot(), before)

    def test_unrelated_later_ini_preferences_are_preserved_during_rollback(self):
        install(self.package, self.profile, self.receipt)
        current = self.ini.read_bytes() + b'[UI]\nTheme=changed-by-player\n'
        self.ini.write_bytes(current)
        self.assertEqual(rollback(self.receipt)['state'], 'rolled-back')
        self.assertEqual(self.ini.read_bytes(), current)

    def test_interrupted_prepared_install_recovers_mixed_before_after_states(self):
        target = self.folder / self.rows[0]['path']; target.parent.mkdir(parents=True); target.write_bytes(b'prior')
        before = self.snapshot(); report = install(self.package, self.profile, self.receipt)
        # Simulate a process killed after the first write, using its durable plan.
        for row in report['files'][1:]:
            Path(row['target']).unlink()
        report['state'] = 'prepared'
        (self.receipt / 'receipt.json').write_text(json.dumps(report))
        self.assertEqual(rollback(self.receipt)['state'], 'rolled-back')
        self.assertEqual(self.snapshot(), before)

    def test_interrupted_rollback_can_resume_from_rolling_back_plan(self):
        before = self.snapshot(); report = install(self.package, self.profile, self.receipt)
        Path(report['files'][0]['target']).unlink()
        report['state'] = 'rolling-back'
        (self.receipt / 'receipt.json').write_text(json.dumps(report))
        self.assertEqual(rollback(self.receipt)['state'], 'rolled-back')
        self.assertEqual(self.snapshot(), before)

    def test_failed_rollback_restores_complete_installed_after_state(self):
        for row in (self.rows[0], self.rows[-1]):
            target = self.folder / row['path']; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'prior texture')
        install(self.package, self.profile, self.receipt); before = self.snapshot(); raised = []
        def fail_last_restore(source, target, expected):
            if (source.parent == self.receipt / 'before' and target.name == self.rows[-1]['filename']
                    and not raised):
                raised.append(True); raise OSError('injected restore failure')
            return copy_atomic(source, target, expected)
        with patch('mysticnights.texture_bundle.copy_atomic', side_effect=fail_last_restore):
            with self.assertRaisesRegex(OSError, 'restore failure'):
                rollback(self.receipt)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(json.loads((self.receipt / 'receipt.json').read_text())['state'], 'installed')
        self.assertEqual(rollback(self.receipt)['state'], 'rolled-back')

    def test_prepared_third_state_blocks_complete_rollback_before_writes(self):
        report = install(self.package, self.profile, self.receipt); report['state'] = 'prepared'
        (self.receipt / 'receipt.json').write_text(json.dumps(report))
        (self.folder / self.rows[-1]['path']).write_bytes(b'third-party modification')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'target changed'):
            rollback(self.receipt)
        self.assertEqual(self.snapshot(), before)

    def test_png_hash_recomputed_does_not_hide_bad_media(self):
        path = self.package / self.rows[-1]['path']; path.write_bytes(b'not a png')
        self.rows[-1]['file'].update(identity(path)); self.save()
        with self.assertRaises(Exception):
            install(self.package, self.profile, self.receipt)
        self.assertFalse(self.receipt.exists()); self.assertFalse(self.folder.exists())

    def test_wrong_size_dds_and_path_escape_are_rejected(self):
        self.rows[0]['file']['width'] = 128
        with self.assertRaisesRegex(ValueError, 'dimensions'):
            check_rows(self.metadata)
        self.rows[0]['file']['width'] = 64; self.rows[0]['path'] = '../escape.dds'
        with self.assertRaisesRegex(ValueError, 'escaping'):
            check_rows(self.metadata)


if __name__ == '__main__':
    unittest.main()
