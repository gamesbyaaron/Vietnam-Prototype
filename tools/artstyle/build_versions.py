#!/usr/bin/env python3
"""Build the Ia Drang version launcher: a menu page plus every saved version of each map, each run
from its own commit's code and art, so it plays exactly as it did. The menu opens on a choice of map
(the lane, the windows), each with its own list of versions.

  python3 tools/artstyle/build_versions.py OUT_DIR

OUT_DIR/index.html          the menu (versions_menu.html)
OUT_DIR/vN/index.html       lane version N (windows map: OUT_DIR/wN/), patched to load shared assets, optional '#noenemies'
OUT_DIR/vN/manifest.json    that version's art manifest
OUT_DIR/assets/<hash>.png   every art file, stored once even when versions share it
OUT_DIR/vendor/three.min.js
OUT_DIR/pause.js            the pause button every version loads"""
import hashlib, io, json, os, subprocess, sys, tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VERSIONS = [  # (commit, title, has gameplay)
    ('57c2cdb', 'Layout only: posed riflemen in the rock draw', False),
    ('6381fb1', 'North end becomes a tree line with rock shoulders', False),
    ('2dc2a76', 'Gameplay: five waves and auto-fire', True),
    ('fe86502', 'Machete rushers join the waves', True),
    ('9409ef4', 'Longer waves, melee-heavy first', True),
    ('7c04e92', 'Tougher enemies, doubling spawn bursts', True),
    ('d2ecfeb', 'Two corner spawns on the flanks', True),
    ('de95665', 'Groves of trees instead of termite mounds', True),
    ('24a6ef6', 'Dense, evenly spread forest', True),
    ('4f415cf', 'Longer, narrower lane with a clearing at the start', True),
    ('66d259f', 'Narrow central path through the forest', True),
    ('aceb6e5', 'Huey side-on with room to loop round it, wider clearing and path', True),
    ('1487bd5', 'Straight open path from the clearing to the central spawn', True),
    ('aa50916', 'Shorter lane (58 m), max 14 enemies alive at once', True),
    ('b2e0bfe', 'Termite mounds, sandbags, slower rushers, 1:1 waves', True),
    ('5c44865', 'Version 7 map with the sandbags, side-on Huey and a few trees', True),
    ('7fb2690', 'Version 7 map, current gameplay, rushers at 9.2', True),
    ('1e767f3', 'RPG gunners and grenadiers, six waves, replay', True),
    ('3688461', 'Bodies sink away, tan RPG gunners, green grenadiers, save/load replays', True),
    ('d237ed1', 'RPG gunners and grenadiers sidestep after each attack', True),
]
WINDOWS_VERSIONS = [  # the windows map (artstyle/windows.html): (commit, title, has gameplay)
    ('4392e1f', 'Square clearing with three windows onto wide approaches', True),
    ('115c92d', 'Narrower windows crowded with brush; fixed spawning stuck in the sandbags', True),
    ('73a3fc5', 'Fix: enemies no longer get stuck behind the Huey (they path round obstacles)', True),
]
PUSH_VERSIONS = [  # the push mode (artstyle/push.html): (commit, title, has gameplay)
    ('703afbd', 'The lane, then the creek (wave 6) and the old LZ (wave 11), then endless', True),
    ('e6a5de4', 'Rushers start slow (6 m/s) and speed up each wave to full speed in C', True),
    ('502dff3', '3 waves per area, longer breaks once pushed on, riflemen in grey', True),
    ('ffe73ec', '12 alive at most, each spawn sends only its area\'s enemies, rushers speed up slower', True),
    ('54aba8f', 'Centre footbridge over the creek, B side spawns in its top corners, cliff-framed spawns, rushers start at 5', True),
    ('f702594', 'Five creek crossings: trails at both walls, tree line over the outer creek', True),
    ('90e838c', 'Side-on Huey with room to loop round it, no wreck in B, wider creek crossings', True),
    ('6c16a16', 'Lane 10 m shorter, creek area 10 m longer', True),
    ('7f11954', 'Old LZ second, creek last', True),
]
MAPS = [  # (id, menu name, blurb, source file, folder prefix, versions)
    ('lane', 'The Lane', 'A long lane through the scrub forest: they come from the tree line ahead and the corners on both flanks.', 'artstyle/iadrang.html', 'v', VERSIONS),
    ('windows', 'Windows', 'A square clearing walled in by forest and cliffs: they come across open ground to three gaps in the walls.', 'artstyle/windows.html', 'w', WINDOWS_VERSIONS),
    ('push', 'The Push', 'Hold the lane, then air strikes blow the tree line open and you push north into bigger areas with more ways in. After wave 15 it never ends.', 'artstyle/push.html', 'p', PUSH_VERSIONS),
]

def git(*a): return subprocess.run(['git', '-C', ROOT, *a], check=True, capture_output=True).stdout

def patch(html, art_map):
    inject = ("'use strict';\nconst ART_MAP = " + json.dumps(art_map, separators=(',', ':')) + ";\n"
              "function ART_URL(f) { return '../assets/' + (ART_MAP[f] || f); }\n"
              "const NO_ENEMIES = location.hash === '#noenemies';   // launched from the menu without enemies\n")
    reps = [("<script src=\"vendor/three.min.js\"></script>", "<script src=\"../vendor/three.min.js\"></script>"),
            ("'use strict';", inject),
            ("loader.load('art/' + file,", "loader.load(ART_URL(file),"),
            ("fetch('art/manifest.json')", "fetch('manifest.json')"),
            ("im.src = 'art/' + M.weapon[k]", "im.src = ART_URL(M.weapon[k])")]
    for a, b in reps:
        assert html.count(a) >= 1, a
        html = html.replace(a, b, 1)
    # the shared pause button: versions from before it existed get it added
    if '<script src="pause.js"></script>' in html: html = html.replace('<script src="pause.js"></script>', '<script src="../pause.js"></script>', 1)
    else: html = html.replace('<script src="../vendor/three.min.js"></script>', '<script src="../pause.js"></script>\n<script src="../vendor/three.min.js"></script>', 1)
    assert '../pause.js' in html
    if 'function updateWaves(dt) {' in html:
        html = html.replace('function updateWaves(dt) {', 'function updateWaves(dt) {\n  if (NO_ENEMIES) return;', 1)
    assert "'art/" not in html
    return html

def main():
    out = sys.argv[1]
    os.makedirs(os.path.join(out, 'assets'), exist_ok=True); os.makedirs(os.path.join(out, 'vendor'), exist_ok=True)
    open(os.path.join(out, 'vendor', 'three.min.js'), 'wb').write(git('show', 'HEAD:artstyle/vendor/three.min.js'))
    open(os.path.join(out, 'pause.js'), 'wb').write(git('show', 'HEAD:artstyle/pause.js'))
    maps, total = [], 0
    for map_id, map_name, blurb, src, prefix, versions in MAPS:
      menu = []
      for n, (commit, title, play) in enumerate(versions, 1):
          tar = tarfile.open(fileobj=io.BytesIO(git('archive', commit, 'artstyle/art')))
          art_map, manifest = {}, None
          for m in tar.getmembers():
              if not m.isfile(): continue
              name, data = os.path.basename(m.name), tar.extractfile(m).read()
              if name == 'manifest.json': manifest = data; continue
              h = hashlib.sha1(data).hexdigest()[:12] + os.path.splitext(name)[1]
              p = os.path.join(out, 'assets', h)
              if not os.path.exists(p): open(p, 'wb').write(data)
              art_map[name] = h
          d = os.path.join(out, f'{prefix}{n}'); os.makedirs(d, exist_ok=True)
          open(os.path.join(d, 'manifest.json'), 'wb').write(manifest)
          html = git('show', f'{commit}:{src}').decode()
          open(os.path.join(d, 'index.html'), 'w').write(patch(html, art_map))
          menu.append({'n': n, 'dir': f'{prefix}{n}', 'title': title, 'play': play, 'commit': commit})
      maps.append({'id': map_id, 'name': map_name, 'blurb': blurb, 'versions': menu}); total += len(menu)
    page = open(os.path.join(ROOT, 'tools', 'artstyle', 'versions_menu.html')).read()
    open(os.path.join(out, 'index.html'), 'w').write(page.replace('/*MAPS*/[]', json.dumps(maps)))
    n_assets = len(os.listdir(os.path.join(out, 'assets')))
    print(f'{total} versions in {len(MAPS)} maps, {n_assets} unique art files -> {out}')

if __name__ == '__main__':
    main()
