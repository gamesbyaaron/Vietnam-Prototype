#!/usr/bin/env python3
"""Download the CC0 source photos listed in tools/sources.json (or the JSON file given) into tools/_src/.

ambientCG: 2K PNG set (Color, Opacity where present).  Poly Haven: 1k diffuse JPG.
Safe to re-run: files already present are skipped."""
import io, json, os, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '_src')
UA = {'User-Agent': 'masher3d-art-pipeline'}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()

def main():
    os.makedirs(SRC, exist_ok=True)
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'sources.json')
    cfg = json.load(open(cfg_path))
    for aid in cfg['ambientcg']:
        out = os.path.join(SRC, aid + '_Color.png')
        if os.path.exists(out):
            continue
        print('ambientCG', aid, flush=True)
        z = zipfile.ZipFile(io.BytesIO(get('https://ambientcg.com/get?file=%s_2K-PNG.zip' % aid)))
        for n in z.namelist():
            for kind in ('Color', 'Opacity'):
                if n.endswith('_%s.png' % kind):
                    open(os.path.join(SRC, '%s_%s.png' % (aid, kind)), 'wb').write(z.read(n))
    for pid in cfg.get('polyhaven', {}):
        out = os.path.join(SRC, pid + '_diff.jpg')
        if os.path.exists(out):
            continue
        print('Poly Haven', pid, flush=True)
        files = json.loads(get('https://api.polyhaven.com/files/' + pid))
        open(out, 'wb').write(get(files['Diffuse']['1k']['jpg']['url']))
    print('sources ready in', SRC)

if __name__ == '__main__':
    sys.exit(main())
