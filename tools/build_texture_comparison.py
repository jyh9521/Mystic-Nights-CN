#!/usr/bin/env python3
"""Create faithful full-atlas and fixed-UV side-by-side review of a localized HD bundle."""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import html
import json
from pathlib import Path
import re
import tempfile
import zipfile

from PIL import Image,ImageDraw,ImageFont

from _bootstrap import ROOT
from mysticnights.hd_font import _replacement_info,tim2_replacement_identity
from mysticnights.iso9660 import IsoImage,sha256_file
from mysticnights.resources import parse_res
from mysticnights.texture_bundle import MANIFEST,identity
from mysticnights.texture_comparison import same_size,pair_plate,verify_pair,crop_identically


def read(path):return json.loads(path.read_bytes())
def digest(raw):return hashlib.sha256(raw).hexdigest()


def save_png(image,path):
    path.parent.mkdir(parents=True,exist_ok=True);image.save(path,format='PNG',compress_level=6)
    with Image.open(path) as check:
        check.load()
        if check.mode!=image.mode or check.size!=image.size or check.tobytes()!=image.tobytes():
            raise ValueError('Comparison PNG readback differs')
    return {'path':path.name,'size':list(image.size),'sha256':sha256_file(path),'bytes':path.stat().st_size}


def stack_regions(left,right,regions,font,labels,title):
    plates=[];proofs=[]
    for index,(rect,caption) in enumerate(regions,1):
        a,b,uv=crop_identically(left,right,rect,padding=4)
        plate,proof=pair_plate(a,b,font=font,title=f'{title} / {index:02d} {caption}',
                              left_label=labels['left'],right_label=labels['right'],
                              detail='UV '+str(rect)+' / HD '+str(uv))
        proofs.append({'native_rect':rect,'HD_crop':uv,'panel':proof});plates.append(plate)
    w=max(p.width for p in plates);h=sum(p.height for p in plates)+12*(len(plates)-1)
    image=Image.new('RGB',(w,h),(20,21,24));y=0
    for plate,proof in zip(plates,proofs):
        image.paste(plate,(0,y));proof['sheet_origin']=[0,y];y+=plate.height+12
    return image,proofs


def make_html(rows,sheets,labels):
    e=lambda x:html.escape(str(x),quote=True)
    cards=[]
    for row in rows:
        targets=' / '.join(str(x) for x in row['targets'].values())
        search=f"{row['number']:03d} {row['member']} {row['source_sha256']} {targets}"
        cards.append(f'''<article id="p{row['number']:03d}" data-kind="{row['kind']}" data-search="{e(search.lower())}">
<h2>{row['number']:03d} · {e(row['member'])}</h2><p>{e(targets)}</p>
<p>{e(labels['native_size'])} {row['native_size'][0]}×{row['native_size'][1]} → {e(labels['HD_size'])} {row['HD_size'][0]}×{row['HD_size'][1]} · <code>{row['source_sha256'][:12]}</code></p>
<a href="{e(row['pair']['path'])}" target="_blank"><img loading="lazy" src="{e(row['pair']['path'])}" width="{row['pair']['size'][0]}" height="{row['pair']['size'][1]}" alt="{e(row['member'])}"></a>
<nav><a href="{e(row['pair']['path'])}" target="_blank">{e(labels['full'])}</a><a href="{e(row['detail']['path'])}" target="_blank">{e(labels['detail'])}</a></nav>
<details><summary>{e(labels['detail'])}</summary><a href="{e(row['detail']['path'])}" target="_blank"><img loading="lazy" src="{e(row['detail']['path'])}" alt="UV"></a></details></article>''')
    overview=' · '.join(f'<a href="{e(name)}" target="_blank">{index+1:02d}</a>' for index,name in enumerate(sheets))
    return f'''<!doctype html><html lang="{e(labels['locale'])}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(labels['title'])}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#14161a;color:#e7e9ed;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif}}header,main{{max-width:1600px;margin:auto;padding:22px}}header{{position:sticky;top:0;background:#171a20f5;z-index:2;border-bottom:1px solid #42454c}}h1{{font-size:24px;margin:0 0 8px}}h2{{font-size:21px}}p{{margin:8px 0;color:#b9c0cb}}a{{color:#9bd7ff}}input{{min-width:45%;padding:11px;background:#242934;color:white;border:1px solid #5c6574;border-radius:6px}}button{{padding:9px 16px;margin:4px;background:#293140;color:#fff;border:1px solid #69758c;border-radius:6px;cursor:pointer}}button.active{{background:#326491}}article{{border:1px solid #3d4451;padding:16px;margin:0 0 22px;border-radius:8px;background:#1a1e25}}img{{display:block;max-width:100%;height:auto;background:#191b20}}nav{{display:flex;gap:25px;margin-top:10px}}details{{margin-top:12px}}.hidden{{display:none}}code{{font-size:13px}}.small{{font-size:13px}}
</style><header><h1>{e(labels['title'])}</h1><p>{e(labels['instructions'])}</p><p class="small">{e(labels['alpha'])}</p>
<input id="q" placeholder="{e(labels['search'])}" aria-label="{e(labels['search'])}">
<button data-filter="all" class="active">{e(labels['all'])}</button><button data-filter="artwork">{e(labels['artwork'])}</button><button data-filter="font">{e(labels['font'])}</button><span id="count"></span>
<p class="small">{e(labels['overview'])}: {overview} · <a href="comparison-manifest.json">JSON</a></p></header><main><p>{e(labels['guide'])}</p>{''.join(cards)}</main>
<script>let kind='all';const cards=[...document.querySelectorAll('article')];function apply(){{const q=document.querySelector('#q').value.toLowerCase().trim();let n=0;for(const c of cards){{const show=(kind==='all'||c.dataset.kind===kind)&&c.dataset.search.includes(q);c.classList.toggle('hidden',!show);n+=Number(show)}}document.querySelector('#count').textContent=n+' / '+cards.length;}}document.querySelector('#q').addEventListener('input',apply);document.querySelectorAll('[data-filter]').forEach(b=>b.addEventListener('click',()=>{{kind=b.dataset.filter;document.querySelectorAll('[data-filter]').forEach(x=>x.classList.toggle('active',x===b));apply()}}));apply();</script></html>'''


def build(args):
    output=args.output.resolve()
    if output.exists():raise FileExistsError('Comparison output must be a new directory')
    package=args.package.resolve();meta_bytes=(package/MANIFEST).read_bytes();meta=json.loads(meta_bytes)
    native_manifest_bytes=args.manifest.read_bytes();native_manifest=json.loads(native_manifest_bytes)
    before_iso=identity(args.iso)
    if before_iso!=meta['localized_iso'] or before_iso!=native_manifest['modified']:
        raise ValueError('Comparison ISO differs from the actual HD localization')
    labels=read(args.labels);font=ImageFont.truetype(str(args.label_font),22)
    if labels.get('format')!='texture-comparison-labels' or labels.get('version')!=1:
        raise ValueError('Unknown review label schema')
    binding_doc=read(args.bindings);bindings={r['source_sha256']:r for r in binding_doc['native_bindings']}
    source_rows={r['filename']:r for r in meta['textures']}
    jobs=[{'source_sha256':r['source_sha256'],'native_sha256':r['native_sha256'],
           'reference':r['reference'],'filename':r['canonical_filename'],'kind':'artwork'} for r in meta['localized_sources']]
    fonts=[]
    for row in meta['textures']:
        if row['role']=='existing-authored-font':
            bound=bindings[row['original_source_sha256']]
            fonts.append({'source_sha256':row['original_source_sha256'],'native_sha256':row['native_source_sha256'],
                          'reference':bound['reference'],'filename':row['filename'],'kind':'font'})
    fonts.sort(key=lambda r:int(re.search(r'(\d+)(?=\.[^.]+$)',r['reference']['member']).group(1)))
    jobs+=fonts
    slots={r['sha256']:r for r in read(args.slots)['textures']}
    iso=IsoImage(args.iso)
    @lru_cache(maxsize=12)
    def archive(name):return parse_res(iso.read(name))
    records=[];saved_paths=[]
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.'+output.name+'-',dir=output.parent) as temporary:
        stage=Path(temporary)/'review';stage.mkdir()
        for number,job in enumerate(jobs,1):
            ref=job['reference'];data=archive(ref['resource'])
            members=[m for m in data.entries if (m.name,m.offset,m.size)==(ref['member'],ref['offset'],ref['size'])]
            if len(members)!=1:raise ValueError('Native comparison resource reference is ambiguous')
            payload=data.read(members[0])
            if digest(payload)!=job['native_sha256']:raise ValueError('Current native comparison texture changed')
            state={'ta0':0,'ta1':128,'aem':False} if payload[34] in (1,0x81) else None
            info=_replacement_info(payload,state)
            if tim2_replacement_identity(payload,clut16_texa=state)['filename']!=job['filename']:
                raise ValueError('HD comparison file does not use the same complete native palette key')
            table=[bytes(c) for c in info.palette]
            span=memoryview(payload)[info.pixel_offset:info.pixel_offset+info.width*info.height]
            native=Image.frombytes('RGBA',(info.width,info.height),b''.join(table[i] for i in span))
            media=source_rows[job['filename']];path=package/media['path'];before_hd=identity(path)
            if before_hd!={k:media['file'][k] for k in ('size','sha256')}:raise ValueError('Actual delivered HD PNG changed')
            with Image.open(path) as im:im.load();hd=im.convert('RGBA')
            left,right=same_size(native,hd)
            title=f"{number:03d}  {ref['member']}  {job['source_sha256'][:12]}"
            plate,proof=pair_plate(left,right,font=font,title=title,left_label=labels['left'],right_label=labels['right'],
                                   detail=f'{native.width}x{native.height} -> {hd.width}x{hd.height}; UV: x0 y0')
            stem=f"{number:03d}-{Path(ref['member']).stem}-{job['source_sha256'][:12]}"
            pair_path=stage/'pairs'/(stem+'.png');pair_info=save_png(plate,pair_path);pair_info['path']=pair_path.relative_to(stage).as_posix()
            with Image.open(pair_path) as im:im.load();verify_pair(im,left,right,proof['left'],proof['right'])
            targets={};regions=[]
            if job['kind']=='artwork':
                delta=read(args.locale/f"artwork/{job['source_sha256'][:12]}.json");targets=delta['targets']
                for slot in slots[job['source_sha256']]['slots']:
                    if slot['id'] in targets:regions.append((slot['rect'],targets[slot['id']]))
                if not regions:regions=[(r,str(index+1)) for index,r in enumerate(delta['allowed_rectangles'])]
            else:
                half_w,half_h=info.width//2,info.height//2
                regions=[([x,y,half_w,half_h],f'UV {x},{y}') for y in (0,half_h) for x in (0,half_w)]
            detail_image,region_proofs=stack_regions(left,right,regions,font,labels,title)
            detail_path=stage/'details'/(stem+'.png');detail_info=save_png(detail_image,detail_path);detail_info['path']=detail_path.relative_to(stage).as_posix()
            if identity(path)!=before_hd:raise ValueError('HD input changed during review construction')
            records.append({'number':number,'kind':job['kind'],'member':ref['member'],'reference':ref,
                            'source_sha256':job['source_sha256'],'native_sha256':job['native_sha256'],
                            'HD_source_path':str(path),'HD_source_identity':before_hd,'native_size':list(native.size),
                            'HD_size':list(hd.size),'targets':targets,'pair':pair_info,'detail':detail_info,
                            'panel_proof':proof,'regions':region_proofs,'geometry_verified':True})
            saved_paths.append(pair_path)
            if number%25==0 or number==len(jobs):print(f'COMPARING pairs={number}/{len(jobs)} source_pixels=preserved panel_size=equal',flush=True)
        sheets=[]
        for start in range(0,len(records),16):
            sheet=Image.new('RGB',(2560,1408),(20,21,24));draw=ImageDraw.Draw(sheet)
            for pos,(row,path) in enumerate(zip(records[start:start+16],saved_paths[start:start+16])):
                x=(pos%4)*640;y=(pos//4)*352
                draw.text((x+8,y+3),f"{row['number']:03d} {row['member']}",font=font,fill='white')
                with Image.open(path) as im:
                    im.load();thumb=im.copy();thumb.thumbnail((624,310),Image.Resampling.NEAREST)
                sheet.paste(thumb,(x+(640-thumb.width)//2,y+36+(310-thumb.height)//2))
            name=f'overview/{start//16+1:02d}.jpg';p=stage/name;p.parent.mkdir(exist_ok=True)
            sheet.save(p,quality=95);sheets.append(name)
            with Image.open(p) as im:im.load();assert im.size==sheet.size
        if identity(args.iso)!=before_iso or (package/MANIFEST).read_bytes()!=meta_bytes or args.manifest.read_bytes()!=native_manifest_bytes:
            raise ValueError('An owning comparison source changed during export')
        manifest={'format':'same-size-localized-texture-comparison','version':1,
                  'native_ISO':{'path':str(args.iso.resolve()),'identity':before_iso},
                  'HD_manifest':{'path':str((package/MANIFEST).resolve()),'sha256':digest(meta_bytes)},
                  'summary':{'artwork':len(jobs)-len(fonts),'fonts':len(fonts),'pairs':len(jobs),
                             'fixed_UV_detail_pairs':sum(len(r['regions']) for r in records)},
                  'policy':{'left':'current localized ISO, exact NEAREST x4','right':'delivered canonical HD PNG, no resampling',
                            'alignment':'none; whole UV canvases unchanged','preview_alpha':'min(raw_alpha*2,255), same checker',
                            'gameplay_screenshot':False,'artwork_approved':False},'textures':records,'overviews':sheets}
        p=stage/'comparison-manifest.json';p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
        assert read(p)==manifest
        p=stage/'index.html';page=make_html(records,sheets,labels);p.write_text(page,encoding='utf8',newline='\n')
        assert p.read_text('utf8')==page and page.count('<article ')==len(jobs)
        (stage/'README.txt').write_text(labels['instructions']+'\n'+labels['alpha']+'\n'+labels['guide']+'\n',encoding='utf8')
        stage.rename(output)
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','manifest','package','bindings','slots','locale','labels','label-font','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--zip',type=Path)
    args=parser.parse_args();result=build(args)
    if args.zip:
        if args.zip.exists():raise FileExistsError('Comparison ZIP must be new')
        with zipfile.ZipFile(args.zip,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
            for path in sorted(args.output.rglob('*')):
                if path.is_file():archive.write(path,path.relative_to(args.output).as_posix())
        with zipfile.ZipFile(args.zip) as archive:
            if archive.testzip() is not None:raise ValueError('Comparison ZIP CRC readback differs')
    summary=result['summary']
    print(f"COMPARISON PASS artwork={summary['artwork']} fonts={summary['fonts']} pairs={summary['pairs']} same_size=exact UV=unaltered source_files=unchanged")
    print(args.output.resolve()/'index.html')
    if args.zip:print(args.zip.resolve())


if __name__=='__main__':main()
