#!/usr/bin/env node
/* Render the 3D-modelled sprites in models.html with headless Chromium.
   Writes full-colour PNGs into tools/_build/raw/ for finalize.py.
   Needs: npm install (three.js) and Playwright with Chromium. */
const http = require('http'), fs = require('fs'), path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); }
catch (e) { ({ chromium } = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright'))); }

const ROOT = __dirname, OUT = path.join(ROOT, '_build', 'raw');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg' };

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const server = http.createServer((req, res) => {
    const f = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
    if (!f.startsWith(ROOT) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(res);
  }).listen(0);
  const port = server.address().port;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage();
  page.on('pageerror', e => console.error('page error:', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
  if (process.argv.includes('--vc')) await page.addInitScript(() => { window.ONLY_VC = true; });   // only the rifleman
  if (process.argv.includes('--new')) await page.addInitScript(() => { window.ONLY_NEW = true; });   // only the newest sheets
  await page.goto(`http://localhost:${port}/models.html`);
  await page.waitForFunction('window.studioReady === true');
  const frames = await page.evaluate(() => window.renderAll());
  for (const f of frames) fs.writeFileSync(path.join(OUT, f.name + '.png'), Buffer.from(f.url.split(',')[1], 'base64'));
  console.log(`rendered ${frames.length} frames into ${OUT}`);
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
