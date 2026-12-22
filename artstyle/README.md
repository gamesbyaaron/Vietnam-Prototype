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

## Ia Drang (`iadrang.html`)

A map built from a layout sketch in the same style: LZ X-Ray, November 1965. An 18 x 75 m lane of
dry-season grass and red earth, boxed in by scrub-forest tree lines on both sides and the south end.
The north end is a tree line (enemies will come out of it, through two trail openings) flanked by
raised rock shoulders and cliffs that take the corners and run a little way down each side, with
forest and the Chu Pong massif behind. Two more spawns sit in the front corners, one on each side
wall facing each other: the same tree line with two trail openings, flanked by the corner rock and a
rock shoulder. A UH-1D Huey sits on the LZ at the south end
with crates beside it; you start just north of it, facing the draw. The lane is forest: about 55 trees spread evenly
(four big-trunked banyans for cover), at least 2 m between trunks, with an open clearing across the
whole lane around the Huey and the start (about 13 m of open ground ahead of you before the trees)
and clear ground in front of every trail opening.

**Gameplay:** five waves of 24, 32, 40, 48 and 56 enemies, coming out in bursts that double (1, 2, 4, 8,
then 8 at a time) with 2 s between bursts; wave 1 starts at a burst of 1, wave 2 at 2, wave 3 at 4,
waves 4-5 at 8 (`CONFIG.burstStart`, `burstMax`, `burstPause`). Bursts of 1-2 come from the north
spawn; bursts of 3 or more are split as evenly as possible across all three spawns (rotating which
gets the smaller share), alternating between each spawn's two openings. The mix shifts from melee to rifles: rushers to
riflemen 2:1 in wave 1, then 1:1, 1:2, 1:3 and 1:4 (`CONFIG.waves`, `CONFIG.meleeRatio`). They spawn behind the north tree line, come
out through the two trail openings, fan out down the lane and alternate between advancing and
stopping to shoot. Your M16 fires on its own whenever the reticle is over an enemy you can see
(the reticle turns red); Fire/Space/click still fire manually. Riflemen take 4 hits and rushers 3 (190 / 140 health vs 50 per shot); riflemen hit for 3-7
and miss more at range. Trees, rock and the Huey block shots both ways. Walk to the crates
by the Huey to refill ammo; medkits by the Huey and dropped by 30% of kills. Hold all five waves
to win. Machete rushers (bare-headed, red headband) are in every wave (16, 16, 13, 12, 11): they sprint
straight at you at 7.8 m/s, a little slower than you run (8.5; riflemen walk at 3.8), and swing for 12-18 when in reach,
so you can back away while turning to shoot. Tuning (waves, damage, accuracy, auto-fire on/off) is in `CONFIG` at the top of the page.

Open `/artstyle/iadrang.html`. Layout lives in `heightAt()`/the edge functions and `buildLZ()`;
the baked ground and elephant grass come from `tools/artstyle/build_art.py` (`ground_iadrang`, `egrass`).

## Version launcher

`python3 tools/artstyle/build_versions.py <out_dir>` builds a start menu taken from git history. It opens on a choice of map, each with its own list of versions:

- **The Lane** (`artstyle/iadrang.html`, v1–v20)
- **Windows** (`artstyle/windows.html`, v1–v3): a square clearing walled in by forest and cliffs, with three gaps ("windows") looking down wide open approaches to the spawns. Same gameplay as the lane; you can't leave the clearing, the enemies come in. Its ground is painted at load time rather than baked.
- **The Push** (`artstyle/push.html`, v1–v9): starts as the lane for waves 1–3 (riflemen and rushers only; from v7 its south end is 8 m wider, with the Huey turned side-on in the middle so you can loop round it and the crates in the south-west corner; from v8 it is 10 m shorter, `LANE_CUT`, `oz()`/`wz()`). After wave 3 an air strike and mortars blow the north tree line open into the old LZ (70 × 54 m: a termite-mound island to loop round, two see-through hedgerows, a sandbag ring, four windows), where RPG gunners join for waves 4–6. After wave 6 a second strike blows the middle of its north tree line open into the creek (52 × 48 m: a dry creek bed with five crossings: from west to east a trail hard against the wall, a block of tree line over the creek, two fallen logs, low brush, a plank footbridge, low brush, a ford, another tree block, and a trail against the east wall (`CREEK_TREES`; each crossing about 5 m wide); its side spawns sit in its top corners facing each other, like the lane's), where grenadiers join for waves 7–9. (Up to v8 the creek came second and the old LZ last; v9 swapped them. In the code the creek is still `AREA_B`/`EB`/`pastB` and the old LZ `AREA_C`/`EC`/`pastC`; gate 0 opens C, gate 1 opens B.) After that it never ends. The first wave of each new area brings its new enemy in at 2:1. Breaks: 5 s in the lane, 12 s with each air strike, 8 s in the second area, 10 s in the third and after. Rushers start at 5 m/s and get 0.32 m/s faster each wave, full speed (9.2) by wave 14. Every spawn in the old LZ and the creek is built like the lane's: a short stretch of tree line holding the openings, with cliffs either side (`SPAWN_WALLS` / `spawnRock()`). Every area's spawns stay live, but each only sends the enemies its area started with (lane: riflemen and rushers; second area: those plus RPG gunners; third: those plus grenadiers). At most 12 enemies alive at once. The old LZ and the creek each have an ammo crate and a medkit that come back 15 s after use. Enemies follow a walk map over all three areas when the straight way to you is blocked. Made from `iadrang.html` by a script; layout in `heightAt()`/`pastEdge()` and `buildPush()`.

Riflemen wear grey from Push v3 on (re-rendered with `node tools/render_models.js --vc`, then `tools/artstyle/build_art.py`), so they're easy to tell from the black-clad rushers.

Each version can be played with enemies, or without them (`#noenemies`). Lane versions 1–2 had no gameplay, so they only offer "Walk around". New versions go in `VERSIONS` / `WINDOWS_VERSIONS` / `PUSH_VERSIONS` in `build_versions.py`.
