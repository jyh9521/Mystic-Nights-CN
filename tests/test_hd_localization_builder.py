"""Bounded, source-linked catalogue and background behavior without game inputs."""
import hashlib
import gzip
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src')); sys.path.insert(0, str(ROOT/'tools'))
spec = importlib.util.spec_from_file_location('hd_localization_builder_test', ROOT/'tools/build_hd_localization.py')
builder = importlib.util.module_from_spec(spec); spec.loader.exec_module(builder)


class HdLocalizationBuilderTests(unittest.TestCase):
    def test_native_rgba_uses_exact_full_palette_not_only_old_used_colors(self):
        data = bytearray(64+4); struct.pack_into('<HH', data, 36, 2, 2); data[64:] = bytes((0, 1, 2, 255))
        palette = [[index, 255-index, 30, index] for index in range(256)]
        image = builder.native_rgba(bytes(data), palette)
        self.assertEqual(image.getpixel((1, 1)), (255, 0, 30, 255))
        with self.assertRaises(ValueError):
            builder.native_rgba(bytes(data), palette[:255])

    def test_missing_external_capture_still_supplies_background_for_hd_letter_paint(self):
        data = bytearray(68); struct.pack_into('<HH', data, 36, 2, 2)
        palette = [[10, 20, 30, 128]]*256
        image, record = builder.canonical_base(bytes(data), palette, [], {}, Path('unused'))
        self.assertEqual(image.size, (8, 8)); self.assertEqual(image.getpixel((0, 0)), (10, 20, 30, 128))
        self.assertFalse(record['captured'])
        self.assertIn('background', record['kind'])  # This is not an unpainted-text fallback.

    def test_region_catalogue_requires_original_native_catalogue_bytes_and_bound_recipes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); native_bytes = b'{"locale":"zz-ZZ"}\n'
            recipe = {'source_sha256': 'a'*64, 'localized_native_sha256': 'b'*64}
            payload = json.dumps(recipe).encode(); (root/'recipe.json').write_bytes(payload)
            cat = {'format': 'hd-image-localization-catalogue', 'version': 1, 'scale': 4, 'locale': 'zz-ZZ',
                   'native_graphics_catalogue_sha256': hashlib.sha256(native_bytes).hexdigest(),
                   'textures': [{'source_sha256': 'a'*64, 'localized_native_sha256': 'b'*64,
                                 'path': 'recipe.json', 'sha256': hashlib.sha256(payload).hexdigest()}]}
            path = root/'catalogue.json'; path.write_text(json.dumps(cat))
            graphics = {'locale': 'zz-ZZ', '_source_bytes': native_bytes}
            self.assertEqual(len(builder.read_catalogue(path, graphics)[1]), 1)
            for mutation in (lambda c: c.update(native_graphics_catalogue_sha256='bad'),
                             lambda c: c['textures'][0].update(path='../escape.json'),
                             lambda c: c['textures'].append(dict(c['textures'][0])),
                             lambda c: c['textures'][0].update(sha256='bad')):
                changed = json.loads(json.dumps(cat)); mutation(changed); path.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):
                    builder.read_catalogue(path, graphics)

    def test_source_named_dds_cannot_be_an_arbitrary_png(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'pretend.dds'; Image.new('RGBA', (16, 16)).save(path, format='PNG')
            with self.assertRaises(ValueError):
                builder.load_dds(path)

    def test_compressed_recipe_is_bounded_and_reopened_not_cached(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            recipe={'source_sha256':'a'*64,'localized_native_sha256':'b'*64}
            raw=json.dumps(recipe).encode();stored=gzip.compress(raw,mtime=0)
            path=root/'region.json.gz';path.write_bytes(stored)
            row={'source_sha256':'a'*64,'localized_native_sha256':'b'*64,'encoding':'gzip-json',
                 'decoded_size':len(raw),'sha256':hashlib.sha256(stored).hexdigest()}
            recipes=builder.GuideRecipes({'a'*64:(row,path)})
            self.assertEqual(recipes['a'*64][1],recipe)
            row['decoded_size']+=1
            with self.assertRaisesRegex(ValueError,'decoded bound'):
                recipes['a'*64]
            row['decoded_size']-=1;path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed'):
                recipes['a'*64]

    def test_explicit_version_donor_rejects_changed_owner_palette_and_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'donor.dds'; source.write_bytes(b'not-a-dds')
            palette = [[10,20,30,128]]*256
            donor = {'source_sha256':'a'*64,'filename':'donor.dds','basis':'layout-and-exact-full-CLUT',
                     'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                     'raw_palette_sha256':hashlib.sha256(bytes(c for color in palette for c in color)).hexdigest(),
                     'size':[8,8]}
            with self.assertRaisesRegex(ValueError,'unbound'):
                builder.explicit_donor_base(donor,'b'*64,palette,root)
            changed = dict(donor,raw_palette_sha256='f'*64)
            with self.assertRaisesRegex(ValueError,'full native palette'):
                builder.explicit_donor_base(changed,'a'*64,palette,root)
            source.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'input changed'):
                builder.explicit_donor_base(donor,'a'*64,palette,root)


if __name__ == '__main__':
    unittest.main()
