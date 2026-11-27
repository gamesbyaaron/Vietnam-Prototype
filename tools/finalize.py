#!/usr/bin/env python3
"""Turn everything in tools/_build/raw/ into game-ready art in art/:
colour grade -> downsample -> one shared 255-colour palette -> sprite sheets -> art/manifest.json.

Scale: 128 pixels per map tile for walls and world sprites."""
import json, os
import numpy as np
from PIL import Image
from artlib import ART, grade, build_palette, quantize, hard_alpha

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '_build', 'raw')
PPT = 128                                   # pixels per tile
FOG = (10, 24, 13)
WEAPON_SHADE = 0.5                          # the first-person gun is darker than the studio render                          # keep in sync with CONFIG.fogColor in index.html

WALLS = {   # map char -> texture(s), height in tiles
    'foliage': (['wall_foliage0', 'wall_foliage1', 'wall_foliage2', 'wall_foliage3'], 1.5),
    'trunk': (['wall_trunk0', 'wall_trunk1'], 2.4),
    'sandbag': (['wall_sandbag'], 1.0),
    'log': (['wall_log'], 1.0),
    'door': (['wall_door'], 1.0),
}
DECO = {    # name -> (raw file, anchor, top height for hanging things)
    'fern0': ('deco_fern0', 'floor'), 'fern1': ('deco_fern1', 'floor'),
    'broadleaf0': ('deco_broadleaf0', 'floor'), 'broadleaf1': ('deco_broadleaf1', 'floor'),
    'tuft0': ('deco_tuft0', 'floor'), 'tuft1': ('deco_tuft1', 'floor'),
    'vine0': ('deco_vine0', 'ceiling'), 'vine1': ('deco_vine1', 'ceiling'),
    'bamboo': ('deco_bamboo', 'floor'),
    'brush0': ('deco_brush0', 'floor'), 'brush1': ('deco_brush1', 'floor'), 'brush2': ('deco_brush2', 'floor'),
}
ENEMY_ROWS = ['idle', 'walk1', 'walk2', 'walk3', 'walk4', 'aim', 'fire', 'pain']
DEATHS = ['death1', 'death2', 'death3', 'death4']

def raw(n): return Image.open(os.path.join(RAW, n + '.png')).convert('RGBA')
def down(im, w, h): return hard_alpha(im.resize((w, h), Image.LANCZOS))

def main():
    os.makedirs(ART, exist_ok=True)
    work = {}                               # out filename -> graded, sized RGBA (before palette)
    man = {'ppt': PPT, 'walls': {}, 'deco': {}, 'sprites': {}}
    for key, (names, h) in WALLS.items():
        man['walls'][key] = {'files': [n + '.png' for n in names], 'height': h}
        for n in names: work[n + '.png'] = grade(raw(n))
    for key, (n, anchor) in DECO.items():
        im = grade(raw(n)); work[n + '.png'] = im
        man['deco'][key] = {'file': n + '.png', 'w': im.width / PPT, 'h': im.height / PPT, 'anchor': anchor}
    # soldier: 8 rotations x 8 poses, plus one row of 4 death frames
    F = 128
    sheet = Image.new('RGBA', (F * 8, F * (len(ENEMY_ROWS) + 1)), (0, 0, 0, 0))
    for r, pose in enumerate(ENEMY_ROWS):
        for k in range(8): sheet.paste(down(raw(f'enemy_{pose}_{k}'), F, F), (k * F, r * F))
    for i, d in enumerate(DEATHS): sheet.paste(down(raw(f'enemy_{d}'), F, F), (i * F, len(ENEMY_ROWS) * F))
    work['enemy.png'] = grade(sheet)
    man['sprites']['enemy'] = {'file': 'enemy.png', 'frame': F, 'rows': {p: i for i, p in enumerate(ENEMY_ROWS)},
                               'deathRow': len(ENEMY_ROWS), 'deathFrames': len(DEATHS), 'w': 1.04, 'h': 1.04}
    for name, src, px, world in [('health', 'pickup_health', 48, 0.33), ('ammo', 'pickup_ammo', 48, 0.33), ('hatch', 'prop_hatch', 112, 0.87)]:
        work[src + '.png'] = grade(down(raw(src), px, px))
        man['sprites'][name] = {'file': src + '.png', 'w': world, 'h': world}
    for n in ['weapon_idle', 'weapon_fire']:
        im = raw(n).resize((480, 270), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32); a[:, :, :3] *= WEAPON_SHADE   # held in the jungle's shade
        work[n + '.png'] = grade(hard_alpha(Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA'), 100))
    man['weapon'] = {'idle': 'weapon_idle.png', 'fire': 'weapon_fire.png'}

    pal = build_palette(list(work.values()), 255, extra=[FOG, (6, 14, 8), (56, 38, 24), (255, 220, 120), (200, 20, 20)])
    man['palette'] = pal
    for fn, im in work.items():
        quantize(im, pal, dither=False).save(os.path.join(ART, fn), optimize=True)
    json.dump(man, open(os.path.join(ART, 'manifest.json'), 'w'), indent=1)
    print(f'{len(work)} images + manifest.json written to {ART} ({len(pal)} colours)')

if __name__ == '__main__':
    main()
