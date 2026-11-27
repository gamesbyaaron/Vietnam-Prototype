# Masher-3D art pipeline

Everything in `art/` is built by these scripts. You only need them to change the art; the game itself just loads `art/`.

## Setup (once)

```sh
pip install -r tools/requirements.txt         # Pillow, numpy, scipy
cd tools && npm install && cd ..              # three.js for the 3D renders
# Playwright with Chromium is also needed for the renders (npm i -g playwright && npx playwright install chromium)
```

## Rebuild all art

```sh
python3 tools/fetch_sources.py     # download the CC0 photos in tools/sources.json into tools/_src/
python3 tools/build_textures.py    # walls + plants from the photos      -> tools/_build/raw/
node tools/render_models.js        # soldier, M16, pickups, hatch (3D)   -> tools/_build/raw/
python3 tools/finalize.py          # grade, palette, sprite sheet         -> art/ + art/manifest.json
```

| Step | What it does |
|---|---|
| `fetch_sources.py` | Downloads leaf atlases, bark, logs, sacking, bamboo and mud photos. All CC0, listed with their use in `sources.json`. |
| `build_textures.py` | Cuts single leaves out of the photo atlases and layers them (dark at the back, lighter at the front) into foliage walls with ragged tops. Also makes trunks, sandbags, log walls, the door, ferns, broadleaf plants, grass, vines and bamboo. 128 px = one map tile. |
| `models.html` + `render_models.js` | Builds simple 3D models in three.js, poses them and renders each frame in headless Chromium. Arms are placed with a small IK solver so the hands stay on the rifle in every pose. Open `models.html` through a local server (`python3 -m http.server -d tools`) to look at the models. |
| `finalize.py` | Applies the colour grade, downsamples, builds one shared 255-colour palette, snaps everything to it, assembles the soldier sheet (8 rotations x 8 poses + 4 death frames) and writes `art/manifest.json`. |

## Bringing in outside art (AI images, an artist, photos of a model)

`tools/convert.py` makes any image match the rest: removes a plain background, trims, fits it to the size of the art it replaces, applies the colour grade and snaps it to the palette.

```sh
python3 tools/convert.py my_medkit.png pickup_health
python3 tools/convert.py vc_front.png enemy --frame idle 0     # one cell of the soldier sheet (rotation 0 = facing you)
python3 tools/convert.py vc_dead3.png enemy --frame death3 0
python3 tools/convert.py bark_photo.jpg wall_trunk0 --wall      # wall texture: no background removal
```

Rotations go 0-7 in 45 degree steps, counter-clockwise seen from above, 0 facing the camera. Re-running `finalize.py` rebuilds everything from `tools/_build/raw/` and overwrites converted art, so keep your source images.

## Tuning the look

- Colour grade: `grade()` in `artlib.py`.
- Foliage density, depth and how ragged the tops are: `foliage_wall()` in `build_textures.py`.
- Soldier proportions, clothing and poses: `buildVC()` and `POSES` in `models.html`.
- In-game lighting and fog: the `CONFIG` block at the top of `index.html`.
