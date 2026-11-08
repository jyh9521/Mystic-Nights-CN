#!/usr/bin/env python3
"""Recover source-bound HD detail guides from the selected native-art mothers.

These are authoring guides, not installable replacement textures. Native geometry
and later authoring corrections remain authoritative. No original game input or
locale-native patch is written by this tool.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

from _bootstrap import ROOT
from mysticnights.iso9660 import IsoImage
from mysticnights.resources import parse_res
from mysticnights.graphics import decode_tim2


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_text('utf8'))


def box(rect, scale=1):
    x, y, w, h = rect
    return x * scale, y * scale, (x + w) * scale, (y + h) * scale


def pure_helpers(path, names, namespace):
    module = ast.parse(path.read_text('utf8'))
    selected = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in selected} != set(names):
        raise ValueError('Recovered registration helper set differs')
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


def decode_rle(runs, width, height):
    raw = bytearray()
    for count, color in runs:
        raw.extend(bytes(color) * count)
    if len(raw) != width * height * 4:
        raise ValueError('Current authored HD layer RLE dimensions differ')
    return Image.frombytes('RGBA', (width, height), bytes(raw))


def display_alpha(image):
    image = image.convert('RGBA')
    image.putalpha(image.getchannel('A').point([min(255, value * 255 // 128) for value in range(256)]))
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recovered', type=Path, default=ROOT / 'build/hd-localization-20261107/recovered')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/hd-localization-20261107/guides')
    parser.add_argument('--iso', type=Path, default=ROOT / '[full2]미스틱 나이츠(K).iso')
    parser.add_argument('--only', nargs='*', help='Update only these guide keys, preserving other indexed artifacts')
    args = parser.parse_args()
    recovered, output = args.recovered.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    mapped = load(recovered / 'texture-master-map.json')['textures']
    rows = {row['key']: row for row in mapped}
    specifications = load(ROOT / 'assets/graphics-text-slots.json')['textures']
    specs = {row['sha256'][:12]: row for row in specifications}
    iso = IsoImage(args.iso)
    source_data, originals, native_deltas = {}, {}, {}
    for key, row in rows.items():
        ref = row['reference']; archive = parse_res(iso.read(ref['resource']))
        members = [e for e in archive.entries if (e.name, e.offset, e.size) ==
                   (ref['member'], ref['offset'], ref['size'])]
        if len(members) != 1:
            raise ValueError('Guide native source reference differs')
        data = archive.read(members[0])
        if sha(data) != row['source_sha256']:
            raise ValueError('Guide native source SHA differs')
        source_data[key] = data; originals[key] = decode_tim2(data)[0]
        native_deltas[key] = load(ROOT / 'locales/zh-CN/artwork' / (key + '.json'))
    source_audit = load(ROOT / 'build/hd-port-audit-20261107/audit.json')
    captured = {row['source_sha256'][:12]: row for row in source_audit['source_tim2']}
    external = Path(r'C:\Users\noway\Downloads\20055_HD_Textures\SCKA-20055\replacements')
    hd_recipe_bytes = (ROOT / 'locales/zh-CN/hd-artwork.json').read_bytes()
    hd_recipe = json.loads(hd_recipe_bytes)
    modified_to_original = {row['current_native_sha256']: key for key, row in rows.items()}
    hd_rows = {modified_to_original[row['source_sha256']]: row for row in hd_recipe['textures']}
    recovered_code = recovered / 'archived-code/build/art-style-review/import_generated.py'
    helper_names = {'scaled_crop', 'mask_from', 'white', 'silver', 'gold', 'copper', 'orange',
                    'glyph_layer', 'fit_layer', 'erase_letters', 'apply_change'}
    helpers = pure_helpers(recovered_code, helper_names,
        {'Image': Image, 'ImageFilter': ImageFilter, 'ImageChops': ImageChops, 'ImageDraw': ImageDraw})
    outline_code = recovered / 'archived-code/build/feedback-17e7/register.py'
    outline = pure_helpers(outline_code, {'font_layer'}, {'Image': Image, 'ImageFont': ImageFont,
        'ImageDraw': ImageDraw, 'ROOT': ROOT})['font_layer']
    selected_keys = set(args.only or rows)
    prior_rows = {r['key']: r for r in load(output / 'guide-index.json')['textures']} if args.only else {}
    reports = {}; guides = {}; direct_pending = set(selected_keys)
    if args.only:
        for key in rows.keys() - selected_keys:
            record = prior_rows[key]; path = Path(record['path'])
            if sha(path.read_bytes()) != record['sha256']:
                raise ValueError('Preserved authoring guide identity differs')
            with Image.open(path) as saved:
                guides[key] = saved.convert('RGBA')
            reports[key] = record

    def mother(record):
        path = Path(record['path'])
        data = path.read_bytes()
        if sha(data) != record['sha256']:
            raise ValueError('Recovered mother SHA differs')
        with Image.open(path) as image:
            return image.convert('RGBA')

    def best_mother(row):
        initial = [r for r in row['direct_masters'] if r['kind'] == 'initial-selected-localized-raster'
                   and not r['record_id'].endswith('-clean')]
        if initial:
            return sorted(initial, key=lambda r: not r.get('matches_current_native_bytes', False))[0]
        selected = [r for r in row['direct_masters'] if r['kind'] == 'selected-source-style-master'
                    and not any(token in r['record_id'] for token in ('blank', 'clean', 'material', 'beds', 'plate'))]
        return selected[-1] if selected else None

    def base(key, selected):
        size = tuple(v * 4 for v in originals[key].size)
        cap = captured.get(key, {})
        candidate = cap.get('exact_pack_file') or next(iter(cap.get('same_texture_bits_files', [])), None)
        if candidate:
            path = external / candidate
            with Image.open(path) as image:
                image = display_alpha(image).resize(size, Image.Resampling.BOX)
            return image, {'kind': 'captured-HD-material', 'path': str(path), 'sha256': sha(path.read_bytes()),
                           'capture_match': 'exact' if cap.get('exact_pack_file') else 'texture-and-bits-only'}
        if selected and selected.get('record_id') not in ('feedback-ok-back-equal-pairs',):
            return mother(selected).resize(size, Image.Resampling.LANCZOS), {'kind': 'selected-HD-composition',
                'path': selected['path'], 'sha256': selected['sha256']}
        return originals[key].resize(size, Image.Resampling.BICUBIC), {'kind': 'native-context-only',
                'detail_claim': 'none outside genuine authored layers'}

    def put_hi(canvas, layer, rect, height=None, align='center'):
        fitted, position = helpers['fit_layer'](layer, rect, height)
        if align == 'left':
            position = (rect[0], position[1])
        size = fitted.width * 4, fitted.height * 4
        high = layer.resize(size, Image.Resampling.LANCZOS)
        canvas.alpha_composite(high, (position[0] * 4, position[1] * 4))
        return [position[0], position[1], fitted.width, fitted.height]

    def copy_region(canvas, selected, rect):
        resized = mother(selected).resize(canvas.size, Image.Resampling.LANCZOS)
        rotation = {'nosignal_upright':Image.Transpose.ROTATE_90,
                    'food_upright':Image.Transpose.ROTATE_90,
                    'powerwatch':Image.Transpose.ROTATE_180}.get(selected['record_id'])
        if rotation is not None:
            resized = resized.transpose(rotation)
        canvas.paste(resized.crop(box(rect, 4)), (rect[0] * 4, rect[1] * 4))

    # Initial full-atlas raster registrations are the actual selected source
    # images, not a magnification of the final low-resolution native glyphs.
    for key, row in rows.items():
        if key not in selected_keys:
            continue
        selected = best_mother(row)
        if not selected:
            continue
        image, material = base(key, selected)
        for rect in row['allowed_native_rectangles']:
            copy_region(image, selected, rect)
        guides[key] = image
        reports[key] = {'source_sha256': row['source_sha256'], 'source_native_sha256': row['current_native_sha256'],
            'member': row['member'], 'guide_kind': 'selected-HD-raster-registered-to-native-beds',
            'material': material, 'mothers': [selected], 'allowed_native_rectangles': row['allowed_native_rectangles'],
            'verification': 'historical-generated-raster-bound-to-current-native' if selected.get('matches_current_native_bytes')
                else 'genuine-historical-detail-guide; later native registration must be geometry-locked',
            'current_authoring_method': row['current_authoring_method'], 'final_artwork_approval': False}
        direct_pending.discard(key)

    # These two signs subsequently rejected the full raster's rectangular
    # backing. Keep its genuinely authored Chinese ink, but only overlay its
    # glyph silhouette onto own-source HD lighting and the selected clean plate.
    for key,clean_id in [('3cdf7f68dbec','nosignal-cleanplate-191'),('ca6e1f00f5ea','nosignal-cleanplate-211')]:
        if key not in selected_keys:
            continue
        row=rows[key];selected=best_mother(row);image,material=base(key,None)
        native=np.asarray(originals[key].crop((193,129,250,250)).transpose(Image.Transpose.ROTATE_270)).astype(float)
        allowed=np.zeros(native.shape[:2],bool);allowed[15:50,0:113]=True
        oldink=(native[:,:,0]/(native[:,:,1]+1)>.20)&(native[:,:,0]>10)&allowed
        oldink=np.asarray(Image.fromarray(oldink.astype('uint8')*255).filter(ImageFilter.MaxFilter(3)))>0
        oldink&=allowed
        clean_path=recovered/'selected-masters'/(clean_id+'.png')
        donor=Image.open(clean_path).convert('RGBA').resize((484,228),Image.Resampling.LANCZOS)
        context=image.crop((772,516,1000,1000)).transpose(Image.Transpose.ROTATE_270)
        oldmask=Image.fromarray(oldink.astype('uint8')*255).resize(context.size,Image.Resampling.NEAREST)
        context.paste(donor,(0,0),oldmask)
        # Full-atlas authored source has the upright layout; its inverse-UV
        # registration matches the historical native method exactly.
        full=mother(selected).resize(image.size,Image.Resampling.LANCZOS).transpose(Image.Transpose.ROTATE_90)
        glyph_crop=full.crop((772,516,1000,1000)).transpose(Image.Transpose.ROTATE_270)
        pixels=np.asarray(glyph_crop).astype(float)
        glyphmask=(pixels[:,:,0]/(pixels[:,:,1]+1)>.18)&(pixels[:,:,0]>10)
        guard=np.zeros(glyphmask.shape,bool);guard[68:188,60:400]=True;glyphmask&=guard
        context.paste(glyph_crop,(0,0),Image.fromarray(glyphmask.astype('uint8')*255))
        image.paste(context.transpose(Image.Transpose.ROTATE_90),(772,516))
        guides[key]=image;reports[key]={'source_sha256':row['source_sha256'],
            'source_native_sha256':row['current_native_sha256'],'member':row['member'],
            'guide_kind':'current-mask-only-selected-nosignal-art-over-own-HD-lighting',
            'material':material,'mothers':[selected,{'path':str(clean_path),'sha256':sha(clean_path.read_bytes()),
                'kind':'selected-HD-clean-material-under-old-Latin-ink-only'}],
            'registration':{'source_transpose':'ROTATE_90','native_crop':[193,129,57,121],
                'upright_native_glyph_roi':[15,17,85,30],
                'background_policy':'no full historical generated rectangular backing; own source-HD outside old/new ink'},
            'allowed_native_rectangles':row['allowed_native_rectangles'],
            'verification':'same selected Chinese face, current feedback-eight mask-only registration route; final native sampling lock required',
            'final_artwork_approval':False}

    # The current authored 4x RLE foregrounds are exact glyph sources. Do not
    # call their old nearest-scaled base a true high-resolution material master.
    for key, recipe in hd_rows.items():
        if key not in selected_keys:
            continue
        row = rows[key]
        selected = best_mother(row)
        image, material = base(key, selected)
        true_plates = [r for r in row['direct_masters'] if r['kind'] == 'selected-source-style-master'
                       and any(token in r['record_id'] for token in ('lab-blue-clean', 'lab-red-clean', 'e97f-control'))]
        if true_plates:
            selected = true_plates[-1]
            for rect in row['allowed_native_rectangles']:
                copy_region(image, selected, rect)
            material = {'kind': 'genuine-HD-physical-surface-master', 'path': selected['path'], 'sha256': selected['sha256']}
        else:
            # Preserve only context; the material will be repaired against the
            # external DDS by the final compositor, not inferred from this base.
            from mysticnights.artwork import apply_artwork
            from mysticnights.hd_font import raw_atlas
            localized = apply_artwork(source_data[key], native_deltas[key])
            blank = apply_artwork(localized, recipe['base_delta'])
            native_blank = display_alpha(raw_atlas(blank, clut16_texa=recipe.get('clut16_texa')))
            scaled = native_blank.resize(image.size, Image.Resampling.BICUBIC)
            for rect in row['allowed_native_rectangles']:
                image.paste(scaled.crop(box(rect, 4)), (rect[0] * 4, rect[1] * 4))
            material['guide_bed_detail_claim'] = 'none: native clean context only; use captured DDS for final material'
        layers = []
        for layer in recipe['layers']:
            x, y, w, h = layer['rect']; sprite = decode_rle(layer['pixels_rle'], w, h)
            if layer['mode'] == 'replace-region':
                image.paste(display_alpha(sprite), (x, y))
            else:
                old_alpha = image.getchannel('A').crop((x, y, x + w, y + h))
                image.alpha_composite(sprite, (x, y))
                if layer['mode'] == 'rgb-mask-keep-alpha':
                    alpha = image.getchannel('A'); alpha.paste(old_alpha, (x, y)); image.putalpha(alpha)
                elif layer['mode'] == 'rgba-mask':
                    coverage = sprite.getchannel('A'); peak = min(255, layer['alpha_peak'] * 255 // 128)
                    alpha = image.getchannel('A')
                    mixed = Image.composite(Image.new('L', (w, h), peak), old_alpha, coverage)
                    alpha.paste(mixed, (x, y)); image.putalpha(alpha)
            layers.append({'id': layer['id'], 'rect': layer['rect'], 'mode': layer['mode'],
                           'authored_rgba_sha256': sha(sprite.tobytes())})
        guides[key] = image
        reports[key] = {'source_sha256': row['source_sha256'], 'source_native_sha256': row['current_native_sha256'],
            'member': row['member'], 'guide_kind': 'exact-current-authored-HD-glyph-layers', 'material': material,
            'mothers': [selected] if selected else [], 'layers': layers,
            'allowed_native_rectangles': row['allowed_native_rectangles'],
            'verification': 'current source-bound RLE; old base never claimed as HD',
            'recipe_sha256': sha(hd_recipe_bytes), 'final_artwork_approval': False}
        direct_pending.discard(key)

    # Native e004/17e7 text is itself rendered from these locked outlines, so
    # rendering the same saved parameters at 4x preserves its face and geometry.
    outline_plan_path = recovered / 'outline-guide-registration.json'
    outline_plan_bytes = outline_plan_path.read_bytes()
    outline_plan = json.loads(outline_plan_bytes)
    font_data = (ROOT / 'build/fonts/NotoSansCJKsc-Regular.otf').read_bytes()
    for plan in outline_plan['plans']:
        key = plan['key']; row = rows[key]
        if key not in selected_keys:
            continue
        if plan['native_sha256'] != row['current_native_sha256'] or sha(font_data) != plan['font_sha256']:
            raise ValueError('Saved native outline registration identity differs')
        if key in hd_rows:
            continue
        image = guides.get(key)
        if image is None:
            image, material = base(key, None)
        else:
            material = reports[key].get('material', {'kind': 'selected-HD-raster-context'})
        clean_record = plan['clean_plate']; clean_path = Path(clean_record['path'])
        if sha(clean_path.read_bytes()) != clean_record['sha256']:
            raise ValueError('Outline clean-plate mother differs')
        pr = plan['clean_plate_native_rect']
        clean = Image.open(clean_path).convert('RGBA').resize((pr[2] * 4, pr[3] * 4), Image.Resampling.LANCZOS)
        plate = image.copy(); plate.paste(clean, (pr[0] * 4, pr[1] * 4))
        for rect in plan['clear_native_rectangles']:
            image.paste(plate.crop(box(rect, 4)), (rect[0] * 4, rect[1] * 4))
        additional_plates = []
        for extra in plan.get('additional_clean_plates', []):
            path = Path(extra['path'])
            if sha(path.read_bytes()) != extra['sha256']:
                raise ValueError('Additional current material mother differs')
            donor = Image.open(path).convert('RGBA')
            if extra.get('rotation'):
                donor = donor.rotate(-extra['rotation'], expand=True)
            rect = extra['native_rect']
            donor = donor.resize((rect[2]*4,rect[3]*4),Image.Resampling.LANCZOS)
            plate = image.copy();plate.paste(donor,(rect[0]*4,rect[1]*4))
            for clear in extra['clear_native_rectangles']:
                image.paste(plate.crop(box(clear,4)),(clear[0]*4,clear[1]*4))
            additional_plates.append(extra)
        glyphs = []
        for specification in plan['fonts']:
            face = ImageFont.truetype(io.BytesIO(font_data), specification['em'] * 8)
            stroke = round(specification['weight'] * 8)
            bounds = face.getbbox(specification['text'], stroke_width=stroke)
            mask = Image.new('L', (bounds[2] - bounds[0] + 16, bounds[3] - bounds[1] + 16))
            ImageDraw.Draw(mask).text((8 - bounds[0], 8 - bounds[1]), specification['text'],
                font=face, fill=255, stroke_width=stroke, stroke_fill=255)
            mask = mask.crop(mask.getbbox()); height = max(1, round(mask.height / 8))
            width = specification['width'] or max(1, round(mask.width / 8))
            mask = mask.resize((width * 4, height * 4), Image.Resampling.BOX)
            color = specification['color']; layer = Image.new('RGBA', mask.size, (*color[:3], 0))
            layer.putalpha(mask.point(lambda value: round(value * color[3] / 255)))
            if specification['rotation']:
                layer = layer.rotate(specification['rotation'], expand=True)
            rect = specification['rect']; nw, nh = layer.width // 4, layer.height // 4
            if nw > rect[2] or nh > rect[3]:
                raise ValueError('Recovered native outline does not fit its original cell')
            position = round(rect[0] + (rect[2] - nw) / 2), round(rect[1] + (rect[3] - nh) / 2)
            image.alpha_composite(layer, (position[0] * 4, position[1] * 4))
            glyphs.append({**specification, 'actual_native_rect': [*position, nw, nh],
                           'authored_rgba_sha256': sha(layer.tobytes())})
        guides[key] = image; reports[key] = {'source_sha256': row['source_sha256'],
            'source_native_sha256': row['current_native_sha256'], 'member': row['member'],
            'guide_kind': 'same-current-native-outline-parameters-at-4x', 'material': material,
            'mothers': [clean_record, *additional_plates], 'font_sha256': sha(font_data), 'glyphs': glyphs,
            'registration': str(outline_plan_path), 'allowed_native_rectangles': row['allowed_native_rectangles'],
            'verification': 'saved source-bound native text parameters; not a substituted face or enlarged native raster',
            'final_artwork_approval': False}
        direct_pending.discard(key)

    # The CLUT16 laboratory member omitted by the old key builder has the same
    # genuine e97f printed-surface master as its CLUT32 siblings, not a new face.
    for key, row in rows.items():
        if key not in selected_keys:
            continue
        if key in hd_rows or not row['current_authoring_method'].startswith('Feedback e97f complete new localized composition: Complete new industrial Ming lab print'):
            continue
        plates = [r for r in row['direct_masters'] if r.get('record_id') == 'feedback-e97f-lab-blue-clean']
        if not plates:
            continue
        selected = plates[0]; image, material = base(key, selected)
        for rect in row['allowed_native_rectangles']:
            copy_region(image, selected, rect)
        guides[key] = image; reports[key] = {'source_sha256': row['source_sha256'],
            'source_native_sha256': row['current_native_sha256'], 'member': row['member'],
            'guide_kind': 'genuine-current-e97f-full-HD-printed-surface-master', 'material': material,
            'mothers': [selected], 'allowed_native_rectangles': row['allowed_native_rectangles'],
            'verification': 'same current full printed-surface raster; source light holes require final native lock',
            'final_artwork_approval': False}
        direct_pending.discard(key)

    # Five source-style mothers reproduce the current native bytes exactly.
    controller = Image.open(recovered / 'art-style-masters/controller.png').convert('RGBA')
    clean_controller = Image.open(recovered / 'art-style-masters/controller-clean.png').convert('RGBA').resize((2048, 2048), Image.Resampling.LANCZOS)
    original_controller = Image.new('RGBA', (512, 512)); tile_keys = {}
    for member, xy in [('U335.TM2', (0, 0)), ('U336.TM2', (256, 0)), ('U337.TM2', (0, 256)), ('U338.TM2', (256, 256))]:
        key = next(key for key, row in rows.items() if row['member'] == member)
        tile_keys[member] = key; original_controller.paste(originals[key], xy)
    combined = original_controller.resize((2048, 2048), Image.Resampling.BICUBIC)
    controller_function = next(n for n in ast.parse(recovered_code.read_text('utf8')).body
                               if isinstance(n, ast.FunctionDef) and n.name == 'controller')
    assignments = [n for n in controller_function.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == 'specs' for t in n.targets)]
    namespace = dict(helpers)
    exec(compile(ast.Module(body=assignments, type_ignores=[]), '<selected controller geometry>', 'exec'), namespace)
    placements = []
    for rect, erase, target, predicate in namespace['specs']:
        combined.paste(clean_controller.crop(box(erase, 4)), (erase[0] * 4, erase[1] * 4))
        layer = helpers['glyph_layer'](controller, rect, predicate)
        placements.append(put_hi(combined, layer, target, 46 if target[3] > 40 else 22))
    rect = [106, 418, 303, 31]
    combined.paste(clean_controller.crop(box(rect, 4)), (rect[0] * 4, rect[1] * 4))
    note = helpers['scaled_crop'](controller, [107, 419, 299, 25])
    white = helpers['mask_from'](note, helpers['white']); orange = helpers['mask_from'](note, helpers['orange'])
    note_layer = Image.new('RGBA', note.size)
    for mask, color in ((white, (245, 245, 238)), (orange, (184, 74, 29))):
        part = Image.new('RGBA', note.size, (*color, 0)); part.putalpha(mask); note_layer.alpha_composite(part)
    note_layer = note_layer.crop(ImageChops.lighter(white, orange).getbbox())
    put_hi(combined, note_layer, rect, 22)
    for member, (x, y) in [('U335.TM2', (0, 0)), ('U336.TM2', (256, 0)), ('U337.TM2', (0, 256)), ('U338.TM2', (256, 256))]:
        key = tile_keys[member]; guides[key] = combined.crop((x * 4, y * 4, (x + 256) * 4, (y + 256) * 4))
        reports[key] = {'source_sha256': rows[key]['source_sha256'], 'source_native_sha256': rows[key]['current_native_sha256'],
            'member': member, 'guide_kind': 'exact-current-selected-mother-glyph-registration',
            'mothers': [{'path': str(recovered / 'art-style-masters/controller.png'), 'sha256': sha((recovered / 'art-style-masters/controller.png').read_bytes())}],
            'allowed_native_rectangles': rows[key]['allowed_native_rectangles'],
            'verification': 'same mothers + archived native registration replayed current native SHA exactly',
            'proof': str(recovered / 'art-style-native-replay.json'), 'final_artwork_approval': False}
        direct_pending.discard(key)
    key = next(key for key, row in rows.items() if row['member'] == 'WARNING.TM2')
    warning = Image.open(recovered / 'art-style-masters/warning.png').convert('RGBA')
    clean_path = recovered / 'art-style-masters/warning-clean.png'
    clean = Image.open(clean_path).convert('RGBA').resize((2048, 2048), Image.Resampling.LANCZOS)
    image, _ = base(key, None)
    for rect, erase, target, height in [([225, 166, 63, 30], [218, 164, 79, 34], [218, 164, 79, 34], 26),
        ([77, 213, 365, 30], [61, 207, 390, 40], [61, 207, 390, 40], 25),
        ([67, 255, 384, 31], [61, 247, 390, 39], [61, 247, 390, 39], 25)]:
        image.paste(clean.crop(box(erase, 4)), (erase[0] * 4, erase[1] * 4))
        put_hi(image, helpers['glyph_layer'](warning, rect), target, height)
    guides[key] = image
    reports[key] = {'source_sha256': rows[key]['source_sha256'], 'source_native_sha256': rows[key]['current_native_sha256'],
        'member': rows[key]['member'], 'guide_kind': 'exact-current-selected-mother-glyph-registration',
        'mothers': [{'path': str(recovered / 'art-style-masters/warning.png'), 'sha256': sha((recovered / 'art-style-masters/warning.png').read_bytes())}],
        'allowed_native_rectangles': rows[key]['allowed_native_rectangles'],
        'verification': 'same mothers + archived native registration replayed current native SHA exactly',
        'proof': str(recovered / 'art-style-native-replay.json'), 'final_artwork_approval': False}
    direct_pending.discard(key)

    # U548/U549 network headings use the selected flat-cyan mother,
    # fitted to the exact original 23px native cells, not a newly chosen face.
    for key, row in rows.items():
        if row['member'] not in ('U548.TM2', 'U549.TM2'):
            continue
        selected = best_mother(row); high = mother(selected); image, material = base(key, selected)
        ink = (155, 234, 240, 209) if row['member'] == 'U548.TM2' else (160, 224, 224, 209)
        for index, slot in enumerate(specs[key]['slots']):
            if not slot.get('install'):
                continue
            rect = slot['rect']; image.paste((0, 0, 0, 0), box(rect, 4))
            crop = helpers['scaled_crop'](high, [0, index * 42.666, 128, 41], (128, 256))
            mask = helpers['mask_from'](crop, lambda r, g, b, a: (min(g, b) - 15) * 255 / 180 if g > r * 1.2 and b > r * 1.2 else 0)
            bounds = mask.point(lambda value: 255 if value > 8 else 0).getbbox()
            sprite = Image.new('RGBA', crop.size, (*ink[:3], 0)); sprite.putalpha(mask.point(lambda value: round(value * ink[3] / 255)))
            put_hi(image, sprite.crop(bounds), rect, 23)
        guides[key] = image; reports[key].update(guide_kind='selected-flat-cyan-mother-exact-23px-registration',
            material=material, verification='historical crop/fit parameters replayed at 4x; final native geometry still authoritative')

    # Settings U339/U340 are WHITE artwork from continuation indices16/17.
    # Their subsequent c7 corrections move the selected glyphs only. Network
    # cyan headings indices31/32 are a different atlas family (U548/U549).
    ui_code = recovered / 'archived-code/build/artwork-continuation/import_ui.py'
    ui = pure_helpers(ui_code, {'crop', 'mask', 'white', 'cyan', 'red', 'take'},
        {'Image': Image, 'ImageFilter': ImageFilter, 'generated': lambda _key: current_high})
    c7_common = recovered / 'archived-code/build/feedback-c7/common.py'
    c7_ink = pure_helpers(c7_common, {'ink'}, {'np': np, 'Image': Image})['ink']
    from mysticnights.artwork import apply_artwork
    settings_rects = {
        '6c34d8b631c7': [[60,32,92,23],[60,82,92,23],[80,113,51,23],
                         [59,168,93,22],[36,199,145,23],[167,26,26,12]],
        'c316f7a8f6f4': [[146,26,23,13],[60,170,34,20],[127,170,34,20],
                         [60,202,34,20],[127,202,34,20]],
    }
    for key, source_rects in settings_rects.items():
        row = rows[key]; selected = best_mother(row); current_high = mother(selected)
        image, material = base(key, selected); placements = []
        for index, slot in enumerate(specs[key]['slots']):
            rect = slot['rect']; image.paste((0, 0, 0, 255), box(rect, 4))
            if key == '6c34d8b631c7':
                predicate, color, height = (ui['cyan'], (70,187,217), 9) if index == 5 else (ui['white'], (255,255,246), 22)
            else:
                predicate, color, height = (ui['red'], (217,65,49), 9) if index == 0 else (ui['white'], (255,255,246), 18)
            sprite = ui['take'](key, source_rects[index], predicate, color)
            placements.append({'source_rect': source_rects[index], 'native_rect': put_hi(image, sprite, rect, height)})
        baseline_path = recovered / 'archived-code/build/feedback-c7/baseline-source' / (key + '.json')
        before_data = apply_artwork(source_data[key], load(baseline_path))
        before = decode_tim2(before_data)[0].convert('RGBA')

        def native_bounds(rect):
            bb = c7_ink(before.crop(box(rect))).getbbox()
            if not bb:
                raise ValueError('Recovered current settings sprite is empty')
            return [rect[0] + bb[0], rect[1] + bb[1], bb[2] - bb[0], bb[3] - bb[1]], bb

        moves = []
        if key == '6c34d8b631c7':
            rect = [10,196,190,30]; source_rect, _ = native_bounds(rect)
            _, vibration = native_bounds([25,166,130,29])
            cx = 25 + (vibration[0] + vibration[2]) / 2
            pos = (round(cx - source_rect[2] / 2), 196 + (30 - source_rect[3]) // 2)
            patch = image.crop(box(source_rect, 4))
            image.paste((0,0,0,255), box(rect, 4)); image.paste(patch, (pos[0]*4, pos[1]*4))
            moves.append({'source_native_rect':source_rect,'target_native_position':list(pos),
                          'reason':'c7 camera-reset optical center equals vibration line'})
        else:
            for y in (170,202):
                rect=[123,y,47,22]; source_rect,_=native_bounds([129,y,41,22])
                _, on=native_bounds([58,y,33,22]); pos=(123+on[0],y+(22-source_rect[3])//2)
                patch=image.crop(box(source_rect,4))
                image.paste((0,0,0,255),box(rect,4));image.paste(patch,(pos[0]*4,pos[1]*4))
                moves.append({'source_native_rect':source_rect,'target_native_position':list(pos),
                              'reason':'c7 same ON/OFF checkbox left gap'})
        guides[key]=image;reports[key]={'source_sha256':row['source_sha256'],
            'source_native_sha256':row['current_native_sha256'],'member':row['member'],
            'guide_kind':'current-white-settings-selected-mother-and-c7-registration',
            'material':material,'mothers':[selected],'initial_registration':placements,'current_registration':moves,
            'registration_origins':[str(ui_code),str(recovered/'archived-code/build/feedback-c7/register_ui.py')],
            'baseline_native_sha256':sha(before_data),'allowed_native_rectangles':row['allowed_native_rectangles'],
            'verification':'correct source-bound white-art atlas + current c7 optical positions; native replay separately recorded',
            'final_artwork_approval':False}

    # Current c7 EXIT signs share one selected TRANSPARENT authored sprite,
    # not a new font and not the larger lettering from their first full atlas.
    exit_path = recovered / 'selected-masters/exit-transparent-lettering.png'
    exit_expected = 'baa7775ad29dd720dd6d3f802ac9c658e878e60a0a342ad4a3c80c35357e3b24'
    if sha(exit_path.read_bytes()) != exit_expected:
        raise ValueError('Selected canonical EXIT lettering identity differs')
    exit_master = Image.open(exit_path).convert('RGBA')
    c7_scene = recovered / 'archived-code/build/feedback-c7/register_scenes.py'
    clean_alpha = pure_helpers(c7_scene, {'clean_alpha'}, {'np':np,'Image':Image,'master':exit_master})['clean_alpha']
    header = clean_alpha((470,205,1190,375),(112,24))
    exitword = clean_alpha((535,455,1120,740),(72,32))
    exit_plate_path = recovered / 'selected-masters/feedback-c7-exit-sign.png'
    plate_record = {'path':str(exit_plate_path),'sha256':sha(exit_plate_path.read_bytes()),
                    'kind':'selected-current-c7-HD-material-clean-plate'}
    exit_plate = Image.open(exit_plate_path).convert('RGBA').resize((204,124),Image.Resampling.LANCZOS)
    for key,row in rows.items():
        if 'Canonical shared6px header and8px' not in row['current_authoring_method']:
            continue  # The two later blood-illumination revisions are separate.
        image,material=base(key,best_mother(row));microprint=image.crop(box([9,154,47,4],4))
        image.paste(exit_plate,(28,572));image.paste(microprint,(36,616))
        native=np.asarray(originals[key].convert('RGBA').crop(box([8,146,49,8])))
        mask=np.asarray(c7_ink(Image.fromarray(native),'pale',95))>0
        if not mask.any():mask=np.max(native[:,:,:3],axis=2)>100
        rgb=tuple(map(int,np.median(native[mask][:,:3],axis=0)))
        color=(max(rgb[0],120),max(rgb[1],200),max(rgb[2],215),255)
        for mask,pos in [(header,(18,147)),(exitword,(24,160))]:
            layer=Image.new('RGBA',mask.size,color);layer.putalpha(mask)
            image.alpha_composite(layer,(pos[0]*4,pos[1]*4))
        guides[key]=image;reports[key]={'source_sha256':row['source_sha256'],
            'source_native_sha256':row['current_native_sha256'],'member':row['member'],
            'guide_kind':'current-c7-canonical-selected-transparent-lettering-at-4x',
            'material':material,'mothers':[{'path':str(exit_path),'sha256':exit_expected,
                'kind':'selected-transparent-glyph-only-HD-mother'},plate_record],
            'registration':{'origin':str(c7_scene),'source_crops':[[470,205,1190,375],[535,455,1120,740]],
                'native_sizes':[[28,6],[18,8]],'native_positions':[[18,147],[24,160]],
                'color':list(color),'mask_recipe':'same >115 RGB+alpha, connected components >=40, original bbox -> 4x BOX',
                'middle_microprint':'preserved source-HD context; no invented or enlarged Chinese glyphs'},
            'allowed_native_rectangles':row['allowed_native_rectangles'],
            'verification':'current selected mother and canonical glyph geometry; per-source original palette color recovered',
            'final_artwork_approval':False}

    # Remaining later revisions are source-bound outline registrations too.
    # Treat their materials/occluders separately; especially never turn a blood
    # variant into a clean sibling plaque just to reuse the lettering.
    corrections_path = recovered / 'current-outline-corrections.json'
    corrections = load(corrections_path)
    for number, correction in corrections.items():
        key = correction['source_sha256'][:12]; row = rows[key]
        if key not in selected_keys:
            continue
        if correction['native_sha256'] != row['current_native_sha256'] or correction['font_sha256'] != sha(font_data):
            raise ValueError('Current outline correction binding differs')
        source_hd, material = base(key,None)
        image = guides.get(key,source_hd.copy()); used_mothers=[]
        parts=correction['spec']['parts']; detail={}

        def selected_plate(name, target, crop=None):
            path=recovered/'selected-masters'/name
            donor=Image.open(path).convert('RGBA')
            if crop:donor=donor.crop(crop)
            donor=donor.resize((target[2]*4,target[3]*4),Image.Resampling.LANCZOS)
            plate=source_hd.copy();plate.paste(donor,(target[0]*4,target[1]*4))
            used_mothers.append({'path':str(path),'sha256':sha(path.read_bytes()),
                'kind':'selected-current-HD-material-donor','native_rect':target,'source_crop':list(crop) if crop else None})
            return plate

        def restore_hd(rect):
            image.paste(source_hd.crop(box(rect,4)),(rect[0]*4,rect[1]*4))

        def restore_hd_rows(rect, sample_y):
            strip=source_hd.crop(box([rect[0],sample_y,rect[2],1],4))
            patch=strip.resize((rect[2]*4,rect[3]*4),Image.Resampling.BOX)
            image.paste(patch,(rect[0]*4,rect[1]*4))

        blood_mask=None
        if number=='44':
            restore_hd_rows([108,78,16,46],76)
            detail={'background':'same native revision row76 source-HD illuminated strip; no historical Chinese glyph raster reused'}
        elif number=='78':
            restore_hd([45,62,39,15])
            plate=selected_plate('feedback-e004-caution-material.png',[40,56,78,24],(0,26,2172,698))
            rect=[47,63,36,9];image.paste(plate.crop(box(rect,4)),(rect[0]*4,rect[1]*4))
            detail={'protected_source_HD_rectangles':[[85,62,31,15],[45,73,39,4]]}
        elif number in ('147','180'):
            if number=='147':name,target,clear='feedback-c7-restricted-red.png',[194,129,46,121],[197,134,37,114]
            else:name,target,clear='feedback-c7-keepout-red.png',[141,165,104,41],[144,168,99,32]
            plate=selected_plate(name,target)
            image.paste(plate.crop(box(clear,4)),(clear[0]*4,clear[1]*4))
        elif number in ('163','165'):
            restore_hd([7,143,51,31])
            pixels=np.asarray(source_hd).astype(int);r,g,b=pixels[:,:,:3].transpose(2,0,1)
            if number=='163':
                blood=(r>=g*.88)&(r>30)&(b-r<45)
                plate=selected_plate('feedback-17e7-blood-blank.png',[5,139,56,36])
                master=np.asarray(originals['4f5e8aba7eac']).astype(int)
                reg=np.zeros(master.shape[:2],bool);reg[147:154,9:56]=True;reg[159:172,14:53]=True
                latin=(master[:,:,0]>65)&(master[:,:,1]>115)&(master[:,:,2]>120)&reg
                latin=np.asarray(Image.fromarray(latin.astype('uint8')*255).filter(ImageFilter.MaxFilter(3)))>0
                clean=Image.fromarray(((latin&reg).astype('uint8')*255)).resize(image.size,Image.Resampling.NEAREST)
                clean=np.asarray(clean)>0;clean&=~blood
                image.paste(plate,(0,0),Image.fromarray(clean.astype('uint8')*255))
                detail={'cleaning':'aligned original Latin footprint AND two bands AND NOT own source-HD blood',
                    'blood_formula':correction['blood_formula'],'native_footprint_only_not_glyph_source':True}
            else:
                blood=(r>g*1.12)&(r>b*1.08)
                for rect,sample in [([9,146,47,8],144),([12,159,43,13],172)]:
                    restore_hd_rows(rect,sample)
                detail={'blood_formula':correction['blood_formula'],
                    'protected_source_HD_rectangles':correction['protected_rectangles']}
            blood_mask=blood
        elif number=='187':
            for rect in correction['word_beds']:
                x,y,w,h=rect
                image.paste(source_hd.crop(box([x,y+16,w,h],4)),(x*4,y*4))
            detail={'background':'same original laminate at y+16, registered from captured HD source',
                    'scope':'three colon-bearing labels; other accepted artwork mother retained'}
        else:
            raise ValueError('Unimplemented native outline correction')
        glyphs=[]
        for part in parts:
            rect=part['rect']
            if part.get('exact_draw'):
                exact=part['exact_draw'];face=Image.new('L',tuple(exact['canvas']))
                font=ImageFont.truetype(io.BytesIO(font_data),exact['font_px'])
                ImageDraw.Draw(face).text(tuple(exact['origin']),part['text'],font=font,fill=255)
                layer=Image.new('RGBA',face.size,(*part['color'][:3],0));layer.putalpha(face)
                pos=(rect[0],rect[1])
            else:
                width=part.get('width');width=width if isinstance(width,int) else None
                layer=outline(part['text'],part['native_em'],tuple(part['color']),
                    width=width,rotation=part.get('rotation',0),weight=part.get('weight',0))
                nw,nh=layer.width//4,layer.height//4
                if number=='78':pos=(82-nw,63)
                elif number=='163':pos=(rect[0]+(rect[2]-nw)//2,rect[1]+(rect[3]-nh)//2)
                else:pos=(round(rect[0]+(rect[2]-nw)/2),round(rect[1]+(rect[3]-nh)/2))
            if blood_mask is not None:
                x,y=pos[0]*4,pos[1]*4
                alpha=np.array(layer.getchannel('A'));alpha[blood_mask[y:y+layer.height,x:x+layer.width]]=0
                layer.putalpha(Image.fromarray(alpha))
            image.alpha_composite(layer,(pos[0]*4,pos[1]*4))
            glyphs.append({**part,'actual_native_rect':[*pos,layer.width//4,layer.height//4],
                           'authored_rgba_sha256':sha(layer.tobytes())})
        for rect in detail.get('protected_source_HD_rectangles',[]):
            restore_hd(rect)
        if blood_mask is not None:
            protected=np.zeros(blood_mask.shape,bool);protected[572:696,28:232]=True;protected&=blood_mask
            image.paste(source_hd,(0,0),Image.fromarray(protected.astype('uint8')*255))
        guides[key]=image;reports[key]={'source_sha256':row['source_sha256'],
            'source_native_sha256':row['current_native_sha256'],'member':row['member'],
            'guide_kind':'current-source-bound-outline-and-original-HD-occlusion-at-4x',
            'material':material,'mothers':used_mothers,'font_sha256':sha(font_data),'glyphs':glyphs,
            'registration':str(corrections_path),'registration_code':correction['spec']['code_reference'],
            'details':detail,'allowed_native_rectangles':row['allowed_native_rectangles'],
            'verification':'exact current font parameters; own-source material/stain rules; native whole-file replay separately recorded',
            'final_artwork_approval':False}
        direct_pending.discard(key)

    # Four approved transparent character sprites, with the exact shared
    # cw/ch/gap used by feedback-eight; c7 changed only these UV positions.
    footer_path=recovered/'selected-masters/feedback-ok-back-equal-pairs.png'
    if sha(footer_path.read_bytes())!='ccc9ed1690e0f63a34df9c419985c2c599f78e26bc14075d0b997d5a611af4de':
        raise ValueError('Selected common footer character identity differs')
    footer_master=Image.open(footer_path).convert('RGBA').getchannel('A')
    footer_boxes=[[246,225,487,475],[603,227,844,473],[1329,227,1578,468],[1697,237,1924,474]]
    footer_cases={
        '315a3049ad15':(12,13,[[149,232,30,19],[199,232,44,19]],[(151,235),(215,235)],(197,197,180), 'black'),
        '3b65fbd1f3a8':(12,13,[[149,232,30,19],[199,232,44,19]],[(151,235),(215,235)],(197,197,180), 'black'),
        '0f1afa0bbe82':(16,16,[[17,155,36,20],[80,155,53,20]],[(19,157),(99,157)],(255,255,255), 'transparent'),
        'e8932d921c39':(16,16,[[17,155,36,20],[80,155,53,20]],[(19,157),(99,157)],(255,255,255), 'transparent'),
        '60a58b8a9e2c':(13,14,[[149,228,32,21],[198,228,45,21]],[(151,232),(213,232)],(240,240,240), 'source-y227'),
        'acba74ed5f65':(13,14,[[149,228,32,21],[198,228,45,21]],[(151,232),(213,232)],(240,240,240), 'source-y227'),
    }
    for key,(cw,ch,rects,positions,color,bed)in footer_cases.items():
        if key not in selected_keys:
            continue
        image=guides[key];source_hd,material=base(key,None)
        for rect in rects:
            if bed=='black':image.paste((0,0,0,255),box(rect,4))
            elif bed=='transparent':image.paste((0,0,0,0),box(rect,4))
            else:
                strip=source_hd.crop(box([rect[0],227,rect[2],1],4))
                image.paste(strip.resize((rect[2]*4,rect[3]*4),Image.Resampling.BOX),(rect[0]*4,rect[1]*4))
        chars=[footer_master.crop(tuple(bounds)).resize((cw*4,ch*4),Image.Resampling.BOX)
               .point(lambda value:255 if value>=64 else 0) for bounds in footer_boxes]
        for index,pos in enumerate(positions):
            mask=Image.new('L',((2*cw+1)*4,ch*4));mask.paste(chars[index*2],(0,0));mask.paste(chars[index*2+1],((cw+1)*4,0))
            layer=Image.new('RGBA',mask.size,(*color,0));layer.putalpha(mask)
            image.alpha_composite(layer,(pos[0]*4,pos[1]*4))
        guides[key]=image
        prior=reports[key];reports[key]={**prior,'guide_kind':'current-transparent-authored-four-character-footer-at-4x',
            'mothers':[*prior.get('mothers',[]),{'path':str(footer_path),'sha256':sha(footer_path.read_bytes()),
                'kind':'selected-transparent-glyph-only-HD-mother'}],
            'footer_registration':{'source_boxes':footer_boxes,'native_cell':[cw,ch],'native_gap':1,
                'native_positions':[list(p)for p in positions],'cleared_native_rectangles':rects,
                'color':list(color),'background':bed,'mask_recipe':'selected source alpha -> true 4x area samples -> same >=64 contour threshold',
                'origin':['feedback-eight/help/propose.py:12-23','feedback-c7/register_ui.py:11-20']},
            'verification':'same selected character art, common original grid and current c7 positions; no whole-pair-image placement',
            'final_artwork_approval':False}

    # Save/delete/page controls share the earlier selected thin-serif atlas,
    # NOT the later two-word footer pair. e004 moved each complete alpha sprite
    # to its own controller anchor without choosing a new typeface.
    control_key='0f1afa0bbe82';control_record=best_mother(rows[control_key])
    current_high=mother(control_record)
    control_crops=[[21,178,39,19],[113,178,39,19],[20,206,57,19],[20,229,58,18]]
    control_regions=[[19,178,71,20],[120,178,55,20],[19,207,157,20],[19,229,115,19]]
    anchors=[[90,177,21,21],[175,177,19,21],[179,207,26,19],[142,229,20,19]]
    control_guide=Image.new('RGBA',(1024,1024))
    for crop,rect in zip(control_crops,control_regions):
        glyph=ui['take'](control_key,crop,ui['white'],(235,235,235,209))
        put_hi(control_guide,glyph,rect,16,'left')
    for key in ('0f1afa0bbe82','e8932d921c39'):
        if key not in selected_keys:
            continue
        row=rows[key];image=guides[key]
        baseline_path=recovered/'archived-code/build/feedback-e004/baseline-source'/f'{key}.json'
        before=decode_tim2(apply_artwork(source_data[key],load(baseline_path)))[0].convert('RGBA')
        placements=[]
        for rect,anchor in zip(control_regions,anchors):
            bb=before.crop(box(rect)).getchannel('A').getbbox()
            if not bb:raise ValueError('Current accepted help alpha sprite missing')
            source_rect=[rect[0]+bb[0],rect[1]+bb[1],bb[2]-bb[0],bb[3]-bb[1]]
            pos=(anchor[0]-3-source_rect[2],round(anchor[1]+anchor[3]/2-source_rect[3]/2))
            image.paste((0,0,0,0),box(rect,4))
            image.alpha_composite(control_guide.crop(box(source_rect,4)),(pos[0]*4,pos[1]*4))
            placements.append({'source_crop':control_crops[len(placements)],'source_native_rect':source_rect,
                'target_native_position':list(pos),'anchor':anchor})
        reports[key].update(guide_kind='current-selected-serif-help-and-transparent-footer-at-4x',
            mothers=[*reports[key].get('mothers',[]),control_record],
            control_registration={'origin':['artwork-continuation/import_ui.py:146-155','feedback-e004/register_ui.py'],
                'placements':placements,'font_rule':'same 16px native height, white thin serif, original fit-left; complete alpha sprites translated only'},
            verification='same two genuinely selected authored mothers; all six words restored with current per-controller geometry')

    # The neon monitor keeps its authored glow, with each old accepted line
    # moved independently to the current c7 reading-axis center.
    key='bcb5b0782d76'
    if key in selected_keys:
        row=rows[key];selected=best_mother(row)
        original=originals[key].convert('RGBA')
        baseline_path=recovered/'archived-code/build/feedback-c7/baseline-source'/f'{key}.json'
        before=decode_tim2(apply_artwork(source_data[key],load(baseline_path)))[0].convert('RGBA')
        high=mother(selected).resize((original.width*4,original.height*4),Image.Resampling.LANCZOS)
        image,material=base(key,None);background=original.getpixel((30,30))
        image.paste(background,box([45,46,59,158],4));placements=[]
        for rect,x in zip([[48,83,24,85],[72,49,26,154]],[59,80]):
            part=np.asarray(before.crop(box(rect))).astype(int)
            difference=np.max(np.abs(part[:,:,:3]-np.array(background[:3])),axis=2)>4
            bb=Image.fromarray(difference.astype('uint8')*255).getbbox()
            if not bb:raise ValueError('Current neon source line missing')
            source_rect=[rect[0]+bb[0],rect[1]+bb[1],bb[2]-bb[0],bb[3]-bb[1]]
            pos=(x,round(128-source_rect[3]/2))
            patch=high.crop(box(source_rect,4));image.paste(patch,(pos[0]*4,pos[1]*4))
            placements.append({'source_native_rect':source_rect,'native_position':list(pos)})
        guides[key]=image;reports[key]={'source_sha256':row['source_sha256'],
            'source_native_sha256':row['current_native_sha256'],'member':row['member'],
            'guide_kind':'current-c7-neon-selected-mother-two-line-axis-registration',
            'mothers':[selected],'material':material,'registration':placements,
            'registration_origin':str(recovered/'archived-code/build/feedback-c7/register_ui.py'),
            'allowed_native_rectangles':row['allowed_native_rectangles'],
            'verification':'original authored neon/glow face, two source-bound native bboxes independently recentered; no new font',
            'final_artwork_approval':False}

    # U317 top clean plate was authored directly from the captured HD input in
    # this task. Its letter outlines are exactly the current 17e7 font parameters.
    clean_path = ROOT / 'build/hd-localization-20261107/authoring/U317-HD-clean.png'
    for key, row in rows.items():
        if row['member'] not in ('U317.TM2', 'U319.TM2') and key not in ('4ef12dc04532', 'af91ca0e0985'):
            continue
        image, material = base(key, best_mother(row))
        if clean_path.exists():
            clean = Image.open(clean_path).convert('RGBA').resize(image.size, Image.Resampling.LANCZOS)
            for rect in ([128, 88, 30, 17], [180, 88, 53, 17]):
                image.paste(clean.crop(box(rect, 4)), (rect[0] * 4, rect[1] * 4))
            material = {'kind': 'this-task-HD-source-clean-plate', 'path': str(clean_path), 'sha256': sha(clean_path.read_bytes())}
        for text, rect in [('确定', [131, 91, 24, 11]), ('返回', [201, 91, 26, 11])]:
            layer = outline(text, 11, (205, 199, 184)); nw, nh = layer.width // 4, layer.height // 4
            position = round(rect[0] + (rect[2] - nw) / 2), round(rect[1] + (rect[3] - nh) / 2)
            image.alpha_composite(layer, (position[0] * 4, position[1] * 4))
        for y, alpha, blur in [(139, 205, 0), (159, 205, .6)]:
            for text, x, width in [('确定', 0, 28), ('返回', 52, 49)]:
                image.paste((0, 0, 0, 0), box([x, y, width, 20], 4))
                layer = outline(text, 11, (74, 74, 74)); nw, nh = layer.width // 4, layer.height // 4
                if blur:
                    layer = layer.filter(ImageFilter.GaussianBlur(blur * 4))
                layer.putalpha(layer.getchannel('A').point(lambda value: round(value * alpha / 255)))
                position = 27 - nw if x == 0 else 98 - nw, round(y + 10 - nh / 2)
                image.alpha_composite(layer, (position[0] * 4, position[1] * 4))
        guides[key] = image; reports[key] = {'source_sha256': row['source_sha256'],
            'source_native_sha256': row['current_native_sha256'], 'member': row['member'],
            'guide_kind': 'current-locked-outline-over-HD-source-clean-plate', 'material': material,
            'font': {'path': str(ROOT / 'build/fonts/NotoSansCJKsc-Regular.otf'),
                     'sha256': sha((ROOT / 'build/fonts/NotoSansCJKsc-Regular.otf').read_bytes()), 'native_ppem': 11,
                     'raster': 'same archived 8x outline -> 4x BOX; same native position and state colors'},
            'registration': str(outline_code), 'allowed_native_rectangles': row['allowed_native_rectangles'],
            'verification': 'current exact outline parameters; all 3 states restored, not native glyph enlargement',
            'final_artwork_approval': False}
        direct_pending.discard(key)

    # Known variant registrations inherit the genuine master guide, with their
    # original target coordinates and independently documented color transform.
    for _ in range(3):
        for key in list(direct_pending):
            row = rows[key]; masters = row['family_master_keys']
            if not masters or any(master not in guides for master in masters):
                continue
            image, material = base(key, None); used = []; versioned_mothers=[]
            registrations = row['variant_registration']
            if registrations:
                for registration in registrations:
                    master = registration['source_slot'].split('/')[0]
                    source_slot = next(slot for slot in specs[master]['slots'] if slot['id'] == registration['source_slot'])
                    target = registration['target_rectangle']
                    master_image=guides[master]
                    if row['current_authoring_method'].startswith('Reviewed native UV/color registration'):
                        historical=best_mother(rows[master])
                        if historical:
                            # This variant was registered BEFORE the master's
                            # later revisions. Its current native glyphs still
                            # name that historical selected source, not the
                            # newest master font. Bind the source version.
                            master_image=mother(historical).resize(guides[master].size,Image.Resampling.LANCZOS)
                            versioned_mothers.append({**historical,'role':'version-bound historical variant glyph source; not latest master revision'})
                    patch = master_image.crop(box(source_slot['rect'], 4)).resize((target[2] * 4, target[3] * 4), Image.Resampling.LANCZOS)
                    channels = list(patch.split())
                    for channel in range(3):
                        gain, bias = registration['gain'][channel], registration['bias'][channel]
                        channels[channel] = channels[channel].point([min(255, max(0, round(v * gain + bias))) for v in range(256)])
                    patch = Image.merge('RGBA', channels); image.paste(patch, (target[0] * 4, target[1] * 4)); used.append(master)
            else:
                master = masters[0]
                for rect in row['allowed_native_rectangles']:
                    image.paste(guides[master].crop(box(rect, 4)), (rect[0] * 4, rect[1] * 4))
                used.append(master)
            guides[key] = image; reports[key] = {'source_sha256': row['source_sha256'],
                'source_native_sha256': row['current_native_sha256'], 'member': row['member'],
                'guide_kind': 'documented-family-master-HD-detail-registration', 'material': material,
                'master_keys': sorted(set(used)), 'variant_registration': registrations,
                'mothers':versioned_mothers,
                'allowed_native_rectangles': row['allowed_native_rectangles'],
                'verification': 'real master detail reused; original native geometry/lighting must be independently locked',
                'final_artwork_approval': False}
            direct_pending.discard(key)
    if direct_pending:
        raise ValueError('Missing genuine HD source guide: ' + ','.join(sorted(direct_pending)))
    approved_sample = ROOT / 'build/hd-localization-20261107/samples/U317/HD-guide.png'
    if approved_sample.exists():
        sample_data = approved_sample.read_bytes()
        with Image.open(io.BytesIO(sample_data)) as sample:
            sample.load()
            if sample.mode != 'RGBA' or sample.size != guides['4ef12dc04532'].size:
                raise ValueError('Current HD sample guide dimensions differ')
            guides['4ef12dc04532'] = sample.copy()
        reports['4ef12dc04532'].update(guide_kind='current-HD-source-clean-plate-and-locked-outline-proof-sample',
            masters=[{'path': str(approved_sample), 'sha256': sha(sample_data),
                      'role': 'parent-authored current HD sample; original high-resolution source material'}],
            verification='current HD-source edit plus same locked native outlines; proof sample inspected by main author')
    records = []
    previous = {r['key']: r for r in load(output / 'guide-index.json')['textures']} if args.only else {}
    selected_keys = set(args.only or rows)
    if selected_keys - rows.keys():
        raise ValueError('Unknown requested guide key')
    for key in rows:
        path = output / (key + '.png'); image = guides[key]
        if key not in selected_keys:
            record = previous[key]
            if sha(path.read_bytes()) != record['sha256']:
                raise ValueError('Preserved guide SHA differs')
            records.append(record)
            continue
        image.save(path, compress_level=9)
        with Image.open(path) as reopened:
            reopened.load()
            if reopened.mode != 'RGBA' or reopened.tobytes() != image.tobytes():
                raise ValueError('Guide PNG readback differs')
        flags = {'native_source_sha_checked': True, 'guide_only_not_installable': True,
                 'native_geometry_lock_required': True, 'final_artwork_approved': False,
                 'source_kind': reports[key]['guide_kind']}
        records.append({**reports[key], 'key': key, 'path': str(path), 'width': image.width,
                        'height': image.height, 'png_sha256': sha(path.read_bytes()),
                        'sha256': sha(path.read_bytes()), 'method': reports[key]['guide_kind'],
                        'masters': reports[key].get('masters', reports[key].get('mothers', [])),
                        'verification_flags': flags,
                        'rgba_sha256': sha(image.tobytes()), 'alpha_policy': 'display-normalized 0..255; NOT installable raw PS2 alpha'})
    report = {'format': 'recovered-hd-localization-guides', 'version': 1, 'scale': 4,
        'purpose': 'HD detail guides only; external DDS material and final native low-frequency geometry remain authoritative',
        'outline_plan_sha256': sha(outline_plan_bytes),
        'textures': records, 'summary': {'textures': len(records), 'actual_guides': len(guides),
            'exact_current_hd_rle_sources': len(hd_rows), 'exact_native_replayed_mothers': 5,
            'current_outline_footer_sources': 2, 'final_art_approved': 0}}
    path = output / 'guide-index.json'; path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
    if load(path) != report:
        raise ValueError('Guide index readback differs')
    print(f"HD_GUIDES PASS textures={len(records)} selected_mothers=real current_rle={len(hd_rows)} native_glyph_upscale=none purpose=detail-guides")
    print(path)


if __name__ == '__main__':
    main()
