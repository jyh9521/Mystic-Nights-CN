"""Localize real HD surfaces with the existing artwork's exact native geometry.

HD detail comes from the *same selected high-resolution lettering masters* or
their original outline recipes, never from an enlarged native image. A bounded
area-sampling projection locks every edited 4x cell to the current localized
TIM2's raw RGBA value. This preserves its words, placement, color and coverage
at the game's original sampling grid while retaining genuine subpixel detail.
Pixels outside the declared text regions remain the supplied HD DDS pixels.
"""
from __future__ import annotations

import hashlib
from typing import Sequence


class HdImageLocalizationError(ValueError):
    """The source, guide, native grid or protected HD region disagrees."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _require_numpy():
    try:
        import numpy as np
    except ImportError as exc:
        raise HdImageLocalizationError('optional HD build requires requirements-hd.txt (numpy)') from exc
    return np


class RegionMask:
    """Lightweight pure-Python 2D boolean mask with optional NumPy interop."""
    def __init__(self, shape: tuple[int, ...], cells: bytes):
        self.shape = tuple(shape)
        self._cells = cells

    def sum(self) -> int:
        return sum(self._cells)

    def any(self) -> bool:
        return any(self._cells)

    def reshape(self, *dims):
        if len(dims) == 1 and isinstance(dims[0], (tuple, list)):
            dims = tuple(dims[0])
        if dims == (-1,):
            return RegionMask((len(self._cells),), self._cells)
        raise ValueError('Unsupported RegionMask reshape')

    def __invert__(self):
        return RegionMask(self.shape, bytes(1 - v for v in self._cells))

    def __and__(self, other):
        if not isinstance(other, RegionMask) or self.shape != other.shape:
            raise ValueError('Mismatched RegionMask shapes')
        return RegionMask(self.shape, bytes(a & b for a, b in zip(self._cells, other._cells)))

    def __or__(self, other):
        if not isinstance(other, RegionMask) or self.shape != other.shape:
            raise ValueError('Mismatched RegionMask shapes')
        return RegionMask(self.shape, bytes(a | b for a, b in zip(self._cells, other._cells)))

    def __len__(self) -> int:
        return self.shape[0]

    def __iter__(self):
        if len(self.shape) == 2:
            height, width = self.shape
            for y in range(height):
                start = y * width
                yield [bool(v) for v in self._cells[start:start + width]]
        else:
            for v in self._cells:
                yield bool(v)

    def __array__(self, dtype=None):
        np = _require_numpy()
        arr = np.frombuffer(self._cells, dtype=np.bool_).reshape(self.shape)
        return arr.astype(dtype) if dtype is not None else arr


def region_mask(size: tuple[int, int], rectangles: Sequence[Sequence[int]]) -> RegionMask:
    width, height = size
    if (type(width) is not int or type(height) is not int or min(width, height) < 1
            or not isinstance(rectangles, (tuple, list)) or not rectangles):
        raise HdImageLocalizationError('Native dimensions and nonempty rectangles required')
    cells = bytearray(width * height)
    for value in rectangles:
        if (not isinstance(value, (tuple, list)) or len(value) != 4
                or any(type(v) is not int for v in value)):
            raise HdImageLocalizationError('Text region requires four integer coordinates')
        x, y, w, h = value
        if x < 0 or y < 0 or w < 1 or h < 1 or x+w > width or y+h > height:
            raise HdImageLocalizationError('Text region outside native artwork')
        row_fill = b'\x01' * w
        for row in range(y, y + h):
            start = row * width + x
            cells[start:start + w] = row_fill
    return RegionMask((height, width), bytes(cells))


def _blocks(pixels, scale):
    height, width, channels = pixels.shape
    return (pixels.reshape(height//scale, scale, width//scale, scale, channels)
            .transpose(0, 2, 4, 1, 3).reshape(-1, channels, scale*scale))


def _pixels(blocks, width, height, scale):
    return (blocks.reshape(height, width, 4, scale, scale).transpose(0, 3, 1, 4, 2)
            .reshape(height*scale, width*scale, 4))


def _project_bytes(detail, target):
    """Nearest bounded samples whose integer sum is exactly target*16.

    Scalar-channel projection onto [0,255]^16 intersected with one sum plane.
    Stable largest-remainder quantization preserves the exact integer sum.
    """
    np = _require_numpy()
    count, samples = detail.shape
    desired = target.astype(np.int32) * samples
    values = detail.astype(np.float64)
    if not np.isfinite(values).all():
        raise HdImageLocalizationError('Non-finite HD detail samples')
    lo = -values.max(axis=1, keepdims=True)-1.0
    hi = 256.0-values.min(axis=1, keepdims=True)
    for _ in range(22):
        mid = (lo+hi)*0.5
        sums = np.clip(values+mid, 0, 255).sum(axis=1)
        below = sums < desired
        lo = np.where(below[:, None], mid, lo)
        hi = np.where(below[:, None], hi, mid)
    fitted = np.clip(values+(lo+hi)*0.5, 0, 255)
    result = np.floor(fitted).astype(np.int16)
    remainder = desired-result.sum(axis=1)
    if np.any(remainder < 0) or np.any(remainder > samples):
        raise HdImageLocalizationError('Bounded projection rounding exceeded one sample quantum')
    order = np.argsort(-(fitted-result), axis=1, kind='stable')
    increment = np.arange(samples)[None, :] < remainder[:, None]
    rows = np.arange(count)[:, None]
    result[rows, order] += increment.astype(np.int16)
    if np.any(result < 0) or np.any(result > 255) or np.any(result.sum(axis=1) != desired):
        raise HdImageLocalizationError('Native sample-grid projection did not close exactly')
    return result.astype(np.uint8)


def sample_native(image, scale=4):
    """Return exact integer BOX averages; reject fractional means if requested by caller."""
    np = _require_numpy()
    from PIL import Image
    if type(scale) is not int or scale != 4 or image.mode != 'RGBA':
        raise HdImageLocalizationError('RGBA and scale=4 required')
    if image.width % scale or image.height % scale:
        raise HdImageLocalizationError('HD dimensions do not cover a complete native grid')
    blocks = _blocks(np.asarray(image), scale).astype(np.uint16)
    means = (blocks.sum(axis=2)+scale*scale//2)//(scale*scale)
    return Image.fromarray(means.reshape(image.height//scale, image.width//scale, 4).astype('uint8'))


def compose_localized_surface(base_hd, guide_display, native_raw, rectangles, *,
                              scale=4, guide_alpha_peak=128, detail_confidence=True):
    """Return a real HD localized RGBA surface and independent structural proof.

    ``base_hd`` is raw decoded DDS RGBA. ``guide_display`` is the selected
    master/outline guide, with display-normalized alpha; ``native_raw`` uses
    the recovered complete runtime palette. No old Latin detail is injected
    into the new text beds. The guide supplies all edited-region detail.
    """
    np = _require_numpy()
    from PIL import Image
    if (type(scale) is not int or scale != 4 or type(guide_alpha_peak) is not int
            or not 0 <= guide_alpha_peak <= 255 or type(detail_confidence) is not bool):
        raise HdImageLocalizationError('Invalid HD scale/guide alpha/detail policy')
    if any(image.mode != 'RGBA' for image in (base_hd, guide_display, native_raw)):
        raise HdImageLocalizationError('Raw HD, guide and native reference must all be RGBA')
    width, height = native_raw.size
    if base_hd.size != (width*scale, height*scale) or guide_display.size != base_hd.size:
        raise HdImageLocalizationError('HD/master/native geometry does not agree')
    mask = np.asarray(region_mask(native_raw.size, rectangles), dtype=bool).reshape(-1)
    base = np.asarray(base_hd); native = np.asarray(native_raw).reshape(-1, 4)
    guide = np.asarray(guide_display).copy()
    guide[:, :, 3] = ((guide[:, :, 3].astype(np.uint16)*guide_alpha_peak+127)//255).astype('uint8')
    guide_blocks = _blocks(guide, scale)[mask].astype(np.float64)
    target = native[mask]
    # A later native correction (e.g. removing a comma or restoring blood)
    # must not reintroduce older master ink merely as subpixel detail.
    # Limit incompatible detail; the native reference always governs means.
    if detail_confidence:
        means = guide_blocks.mean(axis=2)
        rgb_distance = np.abs(means[:, :3]-target[:, :3]).mean(axis=1)
        alpha_distance = np.abs(means[:, 3]-target[:, 3])
        rgb_confidence = 1.0/(1.0+(rgb_distance/48.0)**4)
        alpha_confidence = 1.0/(1.0+(alpha_distance/48.0)**4)
        confidence = np.column_stack((rgb_confidence, rgb_confidence, rgb_confidence, alpha_confidence))
        guide_blocks = means[:, :, None] + (guide_blocks-means[:, :, None])*confidence[:, :, None]
    projected = _project_bytes(guide_blocks.reshape(-1, scale*scale), target.reshape(-1))
    projected = projected.reshape(-1, 4, scale*scale)
    output_blocks = _blocks(base, scale).copy()
    output_blocks[mask] = projected
    output = Image.fromarray(_pixels(output_blocks, width, height, scale))
    sums = output_blocks[mask].astype(np.uint16).sum(axis=2)
    if np.any(sums != target.astype(np.uint16)*scale*scale):
        raise HdImageLocalizationError('Final native glyph/material sample means changed')
    if not np.array_equal(output_blocks[~mask], _blocks(base, scale)[~mask]):
        raise HdImageLocalizationError('Protected HD source pixels changed')
    varied = np.any(projected.max(axis=2) != projected.min(axis=2), axis=1)
    return output, {'scale': scale, 'native_grid': 'exact integer RGBA area means in every edited cell',
                    'protected_hd': 'byte-identical to input HD source outside text regions',
                    'edited_native_cells': int(mask.sum()), 'genuine_detail_cells': int(varied.sum()),
                    'guide_display_rgba_sha256': _sha(guide_display.tobytes()),
                    'base_hd_rgba_sha256': _sha(base_hd.tobytes()),
                    'native_reference_rgba_sha256': _sha(native_raw.tobytes()),
                    'output_hd_rgba_sha256': _sha(output.tobytes()),
                    'edited_native_rgba_sha256': _sha(target.tobytes()),
                    'guide_alpha_peak': guide_alpha_peak, 'detail_confidence': detail_confidence}


def verify_surface(output, base_hd, native_raw, rectangles, *, scale=4):
    np = _require_numpy()
    if (output.mode != 'RGBA' or output.size != base_hd.size
            or output.size != (native_raw.width*scale, native_raw.height*scale)):
        raise HdImageLocalizationError('Published HD surface dimensions/mode changed')
    mask = np.asarray(region_mask(native_raw.size, rectangles), dtype=bool).reshape(-1)
    blocks = _blocks(np.asarray(output), scale)
    reference = np.asarray(native_raw).reshape(-1, 4)[mask].astype(np.uint16)*scale*scale
    if np.any(blocks[mask].astype(np.uint16).sum(axis=2) != reference):
        raise HdImageLocalizationError('Published Chinese artwork differs on the native sample grid')
    if not np.array_equal(blocks[~mask], _blocks(np.asarray(base_hd), scale)[~mask]):
        raise HdImageLocalizationError('Published surface changed protected HD pixels')
    return {'native_cells': int(mask.sum()), 'native_grid': 'exact', 'protected_hd': 'exact'}


def disjoint_rectangles(size, rectangles):
    """Canonical nonoverlapping native rectangles covering the exact union."""
    mask = region_mask(size, rectangles); active = {}; finished = []
    for y, row in enumerate(mask):
        keys = set(); x = 0; width = len(row)
        while x < width:
            if row[x]:
                end = x + 1
                while end < width and row[end]:
                    end += 1
                keys.add((x, end - x))
                x = end
            else:
                x += 1
        for key in list(active):
            if key not in keys:
                finished.append(active.pop(key))
        for x, w in sorted(keys):
            if (x, w) in active:
                active[(x, w)][3] += 1
            else:
                active[(x, w)] = [x, y, w, 1]
    finished.extend(active.values())
    return sorted(finished, key=lambda r: (r[1], r[0], r[3], r[2]))


def encode_guide_regions(guide, rectangles):
    """Freeze only edited master regions, never the complete proprietary atlas."""
    from itertools import groupby
    if guide.mode != 'RGBA' or guide.width % 4 or guide.height % 4:
        raise HdImageLocalizationError('Guide must cover a complete 4x RGBA native grid')
    native_size = (guide.width//4, guide.height//4)
    regions = []
    for x, y, w, h in disjoint_rectangles(native_size, rectangles):
        crop = guide.crop((x*4, y*4, (x+w)*4, (y+h)*4))
        runs = [[sum(1 for _ in values), list(color)] for color, values in groupby(crop.get_flattened_data())]
        regions.append({'rect': [x*4, y*4, w*4, h*4], 'rgba_sha256': _sha(crop.tobytes()), 'pixels_rle': runs})
    return regions


def decode_guide_regions(recipe):
    from PIL import Image
    width, height = recipe.get('width'), recipe.get('height')
    if (recipe.get('format') != 'hd-localized-artwork-guide' or recipe.get('version') != 1
            or type(recipe.get('version')) is not int or recipe.get('scale') != 4
            or type(recipe.get('scale')) is not int
            or any(type(v) is not int or v < 4 or v > 16384 or v % 4 for v in (width, height))):
        raise HdImageLocalizationError('Unknown HD guide region recipe/layout')
    rectangles = recipe.get('native_rectangles')
    expected = [[v*4 for v in rect] for rect in disjoint_rectangles((width//4, height//4), rectangles)]
    regions = recipe.get('regions')
    if not isinstance(regions, list) or [r.get('rect') for r in regions] != expected:
        raise HdImageLocalizationError('HD guide regions differ from the exact native edit union')
    image = Image.new('RGBA', (width, height))
    for row in regions:
        x, y, w, h = row['rect']; raw = bytearray(); count = 0; limit = w*h
        if not isinstance(row.get('pixels_rle'), list) or not row['pixels_rle']:
            raise HdImageLocalizationError('HD guide region RLE missing')
        for run in row['pixels_rle']:
            if (not isinstance(run, list) or len(run) != 2 or type(run[0]) is not int or run[0] < 1
                    or count+run[0] > limit or not isinstance(run[1], list) or len(run[1]) != 4
                    or any(type(c) is not int or not 0 <= c <= 255 for c in run[1])):
                raise HdImageLocalizationError('HD guide RLE run exceeds bounds/profile')
            raw.extend(bytes(run[1])*run[0]); count += run[0]
        if count != limit or _sha(bytes(raw)) != row.get('rgba_sha256'):
            raise HdImageLocalizationError('HD guide RLE does not close to its bound pixels')
        image.paste(Image.frombytes('RGBA', (w, h), bytes(raw)), (x, y))
    return image
