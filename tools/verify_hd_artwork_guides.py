#!/usr/bin/env python3
"""Reopen source-bound HD authoring guides and attach explicit evidence classes.

This is authoring postflight, not game/runtime approval. It never writes the
original game, native artwork deltas, HD source pack, or installed replacements.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from PIL import Image

from _bootstrap import ROOT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    if read(path)!=value:
        raise ValueError('Evidence readback differs: '+str(path))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=ROOT/'build/hd-localization-20261107')
    parser.add_argument('--native-artwork',type=Path,default=ROOT/'locales/zh-CN/artwork')
    args=parser.parse_args();work=args.work.resolve();native=args.native_artwork.resolve()
    index_path=work/'guides/guide-index.json';index=read(index_path)
    mapped={row['key']:row for row in read(work/'recovered/texture-master-map.json')['textures']}
    rows={row['key']:row for row in index['textures']}
    if len(rows)!=len(index['textures']) or rows.keys()!=mapped.keys():
        raise ValueError('Guide source inventory differs')
    proofs={key:[]for key in rows};evidence_files=[]

    def proof(key,path,actual,expected,matched):
        if key not in mapped or not matched or actual!=expected or expected!=mapped[key]['current_native_sha256']:
            raise ValueError('Native registration proof differs: '+key)
        proofs[key].append({'path':str(path),'sha256':digest(path),
            'replayed_current_native_sha256':actual,'native_bytes_exact':True,
            'meaning':'registration recipe/mother version replay, not approval of the final HD image'})

    path=work/'recovered/current-ui-exit-native-replay.json';evidence_files.append(path)
    for row in read(path)['textures']:
        proof(row['key'],path,row['current_replayed_sha256'],row['expected_current_sha256'],row['current_exact'])
    path=work/'recovered/art-style-native-replay.json';evidence_files.append(path)
    for row in read(path):
        key=next(key for key,value in mapped.items()if value['member']==row['member'])
        proof(key,path,row['actual'],row['expected'],row['exact_native_replay'])
    path=work/'variant-research/guide-family-version-proof.json';evidence_files.append(path)
    for row in read(path)['families']:
        matches=[v for v in row['candidates']if v['matches_current_target']]
        if not matches:
            raise ValueError('Family version proof has no current match')
        proof(row['target'],path,matches[0]['replay_target_sha256'],row['current_target_native_sha256'],True)
    for name,flag in [('guide-footer-native-replay.json','current_full_sha256_exact'),
                      ('guide-current-outline-native-replay.json','full_native_sha256_exact')]:
        path=work/'variant-research'/name;evidence_files.append(path)
        for row in read(path)['textures']:
            proof(row['source_sha256'][:12],path,row['replayed_current_native_sha256'],
                row['expected_current_native_sha256'],row[flag])
    master_checks={};categories=Counter();guide_checks=[]
    font_path=ROOT/'build/fonts/NotoSansCJKsc-Regular.otf';font_sha=digest(font_path)
    for key,row in rows.items():
        binding=mapped[key];path=Path(row['path'])
        if not path.is_absolute()or path.resolve().parent!=(work/'guides').resolve():
            raise ValueError('Guide path does not name this output directory')
        data=path.read_bytes();png_sha=hashlib.sha256(data).hexdigest()
        with Image.open(path)as image:
            image.load()
            expected=tuple(n*4 for n in binding['source_profile'][:2])
            if image.mode!='RGBA'or image.size!=expected:
                raise ValueError('Guide native scale or mode differs')
            rgba_sha=hashlib.sha256(image.tobytes()).hexdigest()
        if png_sha!=row['sha256']or png_sha!=row['png_sha256']or rgba_sha!=row['rgba_sha256']:
            raise ValueError('Guide image readback hash differs')
        delta=read(native/(key+'.json'))
        if row['source_sha256']!=binding['source_sha256']or delta['source_sha256']!=row['source_sha256']:
            raise ValueError('Guide original source identity differs')
        if delta['modified_sha256']!=binding['current_native_sha256']or row['source_native_sha256']!=delta['modified_sha256']:
            raise ValueError('Guide current native identity differs')
        if row['allowed_native_rectangles']!=binding['allowed_native_rectangles']:
            raise ValueError('Guide native rectangles differ')
        for record in [*row.get('mothers',[]),*row.get('masters',[])]:
            if not record.get('path'):
                continue
            mother=Path(record['path'])
            if not mother.is_absolute()or digest(mother)!=record['sha256']:
                raise ValueError('Guide declared mother identity differs')
            master_checks[str(mother)]=record['sha256']
        if row.get('font_sha256')not in (None,font_sha):
            raise ValueError('Current guide outline font differs')
        method=row['method']
        if 'outline'in method:
            category='same-current-native-font-outline'
        elif 'full-HD-printed-surface'in method:
            category='full-HD-printed-surface'
        elif 'glyph-layers'in method or 'transparent'in method or 'serif-help'in method or 'neon'in method:
            category='glyph-only-HD-mother-or-current-authored-RLE'
        elif 'family-master'in method:
            category='version-bound-family-HD-master'
        elif 'nosignal'in method:
            category='same-selected-HD-glyphs-and-separate-clean-material'
        else:
            category='historical-selected-HD-raster-current-native-lock-required'
        categories[category]+=1
        row['truthful_source_category']=category
        row['current_authoring_method']=binding['current_authoring_method']
        row['native_registration_proofs']=proofs[key]
        row['verification_flags'].update(current_native_delta_sha_checked=True,
            all_declared_mother_files_reopened=True,native_registration_replayed=bool(proofs[key]),
            final_artwork_approved=False,gameplay_approved=False)
        guide_checks.append({'key':key,'path':str(path),'png_sha256':png_sha,'rgba_sha256':rgba_sha,
            'mode':'RGBA','size':list(expected),'current_native_sha256':delta['modified_sha256'],
            'native_registration_replayed':bool(proofs[key])})
    index['postflight']={'all_png_reopened':len(rows),'all_current_native_bindings_checked':len(rows),
        'distinct_mother_files_reopened':len(master_checks),'current_native_registration_proofs':sum(bool(v)for v in proofs.values()),
        'truthful_source_categories':dict(categories),'final_artwork_approved':0,'gameplay_approved':0,
        'note':'Guide detail sources and native recipe proofs; final composed HD artwork still requires independent visual/game QA'}
    save(index_path,index)
    result={'format':'hd-guide-postflight','version':1,'guide_index':str(index_path),
        'guide_index_sha256':digest(index_path),'producer_sha256':digest(ROOT/'tools/recover_hd_artwork_guides.py'),
        'postflight_tool_sha256':digest(Path(__file__).resolve()),'summary':index['postflight'],
        'native_proof_files':[{'path':str(p),'sha256':digest(p)}for p in evidence_files],
        'masters':[{'path':p,'sha256':h}for p,h in sorted(master_checks.items())],
        'textures':guide_checks}
    path=work/'guides/guide-postflight.json';save(path,result)
    print('GUIDE_POSTFLIGHT PASS guides='+str(len(rows))+' png_readback='+str(len(rows))+
        ' master_files='+str(len(master_checks))+' native_bindings='+str(len(rows))+
        ' native_registration_proofs='+str(index['postflight']['current_native_registration_proofs'])+
        ' final_artwork_approved=0')
    print('INDEX_SHA256 '+digest(index_path))
    print(path)


if __name__=='__main__':
    main()
