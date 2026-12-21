"""Real HD master detail with locked original localized sample geometry."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from mysticnights.hd_image_localization import (HdImageLocalizationError, compose_localized_surface, sample_native,
                                              verify_surface, region_mask, _project_bytes,
                                              disjoint_rectangles, encode_guide_regions, decode_guide_regions)


class HdImageLocalizationTests(unittest.TestCase):
    def setUp(self):
        self.native = Image.new('RGBA', (4, 4), (100, 70, 130, 60))
        self.base = Image.new('RGBA', (16, 16), (12, 22, 32, 42))
        raw = bytes(c for y in range(16) for x in range(16) for c in ((x*17)%256, (y*17)%256, ((x+y)*11)%256, 255))
        self.guide = Image.frombytes('RGBA', (16, 16), raw); self.regions = [[1, 1, 2, 2]]

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_native_color_geometry_and_hd_exterior_are_exact(self):
        output, proof = compose_localized_surface(self.base, self.guide, self.native, self.regions)
        self.assertEqual(verify_surface(output, self.base, self.native, self.regions)['native_grid'], 'exact')
        self.assertGreater(proof['genuine_detail_cells'], 0)
        down = sample_native(output)
        for y in (1, 2):
            for x in (1, 2):
                self.assertEqual(down.getpixel((x, y)), self.native.getpixel((x, y)))
        self.assertEqual(output.crop((0, 0, 4, 4)).tobytes(), self.base.crop((0, 0, 4, 4)).tobytes())

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_real_detail_is_not_nearest_or_bilinear_native_enlargement(self):
        output, _ = compose_localized_surface(self.base, self.guide, self.native, self.regions)
        patch = output.crop((4, 4, 8, 8))
        self.assertGreater(len(set(patch.get_flattened_data())), 1)
        nearest = self.native.resize((16, 16), Image.Resampling.NEAREST)
        self.assertNotEqual(patch.tobytes(), nearest.crop((4, 4, 8, 8)).tobytes())

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_saturated_transparent_and_full_byte_alpha_clipping(self):
        for color in ((0, 255, 0, 0), (255, 0, 255, 255), (1, 254, 127, 254)):
            native = Image.new('RGBA', (4, 4), color)
            out, _ = compose_localized_surface(self.base, self.guide, native, [[0, 0, 4, 4]], guide_alpha_peak=255)
            self.assertEqual(sample_native(out).tobytes(), native.tobytes())

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_exact_projection_randomized_including_clipped_guides(self):
        rng = np.random.default_rng(223)
        detail = rng.uniform(-300, 600, (500, 16)); targets = rng.integers(0, 256, 500, dtype=np.uint8)
        out = _project_bytes(detail, targets)
        self.assertTrue(np.array_equal(out.astype('uint16').sum(1), targets.astype('uint16')*16))

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_unknown_region_dimensions_modes_and_parameters_fail(self):
        for regions in ([], [[0, 0, 0, 1]], [[-1, 0, 2, 2]], [[0, 0, True, 2]], [[3, 3, 2, 2]]):
            with self.assertRaises(ValueError):
                compose_localized_surface(self.base, self.guide, self.native, regions)
        for kw in ({'scale': 2}, {'guide_alpha_peak': 256}, {'detail_confidence': 1}):
            with self.assertRaises(ValueError):
                compose_localized_surface(self.base, self.guide, self.native, self.regions, **kw)
        with self.assertRaises(ValueError):
            compose_localized_surface(self.base.convert('RGB'), self.guide, self.native, self.regions)

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_native_cell_or_protected_pixel_tamper_is_detected(self):
        output, _ = compose_localized_surface(self.base, self.guide, self.native, self.regions)
        for pos in ((0, 0), (4, 4)):
            changed = output.copy(); pixel = changed.getpixel(pos); changed.putpixel(pos, ((pixel[0]+1)%256, *pixel[1:]))
            with self.assertRaises(ValueError):
                verify_surface(changed, self.base, self.native, self.regions)

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_overlapping_regions_do_not_duplicate_or_shift_cells(self):
        mask = region_mask((4, 4), [[1, 1, 2, 2], [2, 2, 1, 1]])
        self.assertEqual(int(mask.sum()), 4)
        first, _ = compose_localized_surface(self.base, self.guide, self.native, self.regions)
        second, _ = compose_localized_surface(self.base, self.guide, self.native, self.regions*2)
        self.assertEqual(first.tobytes(), second.tobytes())

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_deterministic_bytes_and_no_input_mutation(self):
        before = [im.tobytes() for im in (self.base, self.guide, self.native)]
        a, p = compose_localized_surface(self.base, self.guide, self.native, self.regions)
        b, q = compose_localized_surface(self.base, self.guide, self.native, self.regions)
        self.assertEqual(a.tobytes(), b.tobytes()); self.assertEqual(p, q)
        self.assertEqual(before, [im.tobytes() for im in (self.base, self.guide, self.native)])

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_dynamic_alpha_does_not_change_letter_rgb_shape_or_color(self):
        first = Image.new('RGBA', (4, 4), (100, 70, 130, 30))
        second = Image.new('RGBA', (4, 4), (100, 70, 130, 90))
        a, _ = compose_localized_surface(self.base, self.guide, first, self.regions, guide_alpha_peak=64)
        b, _ = compose_localized_surface(self.base, self.guide, second, self.regions, guide_alpha_peak=192)
        for channel in ('R', 'G', 'B'):
            self.assertEqual(a.getchannel(channel).tobytes(), b.getchannel(channel).tobytes())

    def test_region_recipe_and_masks_work_without_numpy(self):
        regions = [[1, 1, 2, 2], [2, 2, 2, 2]]
        with patch.dict(sys.modules, {'numpy': None}):
            mask = region_mask((4, 4), [[1, 1, 2, 2], [2, 2, 1, 1]])
            self.assertEqual(int(mask.sum()), 4)
            self.assertEqual(sum(r[2]*r[3] for r in disjoint_rectangles((4, 4), regions)), 7)
            recipe = {'format': 'hd-localized-artwork-guide', 'version': 1, 'scale': 4,
                      'width': 16, 'height': 16, 'native_rectangles': regions,
                      'regions': encode_guide_regions(self.guide, regions)}
            restored = decode_guide_regions(recipe)
            for row in recipe['regions']:
                x, y, w, h = row['rect']
                self.assertEqual(restored.crop((x, y, x+w, y+h)).tobytes(),
                                 self.guide.crop((x, y, x+w, y+h)).tobytes())
            recipe['regions'][0]['pixels_rle'][0][0] += 1
            with self.assertRaises(ValueError):
                decode_guide_regions(recipe)
            for call in (
                lambda: sample_native(self.base),
                lambda: compose_localized_surface(self.base, self.guide, self.native, self.regions),
                lambda: verify_surface(self.base, self.base, self.native, self.regions),
                lambda: _project_bytes(None, None),
            ):
                with self.assertRaisesRegex(HdImageLocalizationError, 'requirements-hd.txt'):
                    call()

    @unittest.skipUnless(np is not None, 'optional HD matrix projection requires requirements-hd.txt (numpy)')
    def test_region_recipe_closes_exact_union_and_original_hd_details(self):
        regions = [[1, 1, 2, 2], [2, 2, 2, 2]]
        self.assertEqual(sum(r[2]*r[3] for r in disjoint_rectangles((4, 4), regions)), 7)
        recipe = {'format': 'hd-localized-artwork-guide', 'version': 1, 'scale': 4,
                  'width': 16, 'height': 16, 'native_rectangles': regions,
                  'regions': encode_guide_regions(self.guide, regions)}
        restored = decode_guide_regions(recipe)
        a, _ = compose_localized_surface(self.base, self.guide, self.native, regions)
        b, _ = compose_localized_surface(self.base, restored, self.native, regions)
        self.assertEqual(a.tobytes(), b.tobytes())
        recipe['regions'][0]['pixels_rle'][0][0] += 1
        with self.assertRaises(ValueError):
            decode_guide_regions(recipe)


if __name__ == '__main__':
    unittest.main()
