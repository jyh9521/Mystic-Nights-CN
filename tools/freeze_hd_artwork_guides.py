#!/usr/bin/env python3
"""Freeze selected HD lettering regions into source-bound, replayable locale data.

Only text-edit regions are stored, not complete game texture atlases. Runtime
builds consume the resulting RLE recipes and user-supplied HD pack, not local
imagegen folders, old authoring workspaces or a live generation service.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile

from PIL import Image

from _bootstrap import ROOT
from mysticnights.hd_image_localization import encode_guide_regions, decode_guide_regions
from mysticnights.hd_image_localization import region_mask
from mysticnights.texture_install import _json


def sha(data):
    return hashlib.sha256(data).hexdigest()


def freeze(index_path, locale_path, output):
    index_bytes = index_path.read_bytes(); index = _json(index_bytes)
    locale_bytes = locale_path.read_bytes(); locale = _json(locale_bytes)
    if (index.get('format') != 'recovered-hd-localization-guides' or index.get('version') != 1
            or index.get('scale') != 4 or not isinstance(index.get('textures'), list)
            or not index['textures'] or index.get('summary', {}).get('textures') != len(index['textures'])):
        raise ValueError('Complete current high-resolution guide index required')
    artwork = {}
    for name in locale['artwork_files']:
        path = locale_path.parent / name; delta = _json(path.read_bytes())
        if delta.get('format') == 'indexed-artwork-delta':
            artwork[delta['source_sha256']] = (delta, path)
    sources = {r['source_sha256'] for r in index['textures']}
    if len(sources) != len(index['textures']) or sources != set(artwork):
        raise ValueError('HD mother-source closure differs from all localized native artwork')
    output = output.resolve()
    if output.exists():
        raise FileExistsError('Frozen HD guide output must be a new directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    catalogue = {'format': 'hd-image-localization-catalogue', 'version': 1, 'scale': 4,
                 'locale': locale.get('locale'), 'native_graphics_catalogue_sha256': sha(locale_bytes),
                 'source_guide_index_sha256': sha(index_bytes),
                 'source_policy': 'selected same-lettering HD mothers / exact current outline recipes; native sample grid authoritative',
                 'textures': []}
    with tempfile.TemporaryDirectory(prefix='.'+output.name+'-', dir=output.parent) as temporary:
        stage = Path(temporary)/'recipes'; (stage/'regions').mkdir(parents=True)
        for row in index['textures']:
            source = row['source_sha256']; delta, native_recipe = artwork[source]
            if row.get('source_native_sha256') != delta['modified_sha256']:
                raise ValueError('Guide is not bound to the current native artwork: '+source[:12])
            path = Path(row['path']); data = path.read_bytes()
            if sha(data) != row['png_sha256']:
                raise ValueError('HD mother/guide changed after selection: '+source[:12])
            with Image.open(path) as image:
                image.load(); guide = image.convert('RGBA')
            if (guide.size != (delta['profile'][0]*4, delta['profile'][1]*4)
                    or sha(guide.tobytes()) != row['rgba_sha256']):
                raise ValueError('HD guide pixel dimensions/hash differ')
            masters = []
            for mother in row.get('mothers', []):
                masters.append({key: value for key, value in mother.items() if key != 'path'})
            rectangles = row.get('hd_native_rectangles', delta['allowed_rectangles'])
            native_size = tuple(delta['profile'][:2])
            original_mask = region_mask(native_size, delta['allowed_rectangles'])
            hd_mask = region_mask(native_size, rectangles)
            if (original_mask & ~hd_mask).any():
                raise ValueError('HD regions omit a current native lettering region')
            donor = row.get('explicit_hd_donor')
            if donor is not None and donor.get('source_sha256') != source:
                raise ValueError('Explicit other-version HD donor has another native owner')
            if (hd_mask & ~original_mask).any() and donor is None:
                raise ValueError('Expanded foreign-language label removal requires explicit source-bound HD donor')
            recipe = {'format': 'hd-localized-artwork-guide', 'version': 1, 'scale': 4,
                      'source_sha256': source, 'localized_native_sha256': delta['modified_sha256'],
                      'native_recipe_sha256': sha(native_recipe.read_bytes()),
                      'targets': delta['targets'], 'width': guide.width, 'height': guide.height,
                      'native_rectangles': rectangles,
                      'original_native_rectangles': delta['allowed_rectangles'],
                      'explicit_hd_donor': donor,
                      'alpha_policy': 'display-normalized guide, not raw replacement alpha',
                      'method': row['guide_kind'], 'masters': masters,
                      'registration': row.get('registration'), 'variant_registration': row.get('variant_registration'),
                      'verification': row.get('verification'), 'verification_flags': row.get('verification_flags'),
                      'truthful_source_category': row.get('truthful_source_category'),
                      'current_authoring_method': row.get('current_authoring_method'),
                      'native_registration_proofs': [
                          {**{k:v for k,v in proof.items() if k!='path'},
                           **({'record_filename':Path(proof['path']).name} if proof.get('path') else {})}
                          for proof in row.get('native_registration_proofs', [])],
                      'source_guide_png_sha256': row['png_sha256'],
                      'final_artwork_approval': False,
                      'regions': encode_guide_regions(guide, rectangles)}
            restored = decode_guide_regions(recipe)
            for region in recipe['regions']:
                x, y, w, h = region['rect']
                if restored.crop((x,y,x+w,y+h)).tobytes() != guide.crop((x,y,x+w,y+h)).tobytes():
                    raise ValueError('Frozen guide region pixel readback differs')
            relative = 'regions/'+source[:12]+'.json.gz'; destination = stage/relative
            payload = (json.dumps(recipe, ensure_ascii=False, separators=(',', ':'))+'\n').encode('utf8')
            stored = gzip.compress(payload, compresslevel=9, mtime=0)
            destination.write_bytes(stored)
            if gzip.decompress(destination.read_bytes()) != payload:
                raise ValueError('Compressed HD region recipe readback differs')
            catalogue['textures'].append({'source_sha256': source, 'localized_native_sha256': delta['modified_sha256'],
                                          'path': relative, 'encoding': 'gzip-json', 'decoded_size': len(payload),
                                          'sha256': sha(stored), 'method': recipe['method']})
        if index_path.read_bytes() != index_bytes or locale_path.read_bytes() != locale_bytes:
            raise ValueError('Guide index/native catalogue changed during freeze')
        destination = stage/'catalogue.json'
        destination.write_text(json.dumps(catalogue, ensure_ascii=False, indent=2)+'\n', encoding='utf8', newline='\n')
        if _json(destination.read_bytes()) != catalogue:
            raise ValueError('Frozen guide catalogue readback differs')
        stage.rename(output)
    return catalogue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guides', type=Path, required=True)
    parser.add_argument('--locale', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); result = freeze(args.guides, args.locale, args.output)
    print(f"HD_GUIDES FROZEN sources={len(result['textures'])} scale=4 regions=source-bound native_fallback=0")
    print(args.output.resolve()/'catalogue.json')


if __name__ == '__main__':
    main()
