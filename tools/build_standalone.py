#!/usr/bin/env python3
"""Pack index.html and everything in art/ into one self-contained file that runs
offline by double-clicking it (no web server needed).

  python3 tools/build_standalone.py            -> dist/Masher-3D.html"""
import base64, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, 'art')

def main():
    man = json.load(open(os.path.join(ART, 'manifest.json')))
    files = {}
    for f in sorted(os.listdir(ART)):
        if f.endswith('.png'):
            files[f] = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(ART, f), 'rb').read()).decode()
    emb = json.dumps({'manifest': man, 'files': files}, separators=(',', ':'))
    html = open(os.path.join(ROOT, 'index.html')).read()
    marker = "<script>\n'use strict';"
    assert marker in html, 'index.html layout changed'
    html = html.replace(marker, '<script>window.EMBEDDED_ART=' + emb + ';</script>\n' + marker, 1)
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    out = os.path.join(ROOT, 'dist', 'Masher-3D.html')
    open(out, 'w').write(html)
    print(f'wrote {out} ({os.path.getsize(out) / 1e6:.1f} MB, {len(files)} images)')

if __name__ == '__main__':
    main()
