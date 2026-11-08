#!/usr/bin/env python3
"""Source-bound refinement of historical guide registrations, in a new output.

Original/native patches, the frozen guide set, source DDS files and installed
replacements are read-only. Lettering is recovered from the same selected
high-resolution mothers or the existing authored 4x RLE, never a native RGB upscale.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from _bootstrap import ROOT
from mysticnights.iso9660 import IsoImage
from mysticnights.resources import parse_res
from mysticnights.graphics import decode_tim2
from mysticnights.artwork import import_indexed_pixels, apply_artwork
from recover_hd_artwork_guides import pure_helpers, decode_rle, display_alpha


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    if read(path)!=value:
        raise ValueError('JSON readback differs')


def box(r,scale=1):
    x,y,w,h=r
    return x*scale,y*scale,(x+w)*scale,(y+h)*scale


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=ROOT/'build/hd-localization-20261107')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args();work=args.work.resolve();out=(args.output or work/'guides-refinement').resolve()
    out.mkdir(parents=True,exist_ok=True);recovered=work/'recovered'
    old_index_path=work/'guides/guide-index.json';old_index_bytes=old_index_path.read_bytes()
    index=json.loads(old_index_bytes);old_rows={t['key']:t for t in index['textures']}
    mapped={t['key']:t for t in read(recovered/'texture-master-map.json')['textures']}
    numbered={value[:12]:i+1 for i,value in enumerate(read(ROOT/'assets/image-review-order.json')['tim2'])}
    number_to_key={n:k for k,n in numbered.items()}
    denied=['098db272ebe3',*sorted(k for k,t in mapped.items()if 'master#63' in t['current_authoring_method'])]
    keys=['504e0f78b8e3',*denied,'306887e61f4a','db107f489be6']
    sources={};originals={};native={};deltas={};guides={};registrations={};proofs=[]
    iso=IsoImage(ROOT/'[full2]미스틱 나이츠(K).iso');archive_cache={}
    for key in keys:
        row=mapped[key];ref=row['reference'];resource=ref['resource']
        if resource not in archive_cache:
            archive_cache[resource]=parse_res(iso.read(resource))
        data=archive_cache[resource].read(ref['member'])
        if digest(data)!=row['source_sha256']:
            raise ValueError('Original source native SHA differs')
        sources[key]=data;originals[key]=decode_tim2(data)[0].convert('RGBA')
        delta=read(ROOT/'locales/zh-CN/artwork'/(key+'.json'))
        localized=apply_artwork(data,delta)
        if digest(localized)!=row['current_native_sha256']:
            raise ValueError('Current native delta SHA differs')
        native[key]=decode_tim2(localized)[0].convert('RGBA');deltas[key]=delta
        guides[key]=Image.open(old_rows[key]['path']).convert('RGBA')

    def mother(key):
        records=[t for t in mapped[key]['direct_masters']if t['kind']=='initial-selected-localized-raster']
        if len(records)!=1:
            raise ValueError('Initial selected mother is not unique')
        record=records[0];path=Path(record['path'])
        if digest(path.read_bytes())!=record['sha256']:
            raise ValueError('Selected mother identity differs')
        return Image.open(path).convert('RGBA'),record

    def finish_native(key,canvas,route,extra=None):
        actual=import_indexed_pixels(sources[key],canvas,mapped[key]['allowed_native_rectangles'],
            source_sha256=mapped[key]['source_sha256'])
        expected=mapped[key]['current_native_sha256']
        proof={'key':key,'source_sha256':mapped[key]['source_sha256'],'member':mapped[key]['member'],
            'registration':route,'replayed_current_native_sha256':digest(actual),
            'expected_current_native_sha256':expected,'full_native_sha256_exact':digest(actual)==expected,
            **(extra or {})}
        proofs.append(proof);print('NATIVE_REPLAY',key,proof['full_native_sha256_exact'],flush=True)
        if not proof['full_native_sha256_exact']:
            raise ValueError('Current native registration replay differs: '+key)
        return decode_tim2(actual)[0].convert('RGBA')

    # UIGAL is the continuation i10 cutout/fit-left route, not full-atlas copy.
    key='504e0f78b8e3';high,record=mother(key)
    code=recovered/'archived-code/build/artwork-continuation/import_ui.py'
    ui=pure_helpers(code,{'crop','mask','white','take','fit','put'},
        {'Image':Image,'ImageFilter':ImageFilter,'generated':lambda _key:high})
    canvas=originals[key].copy();guide=guides[key];placements=[]
    for n,rect in enumerate(mapped[key]['allowed_native_rectangles']):
        source_rect=[37,10+25*n,82,21];target=[38,rect[1],84,rect[3]]
        sprite=ui['take'](key,source_rect,ui['white'],(210,210,210,209),nominal=(128,128))
        canvas.paste((0,0,0,95),box(rect));ui['put'](canvas,sprite,target,18,'left')
        fitted,pos=ui['fit'](sprite,target,18,'left')
        guide.paste((0,0,0,95),box(rect,4))
        guide.alpha_composite(sprite.resize((fitted.width*4,fitted.height*4),Image.Resampling.LANCZOS),
                              (pos[0]*4,pos[1]*4))
        placements.append({'selected_source_rect':source_rect,'native_target':target,
            'native_position':list(pos),'native_size':list(fitted.size),'native_height':18,'align':'left'})
    finish_native(key,canvas,'selected high-resolution mother -> continuation i10 exact crop/white-mask/18px fit-left')
    registrations[key]={'method':'exact-current-selected-UIGAL-cutout-18px-fit-left-at-4x','mothers':[record],
        'registration':placements,'code':str(code)};guides[key]=guide

    # Canonical denied and granted mothers reproduce their current native bytes.
    canonical_native={};canonical_high={};canonical_records={}
    for key in ('098db272ebe3','306887e61f4a'):
        high,record=mother(key);canonical_records[key]=record
        low=high.resize(originals[key].size,Image.Resampling.LANCZOS);canvas=originals[key].copy()
        for rect in mapped[key]['allowed_native_rectangles']:
            patch=low.crop(box(rect));patch.putalpha(originals[key].getchannel('A').crop(box(rect)))
            canvas.paste(patch,rect[:2])
        canonical_native[key]=finish_native(key,canvas,'completion whole selected composition -> native LANCZOS/CLUT original-alpha registration')
        canonical_high[key]=high.resize(guides[key].size,Image.Resampling.LANCZOS)
        for rect in mapped[key]['allowed_native_rectangles']:
            guides[key].paste(canonical_high[key].crop(box(rect,4)),(rect[0]*4,rect[1]*4))
        registrations[key]={'method':'exact-current-canonical-selected-access-composition-at-4x',
            'mothers':[record],'registration':{'native_rectangles':mapped[key]['allowed_native_rectangles'],
                'current_master_native_sha256':mapped[key]['current_native_sha256'],
                'recipe':'same selected full-resolution composition registered directly; no different initial variant mother'},
            'code':str(recovered/'archived-code/build/artwork-completion/register.py')}

    # C7 variants retain the canonical #63 face and native UV, with each own
    # source's measured boundary color transform and transparent-hole composite.
    c7_code=recovered/'archived-code/build/feedback-c7/register_scenes.py'
    family_proofs=[]
    def get(n,role='before'):
        k=number_to_key[n]
        return originals[k].copy()if role=='original'else canonical_native[k].copy()if k in canonical_native else native[k].copy()
    def finish_family(n,canvas,*_args,**_kwargs):
        k=number_to_key[n]
        return finish_native(k,canvas,'exact archived c7 family(n,63) with reconstructed selected master',
            {'master_key':'098db272ebe3','master_current_native_sha256':mapped['098db272ebe3']['current_native_sha256']})
    namespace={'Image':Image,'np':np,'get':get,'finish':finish_family,'REPORT':family_proofs,
        'W':out/'native-replay-context','box':box,'fields':lambda _n:[]}
    family=pure_helpers(c7_code,{'family'},namespace)['family']
    for key in denied[1:]:
        rects=mapped[key]['allowed_native_rectangles'];rect=rects[0]
        family(numbered[key],63,rects)
        a=np.asarray(originals['098db272ebe3'].crop(box(rect))).astype(float)
        b=np.asarray(originals[key].crop(box(rect))).astype(float)
        ring=np.zeros(a.shape[:2],bool);ring[:2]=True;ring[-2:]=True;ring[:,:2]=True;ring[:,-2:]=True
        patch=canonical_high['098db272ebe3'].crop(box(rect,4));p=np.array(patch).astype(float);transform=[]
        for channel in range(3):
            av,bv=a[:,:,channel][ring],b[:,:,channel][ring]
            gain=float(np.clip(np.median((bv+8)/(av+8)),.5,1.8));offset=float(np.median(bv-av*gain))
            p[:,:,channel]=p[:,:,channel]*gain+offset;transform.append({'gain':gain,'offset':offset})
        native_patch=np.asarray(canonical_native['098db272ebe3'].crop(box(rect))).astype(float)
        if np.min(native_patch[:,:,3])<250 and np.min(b[:,:,3])==255:
            transparent=native_patch[:,:,3]<10;sample=b[transparent]if transparent.any()else b[ring]
            background=tuple(map(int,np.median(sample,axis=0)))
            # Alpha is structural protection only; all glyph RGB/detail still
            # comes from the real 1254px canonical master, not native RGB.
            alpha=Image.fromarray(native_patch[:,:,3].astype('uint8')).resize(patch.size,Image.Resampling.BILINEAR)
            patch=Image.fromarray(np.uint8(np.clip(np.rint(p),0,255)));patch.putalpha(alpha)
            base=Image.new('RGBA',patch.size,background);base.alpha_composite(patch);patch=base
        else:patch=Image.fromarray(np.uint8(np.clip(np.rint(p),0,255)))
        for rect in rects:guides[key].paste(patch,(rect[0]*4,rect[1]*4))
        registrations[key]={'method':'current-c7-canonical-63-selected-mother-own-lighting-at-4x',
            'mothers':[canonical_records['098db272ebe3']],'registration':{'master_key':'098db272ebe3',
                'master_current_native_sha256':mapped['098db272ebe3']['current_native_sha256'],
                'native_rectangles':rects,'own_source_ring_transform':transform,
                'replaced_wrong_variant_mother':old_rows[key].get('mothers',[])},'code':str(c7_code)}

    # The omitted laboratory carrier uses exactly the e97f sibling's real
    # authored 4x layers, including its two independently registered 9px bands.
    key='db107f489be6';recipe_bytes=(ROOT/'locales/zh-CN/hd-artwork.json').read_bytes()
    lab_sibling_key='63a4d2a40a1a'  # same BLUE mother; 55b23003c6eb is the RED member
    sibling=next(t for t in json.loads(recipe_bytes)['textures']if t['source_sha256']==mapped[lab_sibling_key]['current_native_sha256'])
    audit=next(t for t in read(ROOT/'build/hd-port-audit-20261107/audit.json')['source_tim2']if t['source_sha256']==mapped[key]['source_sha256'])
    dds=Path(r'C:\Users\noway\Downloads\20055_HD_Textures\SCKA-20055\replacements')/audit['exact_pack_file']
    guide=display_alpha(Image.open(dds).convert('RGBA')).resize(guides[key].size,Image.Resampling.BOX)
    canvas=originals[key].copy();layer_records=[]
    for layer in sibling['layers']:
        x,y,w,h=layer['rect'];sprite=decode_rle(layer['pixels_rle'],w,h)
        if layer['mode']!='rgb-mask-keep-alpha':raise ValueError('Laboratory sibling layer mode differs')
        low=sprite.resize((w//4,h//4),Image.Resampling.BOX)
        canvas.alpha_composite(low,(x//4,y//4))
        alpha=guide.getchannel('A');guide.alpha_composite(sprite,(x,y));guide.putalpha(alpha)
        layer_records.append({'id':layer['id'],'rect':layer['rect'],'mode':layer['mode'],
            'true_4x_rgba_sha256':digest(sprite.tobytes()),'native_face_height':9 if layer['id']=='main'else None})
    finish_native(key,canvas,'same e97f genuine 4x header/main -> BOX native + own original -> original CLUT quantization',
        {'sibling_key':lab_sibling_key,'sibling_current_native_sha256':mapped[lab_sibling_key]['current_native_sha256']})
    guides[key]=guide;registrations[key]={'method':'current-e97f-real-4x-composed-layers-9px-own-HD-hardware-holes',
        'mothers':[m for m in mapped[key]['direct_masters']if m['record_id']=='feedback-e97f-lab-blue-clean'],
        'registration':{'sibling_key':lab_sibling_key,'recipe_path':str(ROOT/'locales/zh-CN/hd-artwork.json'),
            'recipe_sha256':digest(recipe_bytes),'layers':layer_records,'own_source_HD_path':str(dds),
            'own_source_HD_sha256':digest(dds.read_bytes()),'source_lamp_vents_stripe':'zero-coverage holes preserve own original HD'},
        'code':str(ROOT/'build/feedback-e97f/register.py')}

    # Freeze a pointer-only patch and an independently consumable 195-row index.
    replacement=[];proof_path=out/'native-registration-replay.json'
    save(proof_path,{'format':'refined-hd-guides-current-native-replay','version':1,
        'textures':proofs,'all_current_native_full_sha256_exact':all(t['full_native_sha256_exact']for t in proofs)})
    for key in keys:
        path=out/(key+'.png');image=guides[key];image.save(path,compress_level=9)
        with Image.open(path)as reopened:
            reopened.load()
            if reopened.mode!='RGBA'or reopened.tobytes()!=image.tobytes():raise ValueError('Refined PNG readback differs')
        before=old_rows[key];reg=registrations[key]
        category=('glyph-only-HD-selected-mother-current-registered' if key=='504e0f78b8e3' else
                  'full-HD-printed-surface-current-4x-RLE' if key=='db107f489be6' else
                  'full-HD-selected-canonical-current-registered')
        row={**before,'path':str(path),'sha256':digest(path.read_bytes()),'png_sha256':digest(path.read_bytes()),
            'rgba_sha256':digest(image.tobytes()),'method':reg['method'],'guide_kind':reg['method'],
            'truthful_source_category':category,
            'mothers':reg['mothers'],'masters':reg['mothers'],'registration':reg['registration'],
            'registration_origin':reg['code'],'verification':'same selected genuine HD mother/current registration; complete native SHA replay exact',
            'native_registration_proofs':[{'path':str(proof_path),'sha256':digest(proof_path.read_bytes()),
                'replayed_current_native_sha256':mapped[key]['current_native_sha256'],'native_bytes_exact':True}],
            'refinement_of':{'guide_path':before['path'],'guide_sha256':before['sha256'],
                'base_guide_index_sha256':digest(old_index_bytes)}}
        row['verification_flags']={**before['verification_flags'],'native_registration_replayed':True,
            'all_declared_mother_files_reopened':True,'final_artwork_approved':False,'gameplay_approved':False}
        replacement.append(row)
    replacements={t['key']:t for t in replacement};new_index={**index,
        'textures':[replacements.get(t['key'],t)for t in index['textures']],
        'refinement':{'base_guide_index_path':str(old_index_path),'base_guide_index_sha256':digest(old_index_bytes),
            'changed_sources':keys,'unchanged_source_count':len(index['textures'])-len(keys),
            'complete_current_native_replays':len(proofs),'final_artwork_approved':False}}
    master_paths={}
    for row in new_index['textures']:
        path=Path(row['path'])
        with Image.open(path)as image:
            image.load()
            if image.mode!='RGBA'or digest(image.tobytes())!=row['rgba_sha256']:
                raise ValueError('Merged guide image readback differs')
        for master in [*row.get('mothers',[]),*row.get('masters',[])]:
            if not master.get('path'):continue
            path=Path(master['path'])
            if digest(path.read_bytes())!=master['sha256']:raise ValueError('Merged selected mother SHA differs')
            master_paths[str(path)]=master['sha256']
    new_index['postflight']={**index['postflight'],'all_png_reopened':len(new_index['textures']),
        'distinct_mother_files_reopened':len(master_paths),
        'current_native_registration_proofs':sum(t['verification_flags']['native_registration_replayed']for t in new_index['textures']),
        'truthful_source_categories':dict(Counter(t['truthful_source_category']for t in new_index['textures']))}
    save(out/'guide-index.json',new_index);save(out/'MODIFIED_FILE.json',new_index)
    save(out/'DIFF_FILE.json',{'format':'hd-guide-index-pointer-refinement','version':1,
        'base_index':str(old_index_path),'base_index_sha256':digest(old_index_bytes),
        'textures':replacement,'unmodified_rows':len(index['textures'])-len(replacement)})
    (out/'patch-index.json').write_bytes((out/'DIFF_FILE.json').read_bytes())
    if read(out/'patch-index.json')!=read(out/'DIFF_FILE.json'):
        raise ValueError('Pointer patch index readback differs')
    (out/'BASELINE_FILE.json').write_bytes(old_index_bytes)
    if old_index_path.read_bytes()!=old_index_bytes:raise ValueError('Frozen original guide index changed')
    for before in index['textures']:
        if digest(Path(before['path']).read_bytes())!=before['sha256']:raise ValueError('Frozen original PNG changed')
    print('HD_GUIDE_REFINEMENT PASS changed='+str(len(keys))+' native_replay='+str(len(proofs))+
        ' old_index=unchanged old_195_png=unchanged')
    print('REFINED_INDEX_SHA256 '+digest((out/'guide-index.json').read_bytes()))
    print(out/'guide-index.json')


if __name__=='__main__':
    main()
