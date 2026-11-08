#!/usr/bin/env python3
"""Verify real HD lettering, exact native sampling, source identity and installed closure."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

from _bootstrap import ROOT
from build_hd_localization import (canonical_base, explicit_donor_base, load_dds, native_rgba,
                                   read_catalogue, read_native_pair, sha)
from mysticnights.hd_font import tim2_replacement_identity
from mysticnights.hd_image_localization import compose_localized_surface, decode_guide_regions, verify_surface
from mysticnights.hd_palette_variants import recover_palette_variants
from mysticnights.iso9660 import IsoImage, sha256_file
from mysticnights.texture_bundle import MANIFEST, check_rows, check_source, identity
from mysticnights.texture_install import _json
from port_texture_pack import bind_native, inventory
from verify_texture_port import snapshot_profile, tree, verify_discs, write_new


def verify(snapshot_path, baseline_path, package, catalogue_path, profile, output):
    snapshot = _json(snapshot_path.read_bytes()); baseline = _json(baseline_path.read_bytes())
    baseline_profile = baseline['installed']
    verify_discs(snapshot)
    source_folder = Path(snapshot['source'])
    if inventory(source_folder) != snapshot['source_files']:
        raise ValueError('User-supplied original HD pack changed')
    meta = _json((package/MANIFEST).read_bytes()); serial, rows = check_rows(meta)
    if meta.get('source_iso') != snapshot['original']['identity'] or meta.get('localized_iso') != snapshot['localized']['identity']:
        raise ValueError('HD package belongs to another original/localized disc')
    diff = _json((package/'DIFF_FILE.json').read_bytes())
    if meta.get('kind') != 'actual-HD-localization' or meta.get('native_fallback') != []:
        raise ValueError('This package still delegates Chinese text to unpainted native artwork')
    original = IsoImage(snapshot['original']['path']); localized = IsoImage(snapshot['localized']['path'])
    review = _json((ROOT/'assets/graphics-source-review.json').read_bytes())
    bindings = bind_native(original, localized, review)
    sources = {r['source_sha256']:r for r in bindings if r['disposition']=='localized-readable-text'}
    graphic_bytes = (ROOT/f"locales/{meta['locale']}/graphics.json").read_bytes()
    graphics = _json(graphic_bytes); graphics['_source_bytes'] = graphic_bytes
    catalogue, guides = read_catalogue(catalogue_path, graphics)
    if set(guides) != set(sources) or meta['hd_localization_catalogue_sha256'] != sha(catalogue_path.read_bytes()):
        raise ValueError('HD/current-native artwork source closure differs')
    pairs = {key:read_native_pair(original,localized,row['reference']) for key,row in sources.items()}
    captured_names = sorted({variant['captured_dds'] for source in diff['palette_recovery']['sources'].values()
                             for variant in source['variants']})
    recovered = recover_palette_variants(pairs,captured_names)
    if recovered != diff['palette_recovery']:
        raise ValueError('Exact captured full-palette reconstruction changed')
    old_meta = _json((Path(baseline['package'])/MANIFEST).read_bytes())
    old_keep = {r['filename']:r for r in old_meta['textures']
                if r['role'] in ('unchanged-external-material','existing-authored-font')}
    keep = {r['filename']:r for r in rows if r['role'] in ('unchanged-external-material','existing-authored-font')}
    if keep != old_keep:
        raise ValueError('Previously installed HD materials or existing font atlas changed')
    art = [r for r in rows if r['role']=='hd-localized-artwork']
    if len(art)+len(keep) != len(rows):
        raise ValueError('Unknown ownership role in actual HD localization')
    by_source = {}
    for row in art:
        by_source.setdefault(row['original_source_sha256'],[]).append(row)
    if set(by_source) != set(sources):
        raise ValueError('A current Chinese text source has no actual painted HD output')
    canonical_replays = 0; all_readbacks = 0; details = 0; explicit_donors = 0
    for number, (key, source) in enumerate(sources.items(),1):
        original_bytes, modified_bytes = pairs[key]
        if sha(original_bytes)!=key or sha(modified_bytes)!=source['localized_sha256']:
            raise ValueError('Original/current native texture source changed')
        guide_row, recipe = guides[key]; guide = decode_guide_regions(recipe)
        native_delta = _json((ROOT/f"locales/{meta['locale']}/artwork/{key[:12]}.json").read_bytes())
        if (recipe['targets']!=native_delta['targets'] or recipe['native_recipe_sha256']!=sha(
                (ROOT/f"locales/{meta['locale']}/artwork/{key[:12]}.json").read_bytes())):
            raise ValueError('HD Chinese words/style registration no longer binds current native source')
        variants = recovered['sources'][key]['variants']
        profile_state = {'ta0':0,'ta1':128,'aem':False} if original_bytes[34] in (1,0x81) else None
        canonical = tim2_replacement_identity(modified_bytes,clut16_texa=profile_state)
        expected_keys = {v['filename'] for v in variants}|{canonical['filename']}
        actual_keys = {r['filename'] for r in by_source[key]}
        if expected_keys != actual_keys:
            raise ValueError('Captured-palette/canonical HD output key closure differs')
        has_detail = False
        for row in by_source[key]:
            path = package/row['path']; check_source(path,row)
            if row['native_source_sha256']!=sha(modified_bytes) or row['guide_recipe_sha256']!=guide_row['sha256']:
                raise ValueError('Painted HD output source/guide identity differs')
            variant = next((v for v in variants if v['filename']==row['filename']),None)
            if variant:
                palette = recovered['palettes'][variant['palette_hash']]['rgba']
                base = load_dds(source_folder/variant['captured_dds'])
            else:
                from mysticnights.hd_font import _replacement_info
                palette = list(_replacement_info(modified_bytes,profile_state).palette)
                if recipe.get('explicit_hd_donor'):
                    base,background = explicit_donor_base(recipe['explicit_hd_donor'],key,palette,source_folder)
                    explicit_donors+=1
                else:
                    base,background = canonical_base(original_bytes,palette,variants,recovered['palettes'],source_folder)
                if background != row['source_hd']:
                    raise ValueError('Explicit/canonical HD background provenance changed')
            native = native_rgba(modified_bytes,palette)
            if sha(bytes(c for color in palette for c in color))!=row['raw_palette_sha256']:
                raise ValueError('Full native runtime palette bytes differ')
            with Image.open(path) as image:
                image.load()
                readback = verify_surface(image,base,native,recipe['native_rectangles'])
                if readback!=row['readback'] or sha(image.tobytes())!=row['proof']['output_hd_rgba_sha256']:
                    raise ValueError('Published HD RGBA/native sampling readback differs')
                if row['filename']==canonical['filename']:
                    replay,proof = compose_localized_surface(base,guide,native,recipe['native_rectangles'],
                                                            guide_alpha_peak=max(c[3] for c in palette))
                    if replay.tobytes()!=image.tobytes() or proof!=row['proof']:
                        raise ValueError('Same-lettering canonical HD rendering is not reproducible')
                    canonical_replays+=1
            details+=row['proof']['genuine_detail_cells']
            has_detail |= row['proof']['genuine_detail_cells']>0
            all_readbacks+=1
        if not has_detail:
            raise ValueError('Source has no sub-native HD detail: '+key[:12])
        if number%25==0 or number==len(sources):
            print(f'HD_VERIFY sources={number}/{len(sources)} reopened_pngs={all_readbacks}',flush=True)
    for row in keep.values():
        check_source(package/row['path'],row)
    expected = {r['filename']:{k:r['file'][k] for k in ('size','sha256')} for r in rows}
    if tree(package/serial/'replacements')!=expected:
        raise ValueError('Package includes unowned/absent replacement files')
    current = snapshot_profile(profile,serial)
    if current['installed']!=expected:
        raise ValueError('Active Korean-game replacement folder differs from painted HD package')
    if (current['protected']!=baseline_profile['protected'] or current['other_games']!=baseline_profile['other_games']):
        raise ValueError('Emulator settings, BIOS, saves, patches, or another game changed')
    result = {'format':'actual-HD-localization-verification','version':1,'phase':'modified',
              'sources':len(sources),'HD_pngs':len(art),'native_fallback':0,
              'captured_input_DDS':len(captured_names),'captured_output_keys':recovered['summary']['expanded_output_keys'],
              'files':len(rows),'reopened_HD_pngs':all_readbacks,'canonical_replays':canonical_replays,
              'explicit_other_version_donors':explicit_donors,'genuine_detail_cells':details,
              'unchanged_material_and_font_files':len(keep),'original_DDS':len(snapshot['source_files']),
              'native_sample_grid':'exact','protected_HD_pixels':'exact','originals':'unchanged','profile':'unchanged',
              'gameplay_observed':False,'installed':current,'package_manifest':identity(package/MANIFEST)}
    write_new(output,result)
    print(f'MODIFIED PASS sources={len(sources)} HD_pngs={len(art)} native_fallback=0 native_grid=exact '
          f'protected_HD=exact files={len(rows)} originals=unchanged profile=unchanged')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('snapshot','baseline','package','catalogue','profile','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    verify(args.snapshot,args.baseline,args.package,args.catalogue,args.profile,args.output)


if __name__=='__main__':
    main()
