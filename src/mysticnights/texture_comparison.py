"""Faithful, same-coordinate review plates, not an artwork editing pipeline."""
from __future__ import annotations

from PIL import Image, ImageDraw


def display_pixels(raw, *, cell=16):
    """Apply the same explicit PS2 alpha preview and checker to either input.

    The source RGB bytes are untouched. Display alpha is min(2*raw_alpha,255).
    This is an offline common-background preview, not a GS screenshot.
    """
    if raw.mode != 'RGBA' or type(cell) is not int or cell<1:
        raise ValueError('RGBA input and positive integer checker cell required')
    r, g, b, a = raw.split()
    adjusted = Image.merge('RGBA', (r, g, b, a.point([min(i * 2, 255) for i in range(256)])))
    w, h = raw.size
    dark = b'\x1a\x1a\x1a\xff' * cell
    light = b'\x24\x24\x24\xff' * cell
    blocks = (w + cell - 1) // cell
    even_row = b''.join(light if bx % 2 else dark for bx in range(blocks))[:w * 4]
    odd_row = b''.join(dark if bx % 2 else light for bx in range(blocks))[:w * 4]
    background = Image.frombytes('RGBA', (w, h), b''.join(odd_row if (y // cell) % 2 else even_row for y in range(h)))
    background.alpha_composite(adjusted)
    return background.convert('RGB')


def same_size(native,hd,*,scale=4):
    if (native.mode!='RGBA' or hd.mode!='RGBA' or type(scale) is not int or scale!=4
            or hd.size!=(native.width*scale,native.height*scale)):
        raise ValueError('Inputs must be RGBA on exactly the same 4x UV canvas')
    # Never resample HD, fit ink, center words, or independently resize panels.
    left=native.resize(hd.size,Image.Resampling.NEAREST)
    return display_pixels(left),display_pixels(hd)


def pair_plate(left,right,*,font,title,left_label,right_label,detail='',padding=16,header=112):
    if left.mode!='RGB' or right.mode!='RGB' or left.size!=right.size:
        raise ValueError('Review panels must have identical dimensions and RGB mode')
    if type(padding) is not int or padding<1 or type(header) is not int or header<40:
        raise ValueError('Review margins must not overlap source panels')
    w,h=left.size
    result=Image.new('RGB',(w*2+padding*3,h+header+padding),(20,21,24))
    lbox=(padding,header,w,h);rbox=(w+padding*2,header,w,h)
    # All annotation is clipped to its own header, never painted on game pixels.
    heading=Image.new('RGB',(result.width,header),(20,21,24));draw=ImageDraw.Draw(heading)
    def caption(text,max_width):
        text=' '.join(str(text).splitlines())
        while text and draw.textlength(text,font=font)>max_width:
            text=text[:-1]
        return text
    draw.text((padding,4),caption(title,result.width-padding*2),font=font,fill=(245,245,246))
    draw.text((padding,38),caption(left_label,w),font=font,fill=(220,220,225))
    draw.text((rbox[0],38),caption(right_label,w),font=font,fill=(220,220,225))
    if detail:draw.text((padding,72),caption(detail,result.width-padding*2),font=font,fill=(160,166,176))
    result.paste(heading,(0,0))
    result.paste(left,lbox[:2]);result.paste(right,rbox[:2])
    verify_pair(result,left,right,lbox,rbox)
    return result,{'left':list(lbox),'right':list(rbox),'same_size':True,
                   'native_resampling':'NEAREST x4','HD_resampling':'none',
                   'word_alignment':'none','source_coordinates':'unchanged'}


def verify_pair(plate,left,right,lbox,rbox):
    if lbox[2:]!=rbox[2:] or tuple(lbox[2:])!=left.size or left.size!=right.size:
        raise ValueError('Comparison panel geometry differs')
    for source,box in ((left,lbox),(right,rbox)):
        x,y,w,h=box
        if x<0 or y<0 or x+w>plate.width or y+h>plate.height:
            raise ValueError('Comparison panel escaped plate bounds')
        if plate.crop((x,y,x+w,y+h)).tobytes()!=source.tobytes():
            raise ValueError('Comparison changed source display pixels')
    return True


def crop_identically(left,right,rect,*,scale=4,padding=4):
    if left.size!=right.size or len(rect)!=4 or any(type(v) is not int for v in rect):
        raise ValueError('Same-size canvases and an integer native UV rectangle required')
    x,y,w,h=rect
    if x<0 or y<0 or w<1 or h<1 or (x+w)*scale>left.width or (y+h)*scale>left.height:
        raise ValueError('Native UV rectangle outside the source atlas')
    box=(max(0,(x-padding)*scale),max(0,(y-padding)*scale),
         min(left.width,(x+w+padding)*scale),min(left.height,(y+h+padding)*scale))
    return left.crop(box),right.crop(box),list(box)
