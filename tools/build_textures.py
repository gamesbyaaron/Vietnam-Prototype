#!/usr/bin/env python3
"""Build full-colour wall textures and decoration sprites from the CC0 photos.

Reads tools/_src/ (run fetch_sources.py first), writes tools/_build/raw/*.png.
finalize.py later palette-reduces everything into art/.

Scale: 128 texture pixels = 1 map tile (wall width).  Walls are taller than a
tile (foliage 1.5, trunks 2.4) so the jungle towers over the player."""
import glob, json, math, os, random
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '_src')
OUT = os.path.join(HERE, '_build', 'raw')
TS = 128

def load_rgba(base):
    col = Image.open(os.path.join(SRC, base + '_Color.png')).convert('RGB')
    op = os.path.join(SRC, base + '_Opacity.png')
    a = Image.open(op).convert('L') if os.path.exists(op) else Image.new('L', col.size, 255)
    im = col.copy(); im.putalpha(a)
    return im

def extract_parts(base, min_area=900, scale=0.5):
    """Split an atlas into its separate leaves (connected opaque regions)."""
    im = load_rgba(base)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    arr = np.asarray(im)
    mask = arr[:, :, 3] > 40
    lab, n = ndimage.label(mask)
    parts = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None: continue
        sub = arr[sl].copy()
        m = lab[sl] == i + 1
        if m.sum() < min_area: continue
        sub[~m, 3] = 0
        parts.append(Image.fromarray(sub, 'RGBA'))
    return parts

def tex(base, size):
    ext = '_Color.png' if os.path.exists(os.path.join(SRC, base + '_Color.png')) else '_diff.jpg'
    return Image.open(os.path.join(SRC, base + ext)).convert('RGB').resize(size, Image.LANCZOS)

# ---------- compositing helpers (float RGBA canvases, optional horizontal wrap) ----------
def prep(part, length, angle, bright, tint=(0.8, 1.0, 0.72), flip=False):
    """Scale a cut-out so its longest side is `length` px, rotate, and colour it."""
    p = part.transpose(Image.FLIP_LEFT_RIGHT) if flip else part
    s = length / max(p.width, p.height)
    p = p.resize((max(1, int(p.width * s)), max(1, int(p.height * s))), Image.LANCZOS)
    p = p.rotate(angle, resample=Image.BICUBIC, expand=True)
    a = np.asarray(p).astype(np.float32) / 255
    a[:, :, 0] *= bright * tint[0]; a[:, :, 1] *= bright * tint[1]; a[:, :, 2] *= bright * tint[2]
    return a

def paste(canvas, a, cx, cy, wrap=True):
    """Alpha-composite float RGBA `a` centred at (cx, cy) onto canvas."""
    H, W = canvas.shape[:2]
    h, w = a.shape[:2]
    offs = (-W, 0, W) if wrap else (0,)
    for o in offs:
        x0 = int(cx - w / 2) + o; y0 = int(cy - h / 2)
        xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + w), min(H, y0 + h)
        if xa >= xb or ya >= yb: continue
        src = a[ya - y0:yb - y0, xa - x0:xb - x0]
        dst = canvas[ya:yb, xa:xb]
        sa = src[:, :, 3:4]
        dst[:, :, :3] = src[:, :, :3] * sa + dst[:, :, :3] * (1 - sa)
        dst[:, :, 3:4] = sa + dst[:, :, 3:4] * (1 - sa)

def save(canvas, name, hard_alpha=True):
    a = np.clip(canvas, 0, 1)
    if hard_alpha:                       # sprites/walls use 1-bit transparency, like Doom
        on = a[:, :, 3] > 0.5
        a[:, :, :3] = np.where(on[:, :, None], a[:, :, :3] / np.maximum(a[:, :, 3:4], 1e-3), 0)
        a[:, :, 3] = on
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name + '.png'))

def smooth_noise(n, rnd, step=8, amp=1.0):
    pts = [rnd.uniform(-amp, amp) for _ in range(n // step + 2)]
    out = []
    for i in range(n):
        k, f = divmod(i, step); f /= step; f = f * f * (3 - 2 * f)
        out.append(pts[k] * (1 - f) + pts[(k + 1) % (n // step)] * f)
    return out

# ---------- foliage walls ----------
def foliage_wall(name, sets, seed, height=1.5):
    rnd = random.Random(seed)
    H, W = int(TS * height), TS
    c = np.zeros((H, W, 4), np.float32)
    # jagged canopy line where solid foliage starts (row index), wraps horizontally
    line = [int(58 + 22 * v) for v in smooth_noise(W, rnd, 16)]
    under = np.zeros((H, W), bool)
    for x in range(W): under[line[x]:, x] = True
    c[under] = (0.012, 0.03, 0.016, 1.0)
    allp = [p for s in sets for p in leaves[s]]
    layers = [(0.12, 300, (14, 30)), (0.2, 240, (18, 40)), (0.32, 170, (22, 46)), (0.48, 95, (24, 52)), (0.66, 40, (26, 56))]
    for li, (br, n, (lo, hi)) in enumerate(layers):
        for _ in range(n):
            x = rnd.uniform(0, W)
            y = rnd.uniform(line[int(x) % W] - (4 if li < 2 else 30), H + 10)
            # leaves near the ground sit in shadow, upper ones catch some light
            lit = br * (0.5 + 0.7 * (1 - y / H)) * rnd.uniform(0.75, 1.2)
            a = prep(rnd.choice(allp), rnd.uniform(lo, hi), rnd.uniform(0, 360), lit, tint=(0.62, 0.95, 0.66), flip=rnd.random() < .5)
            paste(c, a, x, y)
    c[under, 3] = 1.0                       # below the canopy line the wall is solid
    save(c, name)

# ---------- trunks ----------
def trunk_wall(name, src, seed, height=2.4):
    rnd = random.Random(seed)
    H, W = int(TS * height), TS
    t = np.asarray(tex(src, (TS, TS))).astype(np.float32) / 255
    c = np.ones((H, W, 4), np.float32)
    for y in range(H): c[y, :, :3] = t[y % TS]
    c[:, :, :3] *= 0.85
    for y in range(H):                     # darker at the roots, fading up into the canopy
        k = 1.0
        if y > H - 40: k *= 0.55 + 0.45 * (H - y) / 40
        if y < 90: k *= 0.15 + 0.85 * (y / 90) ** 1.5
        c[y, :, :3] *= k
    x = rnd.uniform(20, 108)               # ivy climbing the trunk
    for y in range(H - 10, 40, -7):
        x += rnd.uniform(-5, 5)
        a = prep(rnd.choice(leaves['LeafSet029']), rnd.uniform(12, 20), rnd.uniform(0, 360), 0.55 * (0.4 + 0.6 * y / H))
        paste(c, a, x, y)
    save(c, name)

# ---------- sandbags ----------
def sandbags(name, seed):
    rnd = random.Random(seed)
    W = H = TS
    hes = np.asarray(tex('hessian_230', (512, 512)).resize((256, 256), Image.LANCZOS)).astype(np.float32) / 255
    hes = 0.62 + 0.38 * hes / max(1e-3, hes.mean())
    c = np.zeros((H, W, 4), np.float32); c[:, :, 3] = 1
    c[:, :, :3] = (0.09, 0.08, 0.05)
    rows, bw = 5, 44
    rh = H / rows
    for r in range(rows):
        off = (r % 2) * bw / 2 + rnd.uniform(-4, 4)
        for b in range(-1, W // bw + 2):
            x0 = b * bw + off; y0 = r * rh
            tint = np.array([0.5, 0.44, 0.3]) * np.array([rnd.uniform(0.95, 1.08), rnd.uniform(0.95, 1.05), rnd.uniform(0.85, 1.0)]) * rnd.uniform(0.8, 1.05)
            sag = rnd.uniform(-2, 2)
            for yy in range(int(y0), int(y0 + rh) + 1):
                if yy >= H: continue
                for xx0 in range(int(x0), int(x0 + bw)):
                    xx = xx0 % W
                    u = (xx0 - x0) / bw * 2 - 1; v = (yy - y0 - sag * (1 - u * u)) / rh * 2 - 1
                    d = u ** 4 + v ** 4                     # pillow shape
                    if d > 1: continue
                    nz = math.sqrt(max(0.0, 1 - d))
                    shade = 0.35 + 0.75 * max(0.0, nz * 0.8 - v * 0.35 - u * 0.15)
                    c[yy, xx, :3] = hes[yy % 256, xx % 256] * tint * shade
    save(c, name)

# ---------- log bunker ----------
def _logs_vertical(im):
    a = np.asarray(im.convert('L').resize((128, 128))).astype(np.float32)
    return np.abs(np.diff(a, axis=1)).mean() > np.abs(np.diff(a, axis=0)).mean()

def logs(name):
    t = Image.open(os.path.join(SRC, 'beam_wall_01_diff.jpg')).convert('RGB')
    if t.width < t.height or True:
        t = t.rotate(90, expand=True) if _logs_vertical(t) else t
    t = t.resize((TS, TS), Image.LANCZOS)
    a = np.asarray(t).astype(np.float32) / 255 * np.array([0.82, 0.74, 0.6])
    c = np.ones((TS, TS, 4), np.float32); c[:, :, :3] = a
    save(c, name)

def door(name, seed):
    rnd = random.Random(seed)
    t = np.asarray(tex('bamboo_wall', (TS, TS))).astype(np.float32) / 255
    c = np.ones((TS, TS, 4), np.float32); c[:, :, :3] = t * 0.9
    for y0 in (22, 96):                    # two lashed cross-bars
        for y in range(y0, y0 + 10):
            v = (y - y0) / 10 * 2 - 1
            sh = 0.5 + 0.6 * math.sqrt(max(0, 1 - v * v)) - 0.2 * v
            c[y, :, :3] = t[(y * 3) % TS, :, :][::-1] * np.array([0.9, 0.75, 0.55]) * sh
        for x in range(6, TS, 32):
            c[y0 - 2:y0 + 12, x:x + 3, :3] = (0.16, 0.12, 0.07)
    save(c, name)

# ---------- decoration sprites ----------
def fern(name, seed):
    rnd = random.Random(seed)
    W, H = 128, 88
    c = np.zeros((H, W, 4), np.float32)
    fr = leaves['LeafSet019']
    angs = sorted([rnd.uniform(-80, 80) for _ in range(16)], key=abs, reverse=True)   # outer fronds first
    for ang in angs:
        ln = rnd.uniform(44, 70) * (1 - abs(ang) / 260)
        a = prep(rnd.choice(fr), ln, 0, rnd.uniform(0.32, 0.7) * (0.7 + 0.3 * (1 - abs(ang) / 80)), tint=(0.6, 0.95, 0.62))
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')
        if im.width > im.height: im = im.rotate(90, expand=True)          # frond points up
        im = im.rotate(-ang, expand=True, resample=Image.BICUBIC)         # lean outwards
        a2 = np.asarray(im).astype(np.float32) / 255
        th = math.radians(ang)
        paste(c, a2, W / 2 + math.sin(th) * ln * 0.5, H - 2 - math.cos(th) * ln * 0.5, wrap=False)
    save(c, name)

def broadleaf(name, seed):
    rnd = random.Random(seed)
    W, H = 128, 128
    c = np.zeros((H, W, 4), np.float32)
    parts = leaves['LeafSet018'] + leaves['LeafSet025'] + leaves['LeafSet022']
    for i in range(22):
        ang = rnd.uniform(-65, 65); th = math.radians(ang)
        ln = rnd.uniform(26, 50); r = rnd.uniform(25, 75)
        x, y = W / 2 + math.sin(th) * r * 0.75, H - math.cos(th) * r * 1.05
        for k in range(int(r / 4)):         # stem
            f = k / (r / 4)
            sx, sy = W / 2 + math.sin(th) * r * 0.75 * f, H - math.cos(th) * r * 1.05 * f
            if 0 <= int(sy) < H and 0 <= int(sx) < W: c[int(sy), int(sx)] = (0.12, 0.2, 0.08, 1)
        a = prep(rnd.choice(parts), ln, -ang + rnd.uniform(-30, 30), rnd.uniform(0.4, 0.95) * (0.6 + 0.4 * i / 22))
        paste(c, a, x, y, wrap=False)
    save(c, name)

def tuft(name, seed):
    rnd = random.Random(seed)
    W, H = 96, 56
    c = np.zeros((H, W, 4), np.float32)
    parts = leaves['Foliage001'] + leaves['Foliage006']
    for i in range(44):
        ang = rnd.uniform(-35, 35)
        a = prep(rnd.choice(parts), rnd.uniform(34, 56), 0, rnd.uniform(0.35, 0.8))
        im = Image.fromarray((a * 255).astype(np.uint8), 'RGBA')
        if im.width > im.height: im = im.rotate(90, expand=True)
        im = im.rotate(-ang, expand=True, resample=Image.BICUBIC)
        a2 = np.asarray(im).astype(np.float32) / 255
        paste(c, a2, W / 2 + rnd.uniform(-22, 22) + math.sin(math.radians(ang)) * 14, H - a2.shape[0] / 2 + 4, wrap=False)
    save(c, name)

def vine(name, seed):
    rnd = random.Random(seed)
    W, H = 56, 200
    c = np.zeros((H, W, 4), np.float32)
    for strand in range(3):
        x = W / 2 + rnd.uniform(-14, 14); ln = rnd.uniform(110, 195)
        y = 0
        while y < ln:
            xi = int(x + math.sin(y * 0.05 + strand) * 4)
            if 0 <= xi < W: c[int(y), max(0, xi - 1):xi + 1] = (0.14, 0.17, 0.08, 1)
            if rnd.random() < 0.28:
                a = prep(rnd.choice(leaves['LeafSet029'] + leaves['LeafSet024']), rnd.uniform(9, 17), rnd.uniform(0, 360), rnd.uniform(0.4, 0.8))
                paste(c, a, xi + rnd.uniform(-4, 4), y, wrap=False)
            y += 1
    save(c, name)

def bamboo(name, seed):
    rnd = random.Random(seed)
    W, H = 128, 288
    c = np.zeros((H, W, 4), np.float32)
    bt = np.asarray(tex('Bamboo002C', (64, 512))).astype(np.float32) / 255
    culms = sorted([(rnd.uniform(18, 110), rnd.uniform(5, 9), rnd.uniform(170, 285), rnd.uniform(-0.12, 0.12)) for _ in range(9)], key=lambda q: -q[1])
    for (x0, r, h, lean) in culms:
        for y in range(H - int(h), H):
            cx = x0 + (H - y) * lean
            for x in range(int(cx - r), int(cx + r) + 1):
                if not 0 <= x < W: continue
                u = (x - cx) / r
                if abs(u) > 1: continue
                sh = 0.35 + 0.75 * math.sqrt(1 - u * u) - 0.25 * u
                node = 0.72 if (y % 37) < 2 else (1.08 if (y % 37) < 4 else 1.0)
                c[y, x, :3] = bt[y % 512, int((u + 1) * 31.5)] * sh * node * np.array([0.85, 0.95, 0.65])
                c[y, x, 3] = 1
        top = H - h                          # leaf sprays at the top of each culm
        for k in range(7):
            a = prep(rnd.choice(leaves['LeafSet022']), rnd.uniform(18, 30), rnd.uniform(0, 360), rnd.uniform(0.4, 0.8))
            paste(c, a, x0 + (h) * lean + rnd.uniform(-16, 16), top + rnd.uniform(0, 40), wrap=False)
    save(c, name)

def brush(name, sets, seed, W=160, H=104):
    """A dense clump of undergrowth: a ragged dome of leaves, dark at the base and inside."""
    rnd = random.Random(seed)
    c = np.zeros((H, W, 4), np.float32)
    allp = [p for s in sets for p in leaves[s]]
    # silhouette: a lumpy dome, several overlapping humps
    humps = []
    for _ in range(4):
        r = rnd.uniform(0.2, 0.34) * W
        humps.append((rnd.uniform(r + 14, W - r - 14), rnd.uniform(0.45, 0.82) * H, r))
    def inside(x, y):
        return any(((x - hx) / r) ** 2 + ((y - (H - 2)) / (hy)) ** 2 <= 1 for hx, hy, r in humps)
    layers = [(0.14, 420, (12, 26)), (0.24, 300, (14, 32)), (0.38, 190, (16, 36)), (0.55, 90, (18, 40))]
    for br, n, (lo, hi) in layers:
        k = 0
        while k < n:
            x, y = rnd.uniform(0, W), rnd.uniform(0, H)
            if not inside(x, y): continue
            lit = br * (0.55 + 0.6 * (1 - y / H)) * rnd.uniform(0.75, 1.2)
            a = prep(rnd.choice(allp), rnd.uniform(lo, hi), rnd.uniform(0, 360), lit, tint=(0.62, 0.95, 0.66), flip=rnd.random() < .5)
            paste(c, a, x, y, wrap=False); k += 1
    # solid dark core so the clump never looks hollow
    core = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            if inside(x * 1.0, y * 1.0) and all(inside(x + dx, y + dy) for dx, dy in ((9, 0), (-9, 0), (0, -9))):
                core[y, x] = True
    c[core & (c[:, :, 3] < 0.5)] = (0.012, 0.03, 0.016, 1.0)
    save(c, name)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    leaves = {}
    for s in ['LeafSet004', 'LeafSet018', 'LeafSet019', 'LeafSet022', 'LeafSet023', 'LeafSet024', 'LeafSet025', 'LeafSet029', 'Foliage001', 'Foliage006']:
        leaves[s] = extract_parts(s, min_area=300 if s.startswith('Foliage') else 900)
        print(s, len(leaves[s]), 'parts', flush=True)
    foliage_wall('wall_foliage0', ['LeafSet004', 'LeafSet023', 'LeafSet024'], 1)
    foliage_wall('wall_foliage1', ['LeafSet025', 'LeafSet018', 'LeafSet004'], 2)
    foliage_wall('wall_foliage2', ['LeafSet022', 'LeafSet019', 'LeafSet024'], 3)
    foliage_wall('wall_foliage3', ['LeafSet029', 'LeafSet004', 'LeafSet025'], 4)
    trunk_wall('wall_trunk0', 'Bark016', 5)
    trunk_wall('wall_trunk1', 'jolcham_oak_bark_01', 6)
    sandbags('wall_sandbag', 7)
    logs('wall_log')
    door('wall_door', 8)
    fern('deco_fern0', 9); fern('deco_fern1', 10)
    broadleaf('deco_broadleaf0', 11); broadleaf('deco_broadleaf1', 12)
    tuft('deco_tuft0', 13); tuft('deco_tuft1', 14)
    vine('deco_vine0', 15); vine('deco_vine1', 16)
    bamboo('deco_bamboo', 17)
    brush('deco_brush0', ['LeafSet004', 'LeafSet023', 'LeafSet024'], 18)
    brush('deco_brush1', ['LeafSet025', 'LeafSet018', 'LeafSet019'], 19)
    brush('deco_brush2', ['LeafSet022', 'LeafSet029', 'LeafSet004'], 20)
    print('textures + decorations written to', OUT)
