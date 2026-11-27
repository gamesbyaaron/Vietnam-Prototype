# Vietnam-Prototype

Masher-3D (Prototype)

A throwaway Wolfenstein 3D-style raycaster set in Vietnam, 1966. It's a design-feel prototype and isn't part of the Unreal project. No code or assets carry over.

The one question this answers

Does fast, flat, boomer-shooter movement and combat read well in a jungle/Vietnam setting?

That's the only goal. If a feature doesn't help answer it, it's out of scope.

Tech

• The game is index.html (inline JS, canvas 2D) plus the art/ folder. No build step to play, no dependencies, no frameworks. The art is made by the scripts in tools/ (see tools/README.md); you only run those to change the art.
• Classic grid raycaster (DDA), 480×270 (16:9) internal resolution scaled up, nearest-neighbor. Walls can be taller than a tile (foliage 1.5, trunks 2.4) and foliage tops are see-through, so the jungle towers over you. This is drawing only: gameplay is still flat.
• Primary target: phone browser (Android Chrome), landscape. Desktop is secondary, for testing only.
• Hosted on GitHub Pages from this repo so it can be opened on the phone via URL.
• Fullscreen + landscape lock on first tap (where the browser allows); show a "rotate your phone" overlay in portrait.
• Must hold 60fps on a mid-range phone: low internal resolution, 8-bit palette textures shaded through precomputed light tables (like Doom), no per-frame allocations. If a phone struggles, lower CONFIG.maxWallHits or CONFIG.decorDensity.

Scope (v1, and the hard stop)

• Setting: deep jungle, Vietnam, 1966. No village, no civilization, just triple-canopy jungle with a hidden VC base camp at the end.
• Map: one hand-authored grid, roughly 32×32. Dense foliage walls form a maze of narrow trails that open into small clearings (the "rooms"). Wall types: dense foliage (main), thick tree trunk/rock (landmarks), and sandbag/log bunker (base camp only). The final section is the base camp, with a few log bunkers whose doors are sliding entrances. Exit is a tunnel hatch inside the camp.
• Player controls (touch, primary): left-thumb virtual joystick to move/strafe, drag on the right half of the screen to turn, a large fire button bottom-right, a "use" button for doors/push-walls (or auto-open doors on contact). Multi-touch so you can move, turn, and fire at once. Buttons sized for thumbs, semi-transparent.
• Player controls (desktop, testing): WASD, arrows/mouse to turn, Space/click to fire, E to use.
• Wall collision. Health and ammo.
• Weapon: one M16, hitscan, with a simple muzzle flash and recoil bob.
• Enemy: one type (VC rifleman), billboard sprite. States: idle → alert on sight or sound → chase → shoot (hitscan with an accuracy roll) → dead.
• Pickups: health and ammo.
• HUD: health, ammo, and a weapon sprite at the bottom.
• Win/lose: reach the exit tile, or die. Show a restart prompt.

Art

Target: Doom / Blood-era quality, made the way those games were made.
• Walls and plants: CC0 photos (ambientCG, Poly Haven) cut up and layered by tools/build_textures.py. Four foliage wall variants with ragged see-through tops, mossy tree trunks, sandbags, log bunker walls, a bamboo door.
• Organic walls: foliage surfaces bulge in and out and outside corners are rounded off (drawing only; collision is still the grid). Tree trunks are round, with round collision, and seal wall lines.
• Trail decoration: undergrowth clumps line every trail edge and inside corner, plus ferns, broadleaf plants, grass tufts, bamboo clumps and hanging vines (all non-blocking).
• Enemy, M16, pickups and exit hatch: simple 3D models posed and rendered from 8 angles by tools/models.html, the way id photographed clay models. The soldier has idle, 4-frame walk, aim, fire, pain and a 4-frame death.
• Everything shares one 255-colour palette and a warm, slightly faded colour grade so it reads as one world.
• Lighting: distance fog to dark green, darker trails and brighter clearings, darker north/south faces, the muzzle flash lights up the jungle around you, and a vignette.
• Flat-color floor and ceiling (dithered gradients): dark mud-brown ground, near-black green canopy. No floor casting.
• To swap in your own art, run it through tools/convert.py (keeps the palette and style), or drop a PNG with the same name as a file in art/ into /sprites/ to override it at runtime.

Feel targets

• Movement is fast (Wolf3D speed or a bit faster), with no acceleration lag.
• Enemies are dangerous in groups but individually fragile.
• Heavy, short-range distance fog (fading to dark green) to sell the canopy and keep sightlines short. Enemies should appear out of the murk at close range.

Explicitly out of scope

Multiple weapons, multiple enemy types, sound beyond optional beeps, save/load, menus, level editor, gyro aiming, gamepad support, floor/ceiling textures, vertical look, height variation, polish.

Workflow / budget

• Round 1: build the full v1 in one pass.
• Rounds 2–3: fix bugs and feel issues I report after playing.
• Round 4 (optional): one tuning pass (speed, fire rate, enemy count/placement).
• Then stop. If it still feels wrong after round 3, the problem is the design, not the code.

Code guidelines

• Keep tunables in one CONFIG object at the top (speeds, damage, FOV, enemy stats, fog distance).
• Keep the map as an editable 2D array literal near the top.
• Keep logic in small, clearly named functions (castRays, updateEnemies, drawSprites, drawHUD) so fixes don't require re-reading the whole file.
Play it

• Android app: every push builds an APK and publishes it under Releases as "Latest build (commit)". On the phone, open the latest release, download the .apk and open it (allow installing unknown apps if asked). Each build installs over the last one.
• Any browser: the same release has Masher-3D.html, the whole game in one file; it runs offline. dist/Masher-3D.html in the repo is the same file (rebuild with python3 tools/build_standalone.py).
• The Android app is a thin full-screen WebView in android/ around that file. Builds are signed with android/prototype.keystore, a deliberately public prototype key. To sign with a private key instead, add the repo secrets KEYSTORE_BASE64, KEYSTORE_PASSWORD, KEY_ALIAS and KEY_PASSWORD (phones will need one uninstall when the key changes).
