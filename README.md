# Vietnam-Prototype

Masher-3D (Prototype)

A throwaway Wolfenstein 3D-style raycaster set in Vietnam, 1966. It's a design-feel prototype and isn't part of the Unreal project. No code or assets carry over.

The one question this answers

Does fast, flat, boomer-shooter movement and combat read well in a jungle/Vietnam setting?

That's the only goal. If a feature doesn't help answer it, it's out of scope.

Tech

• One file: index.html with inline JS and canvas 2D. No build step, no dependencies, no frameworks.
• Classic grid raycaster (DDA), 320×200 internal resolution scaled up, nearest-neighbor.
• Primary target: phone browser (Android Chrome), landscape. Desktop is secondary, for testing only.
• Hosted on GitHub Pages from this repo so it can be opened on the phone via URL.
• Fullscreen + landscape lock on first tap (where the browser allows); show a "rotate your phone" overlay in portrait.
• Must hold 60fps on a mid-range phone: low internal resolution, precomputed textures, no per-frame allocations.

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

• Procedural textures generated in code: 2–3 foliage variants (leaf noise, vine streaks) so trails don't look like copy-pasted walls, plus tree bark, sandbags, and log bunker walls. Deep greens and browns, little sky.
• Flat-color floor and ceiling: dark mud-brown ground, near-black green "canopy" ceiling (no visible sky; it should feel enclosed). No floor casting.
• Simple procedural or blocky enemy sprites. I'll swap in my own PNGs later, so a sprite loader should accept /sprites/*.png if they're present.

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