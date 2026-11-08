"""Exact source-bound capture expansion; no full game files or optional dependency."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from mysticnights.hd_font import _replacement_info, tim2_replacement_identity
from mysticnights.hd_palette_variants import PaletteVariantError, recover_palette_variants, main


def digest(data):
    return int.from_bytes(hashlib.sha256(data).digest()[:8], 'big')


def texture(*, clut_bits=16, changed=False, palette_shift=0):
    size = 512 if clut_bits == 16 else 1024
    data = bytearray(64 + 256 + size)
    data[:8] = b'TIM2\x04\0\x01\0'
    struct.pack_into('<IIIHH', data, 16, len(data) - 16, size, 256, 48, 256)
    data[32:36] = bytes((0, 1, 0x81 if clut_bits == 16 else 0x83, 5))
    struct.pack_into('<HH', data, 36, 16, 16)
    struct.pack_into('<Q', data, 40, (19 << 20) | (4 << 26) | (4 << 30)
                     | ((2 if clut_bits == 16 else 0) << 51))
    data[64:320] = bytes(range(256))
    if changed:
        data[80:86] = b'\x00\x03\x05\x07\x09\x0b'
    for index in range(256):
        if clut_bits == 16:
            value = ((index + palette_shift) & 31) | (((index // 3) & 31) << 5) | (((index // 7) & 31) << 10)
            if index & 1:
                value |= 0x8000
            struct.pack_into('<H', data, 320 + index * 2, value)
        else:
            data[320 + index * 4:324 + index * 4] = bytes(((index + palette_shift) & 255, index // 2, index // 3,
                                                         128 if index & 1 else 0))
    return bytes(data)


def capture(original, *, ta1=128):
    profile = {'ta0': 0, 'ta1': ta1, 'aem': False} if original[34] in (1, 0x81) else None
    identity = tim2_replacement_identity(original, hash_function=digest, clut16_texa=profile)
    return identity['filename'].replace('.png', '.dds')


class HdPaletteVariantTests(unittest.TestCase):
    def call(self, sources, names):
        return recover_palette_variants(sources, names, hash_function=digest)

    def test_exact_clut16_full_byte_alpha_and_no_color_guessing(self):
        original, modified = texture(), texture(changed=True)
        names = [capture(original, ta1=alpha) for alpha in (0, 67, 128, 255)]
        report = self.call({'a': (original, modified)}, names)
        self.assertEqual(report['summary']['captured_files'], 4)
        for row in report['sources']['a']['variants']:
            palette = report['palettes'][row['palette_hash']]
            raw = bytes(c for color in palette['rgba'] for c in color)
            self.assertEqual(f'{digest(raw):016x}', row['palette_hash'])
            alpha = palette['matches'][0]['ta1']
            self.assertIn(alpha, (0, 67, 128, 255))
            expected = _replacement_info(original, {'ta0': 0, 'ta1': alpha, 'aem': False})
            self.assertEqual(raw, bytes(c for color in expected.palette for c in color))
            self.assertEqual(palette['rgba'][1][3], alpha)
            self.assertTrue(row['rgb_matches_owner_native'])
        self.assertTrue(any(p['rgba'][1][3] == 255 for p in report['palettes'].values()))

    def test_clut32_uses_exact_original_palette_and_preserves_captured_palette_key(self):
        original, modified = texture(clut_bits=32), texture(clut_bits=32, changed=True)
        name = capture(original); report = self.call({'b': (original, modified)}, [name])
        variant = report['sources']['b']['variants'][0]
        self.assertEqual(variant['filename'].split('-')[1], name.split('-')[1])
        self.assertEqual(report['palettes'][variant['palette_hash']]['matches'],
                         [{'source_id': 'b', 'kind': 'source-clut32'}])

    def test_csm1_physical_palette_order_matches_the_same_logical_colors(self):
        linear, changed = texture(), texture(changed=True)
        def csm1(data):
            out = bytearray(data); out[34] = 1
            for logical in range(256):
                physical = (logical & ~0x18) | ((logical & 8) << 1) | ((logical & 16) >> 1)
                out[320 + physical * 2:322 + physical * 2] = data[320 + logical * 2:322 + logical * 2]
            return bytes(out)
        source, modified = csm1(linear), csm1(changed)
        name = capture(source, ta1=255)
        report = self.call({'csm1': (source, modified)}, [name])
        actual = next(iter(report['palettes'].values()))['rgba']
        expected = _replacement_info(linear, {'ta0': 0, 'ta1': 255, 'aem': False})
        self.assertEqual(actual, [list(color) for color in expected.palette])

    def test_unverified_clut32_alpha_transform_is_not_silently_invented(self):
        original, modified = texture(clut_bits=32), texture(clut_bits=32, changed=True)
        another = bytearray(original)
        another[323::4] = bytes(67 if a else 0 for a in another[323::4])
        with self.assertRaisesRegex(ValueError, 'not recovered'):
            self.call({'a': (original, modified)}, [capture(bytes(another))])

    def test_shared_old_hash_expands_to_both_modified_hashes_without_overwriting(self):
        a, b = texture(), texture(clut_bits=32)
        ma, mb = bytearray(texture(changed=True)), bytearray(texture(clut_bits=32, changed=True))
        mb[100] ^= 1
        names = [capture(a, ta1=200), capture(b)]
        report = self.call({'a': (a, bytes(ma)), 'b': (b, bytes(mb))}, names)
        self.assertEqual(report['summary']['captured_groups'], 1)
        self.assertEqual(report['summary']['expanded_output_keys'], 4)
        self.assertEqual(report['summary']['unique_output_keys'], 4)
        self.assertEqual(len(report['sources']['a']['variants']), 2)
        self.assertEqual(len(report['sources']['b']['variants']), 2)
        self.assertNotEqual(report['sources']['a']['new_texture_hash'], report['sources']['b']['new_texture_hash'])
        self.assertTrue(any(not row['rgb_matches_owner_native'] for row in report['sources']['a']['variants']))

    def test_shared_modified_indices_share_one_key_with_explicit_multiple_owners(self):
        original = texture(); modified = texture(changed=True)
        report = self.call({'a': (original, modified), 'alias': (original, modified)}, [capture(original)])
        self.assertEqual(report['summary']['expanded_output_keys'], 2)
        self.assertEqual(report['summary']['unique_output_keys'], 1)
        self.assertEqual(next(iter(report['output_owners'].values())), ['a', 'alias'])

    def test_source_without_captured_group_gets_no_manufactured_palette_or_key(self):
        a, ma = texture(), texture(changed=True)
        b, mb = bytearray(texture()), bytearray(texture(changed=True))
        b[90] ^= 1; mb[90] ^= 1
        report = self.call({'captured': (a, ma), 'uncaptured': (bytes(b), bytes(mb))}, [capture(a)])
        self.assertEqual(report['sources']['uncaptured']['variants'], [])
        self.assertEqual(report['summary']['unique_output_keys'], 1)

    def test_changed_header_length_or_clut_is_rejected(self):
        original = texture(); modified = bytearray(texture(changed=True))
        mutations = [lambda b: b.__setitem__(40, b[40] ^ 1),
                     lambda b: b.__setitem__(-1, b[-1] ^ 1),
                     lambda b: b.append(0)]
        for mutate in mutations:
            changed = bytearray(modified); mutate(changed)
            with self.subTest(mutation=mutate), self.assertRaisesRegex(ValueError, 'header|length|CLUT'):
                self.call({'a': (original, bytes(changed))}, [capture(original)])

    def test_unknown_old_group_or_palette_is_not_a_silent_fallback(self):
        original = texture(); modified = texture(changed=True); name = capture(original)
        unknown_group = '123-' + name.split('-', 1)[1]
        unknown_palette = name.split('-')[0] + '-123-' + name.split('-')[2]
        for unknown, message in ((unknown_group, 'no original native'), (unknown_palette, 'not recovered')):
            with self.subTest(name=unknown), self.assertRaisesRegex(ValueError, message):
                self.call({'a': (original, modified)}, [unknown])

    def test_nonzero_ta0_profile_is_rejected_unless_separately_supported(self):
        original = texture(); modified = texture(changed=True)
        identity = tim2_replacement_identity(original, hash_function=digest,
            clut16_texa={'ta0': 9, 'ta1': 100, 'aem': False})
        with self.assertRaisesRegex(ValueError, 'not recovered'):
            self.call({'a': (original, modified)}, [identity['filename'].replace('.png', '.dds')])

    def test_malformed_names_paths_nonindexed_mips_and_duplicates_rejected(self):
        original = texture(); modified = texture(changed=True); name = capture(original)
        invalid = ['../' + name, name.replace('.dds', '.png'), name.replace('00001113', '00001100'),
                   name.replace('00001113', '00011113'), '0' + name, name.replace('.dds', '-mip1.dds')]
        for value in invalid:
            with self.subTest(name=value), self.assertRaises(ValueError):
                self.call({'a': (original, modified)}, [value])
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.call({'a': (original, modified)}, [name, name])

    def test_invalid_source_pairs_or_hash_results_are_rejected(self):
        a, ma = texture(), texture(changed=True); name = capture(a)
        for sources in ({}, {'': (a, ma)}, {'a': (a,)}, {'a': (bytearray(a), ma)}):
            with self.assertRaises(ValueError):
                self.call(sources, [name])
        for fake in (lambda data: -1, lambda data: 1 << 64, lambda data: True, lambda data: 'hash'):
            with self.assertRaisesRegex(ValueError, 'u64'):
                recover_palette_variants({'a': (a, ma)}, [name], hash_function=fake)

    def test_complete_result_roundtrips_as_json(self):
        a, ma = texture(), texture(changed=True)
        report = self.call({'stable-source': (a, ma)}, [capture(a, ta1=200)])
        self.assertEqual(json.loads(json.dumps(report)), report)
        self.assertEqual(report['summary']['unrecovered'], 0)

    def test_cli_rebuilds_from_bound_file_recipe_reopens_and_rejects_overwrite_or_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); original, modified = texture(), texture(changed=True)
            (root / 'before.tm2').write_bytes(original); (root / 'after.tm2').write_bytes(modified)
            recipe = {'format': 'hd-palette-variant-inputs', 'version': 1,
                      'sources': [{'id': 'sample', 'original': 'before.tm2', 'modified': 'after.tm2',
                                   'original_sha256': hashlib.sha256(original).hexdigest(),
                                   'modified_sha256': hashlib.sha256(modified).hexdigest()}],
                      'captured_dds_names': [capture(original, ta1=255)]}
            recipe_path = root / 'recipe.json'; recipe_path.write_text(json.dumps(recipe), encoding='utf8')
            output = root / 'variants.json'
            with patch('mysticnights.hd_palette_variants._xxh3', side_effect=digest), patch('builtins.print'):
                main(['--recipe', str(recipe_path), '--output', str(output)])
                report = json.loads(output.read_text('utf8'))
                self.assertEqual(report['summary']['captured_files'], 1)
                with self.assertRaises(FileExistsError):
                    main(['--recipe', str(recipe_path), '--output', str(output)])
                (root / 'after.tm2').write_bytes(b'changed source')
                another = root / 'another.json'
                with self.assertRaisesRegex(ValueError, 'SHA-256'):
                    main(['--recipe', str(recipe_path), '--output', str(another)])
                self.assertFalse(another.exists())


if __name__ == '__main__':
    unittest.main()
