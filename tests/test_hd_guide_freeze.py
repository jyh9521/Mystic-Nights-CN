"""Source-bound editable HD-region freezing, without game or external assets."""
import hashlib
import gzip
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'tools'))
spec=importlib.util.spec_from_file_location('freeze_hd_guides_test',ROOT/'tools/freeze_hd_artwork_guides.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class HdGuideFreezeTests(unittest.TestCase):
    def fixture(self,root):
        source='a'*64;localized='b'*64
        delta={'format':'indexed-artwork-delta','source_sha256':source,'modified_sha256':localized,
               'profile':[2,2,8],'targets':{'slot':'WORD'},'allowed_rectangles':[[0,0,1,1]]}
        (root/'native.json').write_text(json.dumps(delta))
        locale={'locale':'zz-ZZ','artwork_files':['native.json']}
        (root/'graphics.json').write_text(json.dumps(locale))
        image=Image.new('RGBA',(8,8),(20,30,40,255));image.save(root/'guide.png')
        row={'source_sha256':source,'source_native_sha256':localized,'path':str(root/'guide.png'),
             'png_sha256':hashlib.sha256((root/'guide.png').read_bytes()).hexdigest(),
             'rgba_sha256':hashlib.sha256(image.tobytes()).hexdigest(),'guide_kind':'same-outline'}
        index={'format':'recovered-hd-localization-guides','version':1,'scale':4,
               'summary':{'textures':1},'textures':[row]}
        return index

    def run_freeze(self,root,index):
        (root/'index.json').write_text(json.dumps(index))
        return module.freeze(root/'index.json',root/'graphics.json',root/'out')

    def test_roundtrip_stores_only_the_exact_native_edit_union(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);index=self.fixture(root)
            result=self.run_freeze(root,index)
            stored=(root/'out'/result['textures'][0]['path']).read_bytes()
            recipe=json.loads(gzip.decompress(stored))
            self.assertEqual([r['rect'] for r in recipe['regions']],[[0,0,4,4]])
            self.assertEqual(recipe['targets'],{'slot':'WORD'})
            self.assertFalse(recipe['final_artwork_approval'])

    def test_expanded_old_english_footprints_need_explicit_source_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);index=self.fixture(root)
            index['textures'][0]['hd_native_rectangles']=[[0,0,2,2]]
            with self.assertRaisesRegex(ValueError,'Expanded'):
                self.run_freeze(root,index)
            index['textures'][0]['explicit_hd_donor']={'source_sha256':'c'*64}
            with self.assertRaisesRegex(ValueError,'another native owner'):
                self.run_freeze(root,index)
            index['textures'][0]['explicit_hd_donor']={'source_sha256':'a'*64}
            self.assertEqual(len(self.run_freeze(root,index)['textures']),1)

    def test_expansion_cannot_omit_existing_chinese_edit_cells(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);index=self.fixture(root)
            index['textures'][0]['hd_native_rectangles']=[[1,1,1,1]]
            with self.assertRaisesRegex(ValueError,'omit'):
                self.run_freeze(root,index)

    def test_source_identity_and_changed_png_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);index=self.fixture(root)
            index['textures'][0]['source_native_sha256']='c'*64
            with self.assertRaisesRegex(ValueError,'current native'):
                self.run_freeze(root,index)
            index['textures'][0]['source_native_sha256']='b'*64
            (root/'guide.png').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed after selection'):
                self.run_freeze(root,index)


if __name__=='__main__':
    unittest.main()
