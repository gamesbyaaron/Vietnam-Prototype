/* Pause for the Ia Drang maps (every version, both maps). Load it before the game's own script.
   It holds back the game's animation frames while paused, so nothing moves and no time passes;
   the games cap each frame's step, so they pick up where they left off. A button in the top-right
   corner (or the P key) pauses; the overlay's Resume button (or P again) carries on. */
(function () {
  'use strict';
  if (window.__iadrangPause) return;
  const realRAF = window.requestAnimationFrame.bind(window);
  let paused = false, held = [];
  window.requestAnimationFrame = cb => {
    if (paused) { held.push(cb); return 0; }
    return realRAF(cb);
  };

  const css = document.createElement('style');
  css.textContent = `
    #pzBtn{position:fixed;top:calc(1.6vmin + env(safe-area-inset-top,0px));right:calc(1.6vmin + env(safe-area-inset-right,0px));z-index:40;
      width:8vmin;height:8vmin;min-width:36px;min-height:36px;padding:0;border-radius:1vmin;cursor:pointer;
      background:rgba(20,24,14,.62);border:2px solid rgba(240,230,190,.55);color:#f0e8c8;font:bold 3.4vmin monospace;line-height:1}
    #pzBtn:focus-visible,#pzGo:focus-visible{outline:2px solid #e8c860;outline-offset:2px}
    #pzOv{position:fixed;inset:0;z-index:39;display:none;flex-direction:column;align-items:center;justify-content:center;gap:3vmin;
      background:rgba(8,10,6,.72);color:#f0e8c8;font-family:monospace;text-align:center;touch-action:none}
    #pzOv h2{margin:0;font-size:9vmin;letter-spacing:.12em}
    #pzOv p{margin:0;font-size:2.8vmin;opacity:.8}
    #pzGo{font:bold 4vmin monospace;padding:1.6vmin 5vmin;min-height:44px;border-radius:1vmin;cursor:pointer;color:#f0e8c8;
      background:rgba(70,80,40,.95);border:2px solid rgba(240,230,190,.6)}`;
  document.head.appendChild(css);

  function build() {
    const btn = document.createElement('button');
    btn.id = 'pzBtn'; btn.type = 'button'; btn.title = 'Pause (P)'; btn.setAttribute('aria-label', 'Pause'); btn.textContent = 'II';
    const ov = document.createElement('div');
    ov.id = 'pzOv';
    ov.innerHTML = '<h2>PAUSED</h2><button id="pzGo" type="button">RESUME</button><p>P to pause or resume</p>';
    document.body.appendChild(ov); document.body.appendChild(btn);
    const stop = e => e.stopPropagation();
    for (const el of [btn, ov]) for (const t of ['pointerdown', 'pointerup', 'touchstart', 'touchend', 'mousedown', 'click']) el.addEventListener(t, stop);
    btn.addEventListener('click', () => set(!paused));
    ov.querySelector('#pzGo').addEventListener('click', () => set(false));
    function set(p) {
      if (p === paused) return;
      paused = p;
      ov.style.display = p ? 'flex' : 'none';
      btn.textContent = p ? '\u25B6' : 'II'; btn.setAttribute('aria-label', p ? 'Resume' : 'Pause');
      if (p) {
        if (document.pointerLockElement && document.exitPointerLock) document.exitPointerLock();
        ov.querySelector('#pzGo').focus();
      } else {
        const cbs = held; held = [];
        for (const cb of cbs) realRAF(cb);
        btn.blur();
      }
    }
    // P toggles; while paused, other key presses don't reach the game (key releases still do, so nothing sticks)
    window.addEventListener('keydown', e => {
      if (e.code === 'KeyP') { e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) set(!paused); return; }
      if (paused) { if (e.code === 'Escape' || e.code === 'Enter') { e.preventDefault(); set(false); } e.stopImmediatePropagation(); }
    }, true);
    window.__iadrangPause = { set, get paused() { return paused; } };
  }
  window.__iadrangPause = {};
  if (document.body) build(); else document.addEventListener('DOMContentLoaded', build);
})();
