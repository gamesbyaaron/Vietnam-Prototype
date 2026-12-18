# Highland Clearing: art style test

A walk-around box map (about 40 x 40 m) for trying the daylight retro look, separate from the
main game. Nothing here changes the jungle maze in the repo root.

**Look:** Quake-style rock and terrain (real 3D, flat-shaded terraced limestone, boulders, hills)
plus Doom-style sprites (trees, palms, bamboo, banana plants, ferns, grass, soldiers, pickups),
rendered at 480x270 and snapped to one 255-colour palette by a post-process shader, with crisp
pixel upscaling. Hazy daylight, misty karst mountains, red laterite trail.

**Layout:** cliffs and a cascading waterfall to the north, bamboo grove east, dense jungle and a
fallen log south (you start here), VC camp edge west (sandbags, log bunker, thatched hut, fence).
The south, east and west edges alternate between low mossy rock banks with trees on and behind them
(headlands jut into the clearing, dips show the trees behind) and pure tree lines that come right
down to the ground (south around the trail, the middle of the bamboo grove, behind the camp).
Banyan tree in the middle. Three posed riflemen and one dead one; walk around them to see the
8 directions.

**Controls:** WASD + mouse (click to capture), Space/click fires (flash only). Touch: left thumb
moves, drag right half to turn, FIRE button.

**Run it:** serve the repo (`python3 -m http.server`) and open `/artstyle/`. three.js is in
`vendor/` (MIT), so it works offline.

**Rebuild the art:**
```sh
python3 tools/fetch_sources.py                              # main game sources
python3 tools/fetch_sources.py tools/artstyle/sources.json  # rock, grass, moss, leaf litter, red earth, thatch
python3 tools/build_textures.py && node tools/render_models.js && python3 tools/finalize.py   # soldier, gun, pickups
python3 tools/artstyle/build_art.py                         # -> artstyle/art/
```
Tuning: lighting, fog and dither are in `CONFIG` at the top of `index.html`; placement of every
object is in `buildCamp()` / `buildVegetation()`; colour treatment of each texture and sprite is
in `tools/artstyle/build_art.py`.
