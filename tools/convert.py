#!/usr/bin/env python3
"""Convert any image (AI-generated, an artist's file, a photo of a clay model) into
game-ready art that matches everything else: background removed, trimmed, fitted,
colour graded and snapped to the game's palette.

  python3 tools/convert.py my_medkit.png pickup_health          # replaces art/pickup_health.png
  python3 tools/convert.py soldier_front.png enemy --frame idle 0  # one cell of the soldier sheet
  python3 tools/convert.py bark.jpg wall_trunk0 --wall             # a wall texture (no background removal)

Without an alpha channel, the background is taken from the image corners and
removed (flood fill with --tolerance). Output size is the size of the art it replaces."""
import argparse, os
import numpy as np
from PIL import Image, ImageDraw
from artlib import ART, grade, quantize, hard_alpha, load_manifest

def remove_background(im, tol):
    im = im.convert('RGBA')
    a = np.asarray(im)
    if a[:, :, 3].min() < 250:                    # already has transparency
        return im
    rgb = im.convert('RGB'); mask = Image.new('L', im.size, 0)
    for corner in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        tmp = rgb.copy(); ImageDraw.floodfill(tmp, corner, (255, 0, 255), thresh=tol)
        m = np.all(np.asarray(tmp) == (255, 0, 255), axis=2)
        mask = Image.fromarray(np.maximum(np.asarray(mask), m.astype(np.uint8) * 255))
    out = np.asarray(im).copy(); out[:, :, 3] = np.where(np.asarray(mask) > 0, 0, 255)
    return Image.fromarray(out, 'RGBA')

def fit(im, w, h):
    """Trim to content, scale to fit, stand it on the bottom edge, centred."""
    bb = im.getbbox() or (0, 0, im.width, im.height)
    im = im.crop(bb)
    s = min(w / im.width, h / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.paste(im, ((w - im.width) // 2, h - im.height), im)
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('target', help='art file name without .png, e.g. pickup_ammo, wall_log, enemy')
    ap.add_argument('--frame', nargs=2, metavar=('POSE', 'ROTATION'), help='soldier sheet cell, e.g. idle 0 (rotation 0-7, 0 = facing you)')
    ap.add_argument('--wall', action='store_true', help='opaque texture: no background removal, just resize')
    ap.add_argument('--tolerance', type=int, default=40)
    ap.add_argument('--no-grade', action='store_true')
    a = ap.parse_args()
    man = load_manifest(); pal = man['palette']
    dst = os.path.join(ART, a.target + '.png')
    if not os.path.exists(dst): raise SystemExit(f'unknown target {a.target}: no art/{a.target}.png to replace')
    cur = Image.open(dst).convert('RGBA')
    src = Image.open(a.src)
    if a.wall:
        im = src.convert('RGBA').resize(cur.size, Image.LANCZOS)
    else:
        im = remove_background(src, a.tolerance)
        if a.frame:
            F = man['sprites']['enemy']['frame']
            pose, rot = a.frame[0], int(a.frame[1])
            row = man['sprites']['enemy']['deathRow'] if pose.startswith('death') else man['sprites']['enemy']['rows'][pose]
            col = int(pose[5:]) - 1 if pose.startswith('death') else rot
            cell = quantize(grade(fit(im, F, F)) if not a.no_grade else fit(im, F, F), pal)
            cur.paste(Image.new('RGBA', (F, F), (0, 0, 0, 0)), (col * F, row * F)); cur.paste(cell, (col * F, row * F))
            cur.save(dst); print('updated', dst, 'cell', pose, rot); return
        im = fit(im, *cur.size) if not a.target.startswith('weapon') else im.resize(cur.size, Image.LANCZOS)
    if not a.no_grade: im = grade(im)
    quantize(hard_alpha(im), pal).save(dst)
    print('wrote', dst)

if __name__ == '__main__':
    main()
