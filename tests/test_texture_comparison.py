"""A review tool must not silently make two designs look aligned."""
from pathlib import Path
import sys
import unittest

from PIL import Image,ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mysticnights.texture_comparison import display_pixels,same_size,pair_plate,verify_pair,crop_identically


class TextureComparisonTests(unittest.TestCase):
    def test_nearest_only_on_native_and_HD_is_not_resampled(self):
        native=Image.new('RGBA',(2,1));native.putdata([(255,0,0,128),(0,0,255,128)])
        hd=Image.new('RGBA',(8,4),(12,34,56,128));hd.putpixel((3,1),(199,77,40,128))
        left,right=same_size(native,hd)
        self.assertEqual(left.size,right.size)
        self.assertEqual(left.getpixel((3,0)),(255,0,0));self.assertEqual(left.getpixel((4,0)),(0,0,255))
        self.assertEqual(right.getpixel((3,1)),(199,77,40))

    def test_non_square_atlas_keeps_aspect_ratio(self):
        left,right=same_size(Image.new('RGBA',(3,2)),Image.new('RGBA',(12,8)))
        self.assertEqual(left.size,(12,8));self.assertEqual(left.size,right.size)

    def test_invalid_scale_mode_or_geometry_rejected(self):
        for a,b,scale in [(Image.new('RGB',(2,2)),Image.new('RGBA',(8,8)),4),
                          (Image.new('RGBA',(2,2)),Image.new('RGBA',(7,8)),4),
                          (Image.new('RGBA',(2,2)),Image.new('RGBA',(8,8)),True)]:
            with self.assertRaises(ValueError):same_size(a,b,scale=scale)

    def test_preview_alpha_does_not_change_inputs_or_RGB_of_opaque_pixels(self):
        raw=Image.new('RGBA',(4,2),(80,100,120,255));before=raw.tobytes()
        view=display_pixels(raw)
        self.assertEqual(raw.tobytes(),before);self.assertEqual(view.getpixel((0,0)),(80,100,120))

    def test_common_checker_and_alpha_policy(self):
        a=Image.new('RGBA',(32,16),(255,0,0,0));b=a.copy()
        self.assertEqual(display_pixels(a).tobytes(),display_pixels(b).tobytes())
        view=display_pixels(a)
        self.assertNotEqual(view.getpixel((0,0)),view.getpixel((16,0)))

    def test_exact_panel_readback_catches_one_pixel_and_shift(self):
        a=Image.new('RGB',(40,30),'red');b=Image.new('RGB',(40,30),'blue')
        plate,proof=pair_plate(a,b,font=ImageFont.load_default(),title='TEST',left_label='N',right_label='HD')
        self.assertTrue(verify_pair(plate,a,b,proof['left'],proof['right']))
        x,y,_,_=proof['right'];plate.putpixel((x+1,y+1),(0,0,0))
        with self.assertRaisesRegex(ValueError,'changed source'):verify_pair(plate,a,b,proof['left'],proof['right'])

    def test_two_panels_must_not_be_fitted_independently(self):
        with self.assertRaises(ValueError):
            pair_plate(Image.new('RGB',(30,20)),Image.new('RGB',(31,20)),font=ImageFont.load_default(),
                       title='X',left_label='A',right_label='B')

    def test_oversized_annotation_is_clipped_without_touching_game_pixels(self):
        a=Image.new('RGB',(40,20),'red');b=Image.new('RGB',(40,20),'blue')
        plate,proof=pair_plate(a,b,font=ImageFont.load_default(size=80),title='BIG',
                               left_label='A',right_label='B',detail='LONG CAPTION')
        self.assertTrue(verify_pair(plate,a,b,proof['left'],proof['right']))

    def test_detail_crop_uses_identical_UV_and_preserves_visible_offset(self):
        a=Image.new('RGB',(32,32));b=a.copy();a.putpixel((12,12),(255,255,255));b.putpixel((16,12),(255,255,255))
        ca,cb,box=crop_identically(a,b,[2,2,4,4],padding=0)
        self.assertEqual(box,[8,8,24,24]);self.assertEqual(ca.size,cb.size)
        self.assertEqual(ca.getpixel((4,4)),(255,255,255));self.assertEqual(cb.getpixel((8,4)),(255,255,255))
        self.assertNotEqual(ca.tobytes(),cb.tobytes())

    def test_detail_crop_rejects_out_of_canvas(self):
        image=Image.new('RGB',(32,32))
        with self.assertRaises(ValueError):crop_identically(image,image,[7,7,2,2])


if __name__=='__main__':unittest.main()
