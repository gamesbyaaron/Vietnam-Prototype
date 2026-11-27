"""Shared helpers for the Masher-3D art pipeline: colour grade, palette, quantize."""
import json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(os.path.dirname(HERE), 'art')

def grade(im):
    """House look: slightly warm, slightly faded, like 1960s colour film."""
    a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255
    rgb = a[:, :, :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    rgb = lum[:, :, None] + (rgb - lum[:, :, None]) * 0.86          # a touch less saturated
    rgb = rgb * np.array([1.04, 1.0, 0.9], np.float32)                 # warm
    rgb = 0.012 + rgb * 0.985                                          # faint lift in the blacks
    a[:, :, :3] = np.clip(rgb, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8), 'RGBA')

def hard_alpha(im, thresh=110):
    a = np.asarray(im.convert('RGBA')).copy()
    on = a[:, :, 3] >= thresh
    a[:, :, 3] = np.where(on, 255, 0)
    a[~on, :3] = 0
    return Image.fromarray(a, 'RGBA')

def build_palette(images, colors=255, extra=()):
    """Median-cut palette over the opaque pixels of every image (plus `extra` RGB colours)."""
    px = []
    for im in images:
        a = np.asarray(im.convert('RGBA'))
        op = a[a[:, :, 3] > 0][:, :3]
        if len(op) > 40000: op = op[np.random.default_rng(0).choice(len(op), 40000, replace=False)]
        px.append(op)
    for c in extra: px.append(np.array([c] * 400, np.uint8))
    allpx = np.concatenate(px)
    side = int(np.ceil(np.sqrt(len(allpx))))
    pad = np.zeros((side * side, 3), np.uint8); pad[:len(allpx)] = allpx; pad[len(allpx):] = allpx[0]
    q = Image.fromarray(pad.reshape(side, side, 3), 'RGB').quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette()[:colors * 3]
    return [pal[i:i + 3] for i in range(0, len(pal), 3)]

def palette_image(pal):
    p = Image.new('P', (1, 1)); flat = [v for c in pal for v in c]
    p.putpalette(flat + [0] * (768 - len(flat)))
    return p

def quantize(im, pal, dither=True):
    """Snap every opaque pixel to the palette; keep 1-bit transparency. Returns RGBA."""
    im = hard_alpha(im)
    rgb = im.convert('RGB')
    q = rgb.quantize(palette=palette_image(pal), dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    out = q.convert('RGB').convert('RGBA')
    out.putalpha(im.getchannel('A'))
    return out

def load_manifest():
    return json.load(open(os.path.join(ART, 'manifest.json')))
