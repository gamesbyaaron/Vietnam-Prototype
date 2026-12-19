#!/usr/bin/env python3
"""Art for the art-style test map (artstyle/): chunky daylight retro, Doom sprites + Quake rock.

Needs: tools/_src/ (fetch_sources.py for tools/sources.json AND tools/artstyle/sources.json)
       tools/_build/raw/ (render_models.js: soldier, M16, pickups)
Writes: artstyle/art/*.png + artstyle/art/manifest.json

World scale: metres. Textures are low resolution on purpose (16-32 px per metre),
sprites are drawn big and shrunk so they keep crisp pixel edges."""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import build_textures as bt                      # leaf cut-outs + compositing helpers
from artlib import build_palette, quantize, hard_alpha

SRC = os.path.join(TOOLS, '_src')
RAW = os.path.join(TOOLS, '_build', 'raw')
OUT = os.path.join(os.path.dirname(TOOLS), 'artstyle', 'art')
SPRITE_PPM = 20                                   # sprite pixels per metre
rnd = random.Random(1966)

# ---------------------------------------------------------------- layout shared with the engine
ARENA = 20.0                                      # playable square is -20..20 (m); north is -z
TRAIL = [(1.5, 21), (2.5, 14), (0.5, 8), (-3, 4), (-8, 2.5), (-13, 1.5), (-17, 1)]   # red-earth trail (x, z)
POOL = (4.0, -14.5, 3.2)                          # x, z, radius
BANYAN = (-3.0, -5.0)
# Ia Drang (LZ X-Ray) map: a 25 x 55 m lane, the enemy spawn draw to the north, Huey at the south end
IADRANG = {'lane': [-9.0, 9.0, -45.0, 30.0],          # x0, x1, north edge z, south edge z: 18 m wide, 75 m long
           'heli': [-2.8, 18.0], 'start': [0.0, 11.5],          # Huey turned side-on (nose west), so you can walk round it
           # a narrow trampled path through the forest, from the clearing's north edge to the central spawn
           'path': [(0.0, 0.0), (1.5, -8.0), (-1.5, -18.0), (1.0, -28.0), (-0.5, -36.0), (0.0, -44.0)],
           # the open clearing around the Huey and the start: an oval across the whole lane width,
           # from behind the Huey to about 14 m in front of the start
           'clearing': {'cx': 0.0, 'cz': 14.5, 'rx': 16.0, 'rz': 15.5}}

# ---------------------------------------------------------------- colour helpers
def to_np(im): return np.asarray(im.convert('RGBA')).astype(np.float32) / 255
def to_im(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')

def punch(a, sat=1.35, contrast=1.15, gain=1.0, tint=(1, 1, 1)):
    """Retro look: more saturated, more contrast, optional tint."""
    rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    rgb = lum[..., None] + (rgb - lum[..., None]) * sat
    m = rgb.mean()
    rgb = (rgb - m) * contrast + m
    a[..., :3] = np.clip(rgb * gain * np.array(tint, np.float32), 0, 1)
    return a

def src_tex(name, size, **kw):
    im = Image.open(os.path.join(SRC, name + '_Color.png')).convert('RGBA').resize((size, size), Image.LANCZOS)
    return punch(to_np(im), **kw)

def save(a, name):
    to_im(a).save(os.path.join(OUT, name + '.png'))
    return name + '.png'

# ---------------------------------------------------------------- textures
def textures():
    t = {}
    t['rock'] = save(src_tex('Rock051', 128, sat=1.2, contrast=1.25, gain=1.05, tint=(0.95, 1.0, 0.95)), 'tex_rock')
    t['rock_moss'] = save(src_tex('Rock063', 128, sat=1.35, contrast=1.2, gain=1.0), 'tex_rock_moss')
    t['boulder'] = save(src_tex('Rock060', 64, sat=1.1, contrast=1.3, gain=1.05), 'tex_boulder')
    t['grass'] = save(src_tex('Grass004', 64, sat=1.25, contrast=1.45, gain=0.78, tint=(0.9, 1.0, 0.7)), 'tex_grass')
    t['grass_dry'] = save(src_tex('Grass004', 64, sat=1.05, contrast=1.45, gain=0.92, tint=(1.18, 1.05, 0.58)), 'tex_grass_dry')
    t['moss'] = save(src_tex('Moss002', 64, sat=1.25, contrast=1.3, gain=0.95, tint=(0.95, 1.05, 0.8)), 'tex_moss')
    t['litter'] = save(src_tex('ScatteredLeaves009', 64, sat=1.2, contrast=1.3, gain=0.85, tint=(0.95, 0.95, 0.8)), 'tex_litter')
    t['laterite'] = save(src_tex('Ground023', 64, sat=1.6, contrast=1.2, gain=1.1, tint=(1.35, 0.78, 0.55)), 'tex_laterite')
    t['thatch'] = save(src_tex('ThatchedRoof001A', 64, sat=1.4, contrast=1.3, gain=1.1, tint=(1.1, 1.0, 0.75)), 'tex_thatch')
    def ph(name, size, **kw):
        im = Image.open(os.path.join(SRC, name + '_diff.jpg')).convert('RGBA').resize((size, size), Image.LANCZOS)
        return punch(to_np(im), **kw)
    t['logs'] = save(ph('beam_wall_01', 64, sat=1.3, contrast=1.3, gain=0.9, tint=(1.05, 0.9, 0.75)), 'tex_logs')
    t['slats'] = save(ph('bamboo_wall', 64, sat=1.4, contrast=1.2, gain=1.0, tint=(1.1, 1.0, 0.75)), 'tex_slats')
    bark = Image.open(os.path.join(SRC, 'Bark016_Color.png')).convert('RGBA').resize((64, 64), Image.LANCZOS)
    t['bark'] = save(punch(to_np(bark), sat=1.1, contrast=1.3, gain=0.85), 'tex_bark')
    # sandbags: reuse the main game's builder at low resolution
    sb = Image.open(os.path.join(RAW, 'wall_sandbag.png')).convert('RGBA').resize((64, 64), Image.LANCZOS)
    t['sandbag'] = save(punch(to_np(sb), sat=1.2, contrast=1.2, gain=1.25), 'tex_sandbag')
    # crate planks
    pl = Image.open(os.path.join(SRC, 'beam_wall_01_diff.jpg')).convert('RGBA').rotate(90, expand=True).resize((32, 32), Image.LANCZOS)
    a = punch(to_np(pl), sat=1.1, contrast=1.4, gain=0.95, tint=(1.0, 0.95, 0.75))
    a[0, :, :3] *= 0.5; a[-1, :, :3] *= 0.5; a[:, 0, :3] *= 0.5; a[:, -1, :3] *= 0.5
    for i in range(32): a[i, i, :3] *= 0.55; a[i, 31 - i, :3] *= 0.55          # X brace like the Quake crates
    t['crate'] = save(a, 'tex_crate')
    # water: blue-green with bright ripple lines
    r = np.random.default_rng(3)
    w = np.zeros((64, 64, 4), np.float32); w[..., 3] = 1
    yy, xx = np.mgrid[0:64, 0:64] / 64.0
    n = np.sin((xx * 3 + np.sin(yy * 6.28 * 2) * 0.15) * 6.28 * 2) * 0.5 + np.sin((yy * 2 + xx) * 6.28 * 3) * 0.3
    n += r.normal(0, 0.15, n.shape)
    w[..., 0] = 0.16 + 0.06 * n; w[..., 1] = 0.36 + 0.08 * n; w[..., 2] = 0.42 + 0.08 * n
    w[(n > 0.62) & (n < 0.8), :3] = (0.42, 0.62, 0.64)
    w[n >= 0.8, :3] = (0.62, 0.8, 0.8)
    t['water'] = save(w, 'tex_water')
    # waterfall streaks (tiles vertically, scrolled in the engine)
    f = np.zeros((64, 16, 4), np.float32)
    for x in range(16):
        ph_ = r.uniform(0, 64); br = r.uniform(0.7, 1.0)
        for y in range(64):
            v = br * (0.8 + 0.2 * math.sin((y + ph_) * 0.4))
            gap = math.sin((y * 0.21 + ph_) * (1 + x % 3)) > 0.86
            f[y, x] = (0.86 * v, 0.94 * v, 0.98 * v, 0 if gap or (x in (0, 15) and r.random() < 0.6) else 1)
    t['waterfall'] = save(f, 'tex_waterfall')
    return t

# ---------------------------------------------------------------- ground
def vnoise2(shape, scale, seed):
    g = np.random.default_rng(seed).random((shape[0] // scale + 3, shape[1] // scale + 3)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((g.shape[1] * scale, g.shape[0] * scale), Image.BICUBIC)
    return np.asarray(im).astype(np.float32)[:shape[0], :shape[1]] / 255

def seg_dist(px, pz, a, b):
    ax, az = a; bx, bz = b
    dx, dz = bx - ax, bz - az
    t = np.clip(((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz), 0, 1)
    return np.hypot(px - (ax + t * dx), pz - (az + t * dz))

def ground():
    """One baked texture for the arena floor (12 px per metre), blended with dithered pixel edges."""
    EXT, PPM = 28.0, 12
    N = int(EXT * 2 * PPM)
    zz, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    X = xx / PPM - EXT; Z = zz / PPM - EXT
    def tile(name):
        t = np.asarray(Image.open(os.path.join(OUT, name)).convert('RGB')).astype(np.float32) / 255
        reps = (N // t.shape[0] + 1, N // t.shape[1] + 1, 1)
        return np.tile(t, reps)[:N, :N]
    grass, litter, lat, moss = tile('tex_grass.png'), tile('tex_litter.png'), tile('tex_laterite.png'), tile('tex_moss.png')
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16
    B = np.tile(bayer, (N // 4 + 1, N // 4 + 1))[:N, :N]
    n1, n2 = vnoise2((N, N), 24, 1), vnoise2((N, N), 8, 2)
    def mask(w): return (w + (n2 - 0.5) * 0.5) > B          # dithered, ragged edge
    out = grass * (0.7 + 0.45 * n1[..., None])                 # big light/dark patches, like sun through gaps
    m = mask(np.clip((n1 - 0.55) * 3, 0, 1) * 0.7); out[m] = litter[m] * 0.95   # brown leafy patches in the grass
    # leaf litter: under the south jungle, the banyan, along the bamboo and the camp
    lw = np.clip(np.maximum.reduce([(Z - 11) / 6, 1 - np.hypot(X - BANYAN[0], Z - BANYAN[1]) / 7, (X - 12) / 6, (-X - 12) / 5, (-Z - 11) / 5]), 0, 1)
    m = mask(lw * 1.1 + (n1 - 0.5) * 0.6); out[m] = litter[m]
    # mossy mud ring around the pool
    pd = np.hypot(X - POOL[0], Z - POOL[1])
    m = mask(np.clip((POOL[2] + 1.6 - pd) / 1.6, 0, 1)); out[m] = moss[m] * 0.8
    # red laterite trail with soft, broken edges
    d = np.full((N, N), 1e9, np.float32)
    for a, b in zip(TRAIL, TRAIL[1:]): d = np.minimum(d, seg_dist(X, Z, a, b))
    m = mask(np.clip((1.7 - d) / 0.9, 0, 1)); out[m] = lat[m]
    # packed dirt in the camp
    camp = np.clip((-X - 10.5) / 2.0, 0, 1) * np.clip((15 - np.abs(Z)) / 2, 0, 1)
    m = mask(camp * 0.85); out[m] = lat[m] * np.array([0.8, 0.78, 0.72])
    a = np.ones((N, N, 4), np.float32); a[..., :3] = np.clip(out, 0, 1)
    save(a, 'ground')
    return {'file': 'ground.png', 'extent': EXT}

def ground_iadrang():
    """Baked floor for the Ia Drang map: dry-season grass, red earth breaking through, the LZ flattened
    by rotor wash around the Huey, a trampled path north to the spawn draw. 10 px per metre."""
    X0, X1, Z0, Z1, PPM = -20.0, 20.0, -60.0, 36.0, 10
    Wd, Hd = int((X1 - X0) * PPM), int((Z1 - Z0) * PPM)
    zz, xx = np.mgrid[0:Hd, 0:Wd].astype(np.float32)
    X = xx / PPM + X0; Z = zz / PPM + Z0
    def tile(name):
        t = np.asarray(Image.open(os.path.join(OUT, name)).convert('RGB')).astype(np.float32) / 255
        return np.tile(t, (Hd // t.shape[0] + 1, Wd // t.shape[1] + 1, 1))[:Hd, :Wd]
    dry, grass, lat, litter = tile('tex_grass_dry.png'), tile('tex_grass.png'), tile('tex_laterite.png'), tile('tex_litter.png')
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16
    B = np.tile(bayer, (Hd // 4 + 1, Wd // 4 + 1))[:Hd, :Wd]
    n1, n2, n3 = vnoise2((Hd, Wd), 30, 11), vnoise2((Hd, Wd), 8, 12), vnoise2((Hd, Wd), 14, 13)
    def mask(w): return (w + (n2 - 0.5) * 0.5) > B
    out = dry * (0.72 + 0.45 * n1[..., None])
    m = mask(np.clip((n3 - 0.58) * 3, 0, 1)); out[m] = grass[m] * 0.95                 # greener patches
    m = mask(np.clip((n1 - 0.62) * 3.5, 0, 1)); out[m] = lat[m] * 0.92                 # red earth breaking through
    hx, hz = IADRANG['heli']
    lz = np.clip((8.0 - np.hypot((X - hx - 2.8) * 0.8, Z - hz)) / 3.0, 0, 1)                         # rotor wash: flattened, dusty
    m = mask(lz * 0.9); out[m] = (lat[m] * 0.55 + dry[m] * 0.6)
    sp = np.clip((-Z - (-IADRANG['lane'][2] - 3)) / 3, 0, 1)                            # beaten earth at the north spawn
    m = mask(sp * 0.75); out[m] = lat[m] * 0.8
    widen = 3.0 * np.clip((Z - 3) / 7, 0, 1) ** 2 * (3 - 2 * np.clip((Z - 3) / 7, 0, 1))   # matches lzWiden in the page
    edge = np.clip(np.maximum(np.abs(X) - (IADRANG['lane'][1] + widen - 2), Z - (IADRANG['lane'][3] - 2)) / 2.5, 0, 1)   # leaf litter under the tree lines
    m = mask(edge); out[m] = litter[m] * 0.9
    hx2, hz2 = IADRANG['heli']                                                          # forest floor everywhere the trees grow
    C = IADRANG['clearing']
    ell = np.sqrt(((X - C['cx']) / C['rx']) ** 2 + ((Z - C['cz']) / C['rz']) ** 2)
    forest = np.clip((ell - 1) * 5, 0, 1)
    m = mask(forest * np.clip((n3 - 0.25) * 1.6, 0, 1)); out[m] = litter[m] * 0.88
    d = np.full(X.shape, 99.0, np.float32)
    P = IADRANG['path']
    for a, b in zip(P, P[1:]): d = np.minimum(d, seg_dist(X, Z, a, b))
    m = mask(np.clip((1.2 - d) / 0.6, 0, 1) * 0.8); out[m] = lat[m] * 0.85              # trampled path north
    a = np.ones((Hd, Wd, 4), np.float32); a[..., :3] = np.clip(out, 0, 1)
    save(a, 'ground_iadrang')
    return {'file': 'ground_iadrang.png', 'x0': X0, 'x1': X1, 'z0': Z0, 'z1': Z1}

# ---------------------------------------------------------------- sprites
def canvas(w_m, h_m, ss=4):
    return np.zeros((int(h_m * SPRITE_PPM * ss), int(w_m * SPRITE_PPM * ss), 4), np.float32)

def finish(c, name, w_m, h_m, sat=1.25):
    """Shrink the oversampled canvas to sprite resolution with crisp 1-bit alpha."""
    W, H = int(w_m * SPRITE_PPM), int(h_m * SPRITE_PPM)
    a = c.copy()
    on = a[..., 3] > 0.02
    a[..., :3] = np.where(on[..., None], a[..., :3] / np.maximum(a[..., 3:4], 1e-3), 0)
    im = to_im(a).resize((W, H), Image.LANCZOS)
    im = hard_alpha(im, 120)
    arr = punch(to_np(im), sat=sat, contrast=1.1)
    arr[arr[..., 3] < 0.5, :3] = 0
    save(arr, name)
    return {'file': name + '.png', 'w': W / SPRITE_PPM, 'h': H / SPRITE_PPM}

def leaf(c, parts, x, y, size, lit, tint=(0.62, 0.95, 0.6), ss=4):
    a = bt.prep(rnd.choice(parts), size * ss, rnd.uniform(0, 360), lit, tint=tint, flip=rnd.random() < .5)
    bt.paste(c, a, x * ss, y * ss, wrap=False)

def bark_strip(c, x0, x1, y0, y1, ss=4, dark=0.8, curve=None):
    """Fill a (possibly curved) trunk between x0..x1 at y0..y1 (sprite px) with shaded bark."""
    bark = np.asarray(Image.open(os.path.join(SRC, 'Bark016_Color.png')).convert('RGB').resize((64, 256), Image.LANCZOS)).astype(np.float32) / 255
    for y in range(int(y0 * ss), int(y1 * ss)):
        f = (y / ss - y0) / max(1e-3, y1 - y0)
        off = curve(f) if curve else 0
        if callable(x0): xa, xb = x0(f) * ss, x1(f) * ss
        else: xa, xb = (x0 + off) * ss, (x1 + off) * ss
        for x in range(int(xa), int(xb) + 1):
            if not 0 <= x < c.shape[1] or not 0 <= y < c.shape[0]: continue
            u = (x - xa) / max(1, xb - xa) * 2 - 1
            sh = (0.35 + 0.75 * math.sqrt(max(0, 1 - u * u)) - 0.25 * u) * dark
            c[y, x, :3] = bark[y % 256, int((u + 1) * 31.5)] * sh * np.array([1.0, 0.92, 0.8]); c[y, x, 3] = 1

def tree_banyan():
    W, H = 12.0, 11.0
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    parts = bt.leaves['LeafSet004'] + bt.leaves['LeafSet023'] + bt.leaves['LeafSet024'] + bt.leaves['LeafSet018']
    cx = W / 2 * P
    # buttressed trunk + a few hanging aerial roots
    bark_strip(c, lambda f: cx - (0.55 + 0.9 * max(0, f - 0.75) ** 2 * 8) * P, lambda f: cx + (0.55 + 0.9 * max(0, f - 0.75) ** 2 * 8) * P,
               H * P * 0.42, H * P, ss, 0.75)
    for k in range(9):
        x = cx + rnd.uniform(-3.5, 3.5) * P
        bark_strip(c, x - 1, x + 1, H * P * 0.4, H * P * rnd.uniform(0.75, 1.0), ss, 0.6)
    # branches
    for k in range(6):
        ang = rnd.uniform(-1.2, 1.2); L = rnd.uniform(2.5, 4.5) * P
        for i in range(int(L * ss)):
            f = i / (L * ss)
            x = (cx + math.sin(ang) * f * L) * ss; y = (H * P * 0.48 - math.cos(ang) * f * L * 0.6 - f * f * 10) * ss
            r = int((1 - f) * 0.35 * P * ss) + 2
            c[max(0, int(y) - r):int(y) + r, max(0, int(x) - r):int(x) + r] = (0.22, 0.17, 0.11, 1)
    # canopy: dark underside, bright sunlit top, in big lumpy clusters
    clusters = [(cx + rnd.uniform(-5, 5) * P, rnd.uniform(1.2, 4.6) * P, rnd.uniform(1.4, 2.3) * P) for _ in range(14)]
    for layer, (lit0, n) in enumerate([(0.32, 900), (0.55, 700), (0.85, 420), (1.1, 160)]):
        for _ in range(n):
            ccx, ccy, cr = rnd.choice(clusters)
            a = rnd.uniform(0, 6.28); r = cr * math.sqrt(rnd.random())
            x, y = ccx + math.cos(a) * r, ccy + math.sin(a) * r * 0.7 + layer * 2
            lit = lit0 * (1.15 - 0.5 * (y / (H * P * 0.5)))
            leaf(c, parts, x, y, rnd.uniform(5, 10), lit)
    return finish(c, 'spr_banyan', W, H)

def tree_broad(seed, name):
    global rnd; rnd = random.Random(seed)
    W, H = 7.0, 9.0
    c = canvas(W, H); ss = 4; P = SPRITE_PPM; cx = W / 2 * P
    bark_strip(c, cx - 0.22 * P, cx + 0.22 * P, H * P * 0.35, H * P, ss, 0.85, curve=lambda f: math.sin(f * 3) * 6)
    parts = bt.leaves['LeafSet025'] + bt.leaves['LeafSet004'] + bt.leaves['LeafSet022']
    clusters = [(cx + rnd.uniform(-2.3, 2.3) * P, rnd.uniform(0.9, 3.6) * P, rnd.uniform(1.0, 1.6) * P) for _ in range(8)]
    for layer, (lit0, n) in enumerate([(0.3, 420), (0.55, 320), (0.85, 200), (1.1, 70)]):
        for _ in range(n):
            ccx, ccy, cr = rnd.choice(clusters)
            a = rnd.uniform(0, 6.28); r = cr * math.sqrt(rnd.random())
            leaf(c, parts, ccx + math.cos(a) * r, ccy + math.sin(a) * r * 0.75 + layer * 2, rnd.uniform(4, 8), lit0 * (1.1 - 0.4 * ((ccy) / (H * P * 0.5))))
    return finish(c, name, W, H)

def palm(seed, name):
    global rnd; rnd = random.Random(seed)
    W, H = 6.0, 8.5
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    lean = rnd.uniform(-0.8, 0.8)
    topx = W / 2 * P + lean * P; topy = 1.6 * P
    bark_strip(c, lambda f: W / 2 * P + lean * P * (1 - f) ** 1.6 - 0.16 * P - f * 2, lambda f: W / 2 * P + lean * P * (1 - f) ** 1.6 + 0.16 * P + f * 2,
               topy, H * P, ss, 0.9)
    fr = bt.leaves['LeafSet019']
    for k in range(16):
        ang = k / 16 * 6.28 + rnd.uniform(-0.2, 0.2)
        L = rnd.uniform(2.2, 2.9) * P
        droop = rnd.uniform(0.5, 0.9)
        for i in range(10):                   # a frond: leaflets along a drooping arc
            f = i / 10
            x = topx + math.cos(ang) * L * f; y = topy - math.sin(ang) * L * f * 0.35 + droop * (f * f) * L * 0.8
            a = bt.prep(rnd.choice(fr), (0.55 + 0.4 * (1 - f)) * 0.9 * P * ss, math.degrees(-ang) + 90, (0.5 + 0.5 * (1 - abs(math.sin(ang)))) * (0.7 if math.sin(ang) < 0 else 1), tint=(0.62, 0.95, 0.55))
            bt.paste(c, a, x * ss, y * ss, wrap=False)
    return finish(c, name, W, H)

def banana(seed, name):
    """Banana plant: a few green pseudostems and long, arching paddle leaves with a midrib and torn edges."""
    global rnd; rnd = random.Random(seed)
    W, H = 5.0, 3.4
    c = canvas(W, H); ss = 4; P = SPRITE_PPM; cx = W / 2 * P
    for k in range(3):
        x = cx + (k - 1) * 0.2 * P
        for y in range(int(1.9 * P * ss), int(H * P * ss)):
            for xx in range(int((x - 0.11 * P) * ss), int((x + 0.11 * P) * ss)):
                u = (xx / ss - x) / (0.11 * P)
                sh = 0.45 + 0.6 * math.sqrt(max(0, 1 - u * u)) - 0.2 * u
                c[y, xx] = (0.42 * sh, 0.62 * sh, 0.22 * sh, 1)
    for k in range(8):
        ang = math.radians(rnd.choice([-1, 1]) * rnd.uniform(25, 80)); L = rnd.uniform(1.8, 2.4) * P; wid = rnd.uniform(0.28, 0.36) * P
        base = np.array([cx + rnd.uniform(-0.2, 0.2) * P, 2.0 * P]); lit = rnd.uniform(0.7, 1.15)
        tear = [rnd.random() < 0.3 for _ in range(40)]
        for i in range(int(L * ss)):
            f = i / (L * ss)
            # the leaf rises, then arches over and droops
            p = base + np.array([math.sin(ang) * f * L, -math.cos(ang) * f * L * 0.8 + (f ** 2) * L * 0.7])
            n = np.array([math.cos(ang), math.sin(ang)])
            w = wid * math.sin(min(1, f * 1.15) * math.pi) ** 0.6
            for j in range(-int(w * ss), int(w * ss) + 1):
                side = j / max(1, w * ss)
                if tear[int(f * 39)] and abs(side) > 0.35 and (j % 3 == 0): continue        # torn edges
                q = (p + n * j / ss) * ss
                if 0 <= q[0] < c.shape[1] and 0 <= q[1] < c.shape[0]:
                    sh = lit * (0.75 + 0.35 * side) * (0.6 if abs(j) < 2 else 1)          # midrib + light from one side
                    c[int(q[1]), int(q[0])] = (0.45 * sh, 0.78 * sh, 0.22 * sh, 1)
    return finish(c, name, W, H)

def bamboo(seed, name):
    global rnd; rnd = random.Random(seed)
    W, H = 4.0, 9.0
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    for k in range(16):
        x0 = rnd.uniform(0.4, W - 0.4) * P; h = rnd.uniform(5.5, 8.8) * P; lean = rnd.uniform(-0.08, 0.08)
        r = rnd.uniform(0.06, 0.1) * P; br = rnd.uniform(0.75, 1.15)
        for y in range(int((H * P - h) * ss), int(H * P * ss)):
            yy = y / ss; cxp = x0 + (H * P - yy) * lean
            node = 0.6 if int(yy) % int(1.4 * P) < 1 else 1.0
            for x in range(int((cxp - r) * ss), int((cxp + r) * ss) + 1):
                if not 0 <= x < c.shape[1]: continue
                u = (x / ss - cxp) / r
                if abs(u) > 1: continue
                sh = (0.45 + 0.7 * math.sqrt(1 - u * u) - 0.25 * u) * node * br
                base = 0.55 + 0.45 * (1 - (yy - (H * P - h)) / h) ** 0.5   # darker towards the ground
                c[y, x] = (0.56 * sh * base, 0.8 * sh * base, 0.2 * sh * base, 1)     # lime bamboo, like VietDoom
    parts = bt.leaves['LeafSet022'] + bt.leaves['LeafSet024']
    for _ in range(520):                          # feathery leaf sprays, densest up top
        x = rnd.uniform(0, W) * P; y = (rnd.random() ** 1.8) * H * P * 0.75
        leaf(c, parts, x, y, rnd.uniform(3, 6), rnd.uniform(0.5, 1.0), tint=(0.7, 1.0, 0.45))
    return finish(c, name, W, H)

def fern(seed, name):
    global rnd; rnd = random.Random(seed)
    W, H = 2.0, 1.3
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    fr = bt.leaves['LeafSet019']
    for ang in sorted([rnd.uniform(-80, 80) for _ in range(14)], key=abs, reverse=True):
        ln = rnd.uniform(0.9, 1.2) * P * (1 - abs(ang) / 250)
        a = bt.prep(rnd.choice(fr), ln * ss, 0, rnd.uniform(0.55, 1.0) * (0.7 + 0.3 * (1 - abs(ang) / 80)), tint=(0.62, 0.95, 0.5))
        im = to_im(a)
        if im.width > im.height: im = im.rotate(90, expand=True)
        im = im.rotate(-ang, expand=True, resample=Image.BICUBIC)
        th = math.radians(ang)
        bt.paste(c, to_np(im), (W / 2 * P + math.sin(th) * ln * 0.5) * ss, (H * P - 1 - math.cos(th) * ln * 0.5) * ss, wrap=False)
    return finish(c, name, W, H)

def bush(seed, name, w=2.6, h=1.5):
    global rnd; rnd = random.Random(seed)
    c = canvas(w, h); ss = 4; P = SPRITE_PPM
    parts = bt.leaves['LeafSet004'] + bt.leaves['LeafSet025'] + bt.leaves['LeafSet023']
    humps = []
    for _ in range(4):
        r = rnd.uniform(0.25, 0.38) * w * P
        humps.append((rnd.uniform(r + 2, w * P - r - 2), rnd.uniform(0.55, 0.95) * h * P, r))
    inside = lambda x, y: any(((x - hx) / r) ** 2 + ((y - h * P) / hy) ** 2 <= 1 for hx, hy, r in humps)
    for lit0, n in [(0.3, 380), (0.55, 260), (0.85, 140), (1.1, 40)]:
        k = 0
        while k < n:
            x, y = rnd.uniform(0, w * P), rnd.uniform(0, h * P)
            if not inside(x, y): continue
            leaf(c, parts, x, y, rnd.uniform(3, 6), lit0 * (1.15 - 0.5 * y / (h * P))); k += 1
    return finish(c, name, w, h)

def tuft(seed, name, W=1.4, H=1.2, n=40, Lr=(0.6, 1.15), base=(0.55, 0.85, 0.25), spread=0.45):
    global rnd; rnd = random.Random(seed)
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    for _ in range(n):                             # grass: long blades, darker at the root
        x0 = W / 2 * P + rnd.uniform(-spread, spread) * P; L = rnd.uniform(*Lr) * P; bend = rnd.uniform(-0.5, 0.5)
        col = np.array(base) * rnd.uniform(0.6, 1.15)
        for i in range(int(L * ss)):
            f = i / (L * ss)
            x = (x0 + bend * f * f * P * 0.6) * ss; y = (H * P - f * L) * ss
            wdt = max(1, int((1 - f) * 2.2 * ss / 2))
            c[max(0, int(y) - 1):int(y) + 1, max(0, int(x) - wdt):int(x) + wdt] = (*(col * (0.6 + 0.5 * f)), 1)
    return finish(c, name, W, H)

def vines(seed, name):
    global rnd; rnd = random.Random(seed)
    W, H = 1.6, 6.0
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    parts = bt.leaves['LeafSet029'] + bt.leaves['LeafSet024']
    for s in range(4):
        x = rnd.uniform(0.3, W - 0.3) * P; L = rnd.uniform(0.5, 1.0) * H * P
        y = 0
        while y < L:
            xi = x + math.sin(y * 0.08 + s) * 2
            c[int(y * ss):int(y * ss) + ss, int(xi * ss):int(xi * ss) + 3] = (0.18, 0.22, 0.1, 1)
            if rnd.random() < 0.5: leaf(c, parts, xi + rnd.uniform(-2, 2), y, rnd.uniform(2.5, 4), rnd.uniform(0.45, 0.9))
            y += 1
    return finish(c, name, W, H)

def splash():
    W, H = 2.0, 0.8
    c = canvas(W, H); ss = 4; P = SPRITE_PPM
    for _ in range(90):
        x = W / 2 * P + rnd.gauss(0, 0.35) * P; y = H * P - abs(rnd.gauss(0, 0.3)) * P
        r = rnd.uniform(1.5, 3.5) * ss
        yy, xx = np.ogrid[:c.shape[0], :c.shape[1]]
        m = (xx - x * ss) ** 2 + (yy - y * ss) ** 2 < r * r
        v = rnd.uniform(0.8, 1.0); c[m] = (0.85 * v, 0.95 * v, 1.0 * v, 1)
    return finish(c, 'spr_splash', W, H, sat=1.0)

# ---------------------------------------------------------------- sky
def sky():
    """Hazy daylight sky + three layers of misty karst mountains (each tiles horizontally)."""
    r = np.random.default_rng(7)
    W, H = 1024, 256
    yy = np.linspace(0, 1, H)[:, None]
    base = np.array([0.62, 0.7, 0.74]) * (1 - yy[..., None]) + np.array([0.86, 0.88, 0.86]) * yy[..., None]
    cl = vnoise2((H, W + 64), 48, 11) * 0.6 + vnoise2((H, W + 64), 16, 12) * 0.4
    cl = cl[:, :W]; cl = (cl + cl[:, ::-1]) * 0.5                                     # rough seamlessness
    cl = np.clip((cl - 0.45) * 2.5, 0, 1) * (1 - yy) ** 0.6
    out = base * (1 - cl[..., None] * 0.6) + np.array([0.97, 0.97, 0.95]) * cl[..., None] * 0.6
    a = np.ones((H, W, 4), np.float32); a[..., :3] = np.repeat(out, 1, 0) if out.shape[1] == W else out
    save(a, 'sky')
    layers = []
    for i, (peaks, hmin, hmax, col, seed) in enumerate([(9, 0.25, 0.75, (0.66, 0.72, 0.72), 21), (12, 0.2, 0.6, (0.5, 0.58, 0.56), 22), (16, 0.12, 0.45, (0.34, 0.43, 0.38), 23)]):
        rr = random.Random(seed)
        prof = np.zeros(W)
        xs = np.arange(W)
        for _ in range(peaks):                     # karst towers: steep, round-topped
            c0 = rr.uniform(0, W); w = rr.uniform(0.025, 0.07) * W; h = rr.uniform(hmin, hmax)
            for o in (-W, 0, W):
                d = (xs - c0 - o) / w
                prof = np.maximum(prof, h * np.clip(1 - np.abs(d) ** 2.2, 0, 1) ** 0.6)
        prof = np.maximum(prof, hmin * 0.45 + 0.05 * np.sin(xs / W * 6.28 * 3 + seed))
        prof += np.random.default_rng(seed).normal(0, 0.004, W).cumsum() * 0 + 0.01 * np.sin(xs / 9.0)
        img = np.zeros((H, W, 4), np.float32)
        for x in range(W):
            top = int(H * (1 - prof[x]))
            for y in range(top, H):
                f = (y - top) / max(1, H - top)
                mist = 1 - f * 0.55                         # mist pooling at the base
                c = np.array(col) * (0.85 + 0.15 * (1 - f)) * 1.0
                c = c * (1 - (1 - mist) * 0.0) + np.array([0.86, 0.88, 0.86]) * (f ** 1.5) * 0.55
                img[y, x] = (*np.clip(c, 0, 1), 1)
        layers.append(save(img, f'mountains{i}'))
    return {'sky': 'sky.png', 'mountains': layers}

# ---------------------------------------------------------------- soldier, pickups, gun
def outline(a, col=(0.04, 0.05, 0.03)):
    """1-pixel dark outline around the sprite (no wrap-around at the frame edges)."""
    al = np.pad(a[..., 3] > 0.5, 1)
    near = al[:-2, 1:-1] | al[2:, 1:-1] | al[1:-1, :-2] | al[1:-1, 2:]
    edge = near & ~al[1:-1, 1:-1]
    a[edge] = (*col, 1)
    return a

def soldier(prefix='enemy', out='spr_vc', rows=('idle', 'walk1', 'walk2', 'walk3', 'walk4', 'aim', 'fire', 'pain')):
    """Sprite sheet: 8 rotations x the given poses, plus one row of 4 death frames."""
    F = 72                                          # frame px for 1.9 m (crisp, chunky)
    rows = list(rows)
    deaths = ['death1', 'death2', 'death3', 'death4']
    sheet = np.zeros((F * (len(rows) + 1), F * 8, 4), np.float32)
    def cell(name):
        im = Image.open(os.path.join(RAW, name + '.png')).convert('RGBA').resize((F, F), Image.LANCZOS)
        a = to_np(hard_alpha(im, 110))
        rgb = a[..., :3]; lum = rgb.mean(-1, keepdims=True); sat = rgb.max(-1, keepdims=True) - rgb.min(-1, keepdims=True)
        cloth = (lum < 0.32) & (sat < 0.14)                       # dark, dull pixels are the black pajamas
        rgb[:] = np.where(cloth, lum * np.array([0.62, 0.66, 0.78]) * 0.9, rgb)
        a = punch(a, sat=1.25, contrast=1.2, gain=1.05)
        return outline(a)
    for r_, pose in enumerate(rows):
        for k in range(8): sheet[r_ * F:(r_ + 1) * F, k * F:(k + 1) * F] = cell(f'{prefix}_{pose}_{k}')
    for i, d in enumerate(deaths): sheet[len(rows) * F:(len(rows) + 1) * F, i * F:(i + 1) * F] = cell(f'{prefix}_{d}')
    save(sheet, out)
    return {'file': out + '.png', 'frame': F, 'rows': {p: i for i, p in enumerate(rows)}, 'deathRow': len(rows), 'w': 1.9, 'h': 1.9}

def pickups():
    out = {}
    for name, src, px, m in [('health', 'pickup_health', 24, 0.6), ('ammo', 'pickup_ammo', 24, 0.6)]:
        im = Image.open(os.path.join(RAW, src + '.png')).convert('RGBA').resize((px, px), Image.LANCZOS)
        a = outline(punch(to_np(hard_alpha(im, 110)), sat=1.3, contrast=1.2, gain=1.15))
        out[name] = {'file': save(a, 'spr_' + name), 'w': m, 'h': m}
    return out

def weapon():
    out = {}
    for k in ('idle', 'fire'):
        im = Image.open(os.path.join(RAW, f'weapon_{k}.png')).convert('RGBA').resize((240, 135), Image.LANCZOS)
        a = to_np(hard_alpha(im, 100))
        rgb = a[..., :3]; sat = rgb.max(-1) - rgb.min(-1)
        lum = rgb.mean(-1)
        skin = (lum > 0.55) & (sat < 0.25)                         # pale blobs are the hands, not metal
        rgb[skin] = rgb[skin][:, :1] * np.array([0.86, 0.64, 0.46])
        metal = (sat < 0.1) & ~skin                                # gun metal: darker, cooler
        rgb[metal] = rgb[metal] * np.array([0.42, 0.44, 0.48])
        a = punch(a, sat=1.1, contrast=1.35, gain=0.95)
        out[k] = save(outline(a), f'weapon_{k}')
    return out

# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    bt.leaves = {}
    for s in ['LeafSet004', 'LeafSet018', 'LeafSet019', 'LeafSet022', 'LeafSet023', 'LeafSet024', 'LeafSet025', 'LeafSet029']:
        bt.leaves[s] = bt.extract_parts(s)
    man = {'scale': 'metres', 'layout': {'arena': ARENA, 'trail': TRAIL, 'pool': POOL, 'banyan': BANYAN}}
    man['textures'] = textures()
    man['ground'] = ground()
    man['iadrang'] = {'ground': ground_iadrang(), 'layout': IADRANG}
    S = {}
    S['banyan'] = tree_banyan()
    S['tree0'] = tree_broad(31, 'spr_tree0'); S['tree1'] = tree_broad(32, 'spr_tree1')
    S['palm0'] = palm(41, 'spr_palm0'); S['palm1'] = palm(42, 'spr_palm1')
    S['banana'] = banana(51, 'spr_banana')
    S['bamboo0'] = bamboo(61, 'spr_bamboo0'); S['bamboo1'] = bamboo(62, 'spr_bamboo1')
    S['fern0'] = fern(71, 'spr_fern0'); S['fern1'] = fern(72, 'spr_fern1')
    S['bush0'] = bush(81, 'spr_bush0'); S['bush1'] = bush(82, 'spr_bush1'); S['bush2'] = bush(83, 'spr_bush2', 3.4, 2.0)
    S['tuft0'] = tuft(91, 'spr_tuft0'); S['tuft1'] = tuft(92, 'spr_tuft1')
    S['vines0'] = vines(101, 'spr_vines0'); S['vines1'] = vines(102, 'spr_vines1')
    S['egrass0'] = tuft(93, 'spr_egrass0', W=1.8, H=2.4, n=70, Lr=(1.4, 2.3), base=(0.78, 0.74, 0.32), spread=0.6)   # dry-season elephant grass
    S['egrass1'] = tuft(94, 'spr_egrass1', W=2.2, H=2.1, n=80, Lr=(1.1, 2.0), base=(0.6, 0.72, 0.28), spread=0.75)
    S['splash'] = splash()
    S.update(pickups())
    man['sprites'] = S
    man['vc'] = soldier()
    man['rusher'] = soldier('rusher', 'spr_rusher', ('idle', 'run1', 'run2', 'run3', 'run4', 'attack1', 'attack2', 'pain'))   # melee enemy
    man['weapon'] = weapon()
    man.update(sky())
    # one shared palette for everything, used both on the files and by the in-game palette shader
    files = sorted(f for f in os.listdir(OUT) if f.endswith('.png'))
    ims = [Image.open(os.path.join(OUT, f)).convert('RGBA') for f in files]
    pal = build_palette(ims, 255, extra=[(186, 196, 188), (220, 224, 218), (40, 52, 30), (255, 220, 140)])
    for f, im in zip(files, ims):
        dither = f.startswith(('sky', 'mountains'))
        quantize(im, pal, dither=dither).save(os.path.join(OUT, f), optimize=True)
    man['palette'] = pal
    json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(f'{len(files)} images + manifest -> {OUT} ({total / 1e6:.1f} MB)')

if __name__ == '__main__':
    main()
