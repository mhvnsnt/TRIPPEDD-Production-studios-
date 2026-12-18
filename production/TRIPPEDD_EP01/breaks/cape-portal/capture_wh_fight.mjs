// Cape Jones (fighter id cyborgx) vs Pantera, captured IN ENGINE from the
// Western Heart game — the 3D half of the TV portal transformation.
// Method is the WH repo's own: docs/proof/2026-11-18/pantera-100/pantera-proof10.e2e.mjs
// (game paused, _update hand-stepped at 60 Hz, frames read off the renderer canvas,
// so the DOM HUD is never in the picture). Pantera's AI is left ON so the exchange
// is a real fight; Cape's inputs are pressed.
// Run (WH game served at WH_URL, e.g. `python3 -m http.server 8811` in a western-heart checkout):
//   xvfb-run -a node capture_wh_fight.mjs <outDir> [frames]
import { chromium } from '/opt/node-tools/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
const BASE = process.env.WH_URL || 'http://127.0.0.1:8811';
const OUT = process.argv[2] || 'wh-fight';
const N = +(process.argv[3] || 144);          // frames to grab (24 fps output, 2 sim steps per frame ~ 0.5x slow-mo)
const EXE = process.env.CHROME || '/home/claude/cft/dl/chrome-headless-shell-linux64/chrome-headless-shell';
fs.mkdirSync(OUT, { recursive: true });
const t0 = Date.now(); const log = (m) => console.log(`[${((Date.now() - t0) / 1000).toFixed(0)}s] ${m}`);
const b = await chromium.launch({ executablePath: EXE, args: ['--use-gl=angle', '--use-angle=gl', '--ignore-gpu-blocklist', '--no-sandbox'] });
const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
p.on('pageerror', (e) => log('PAGEERROR ' + String(e).slice(0, 160)));
await p.goto(BASE + '/game/index.html', { timeout: 180000 });
await p.waitForFunction(() => window.__startFight, null, { timeout: 300000 });
log('__startFight ready');
await p.evaluate(() => window.__startFight('cyborgx', 'pantera', {}));
await Promise.race([
  p.waitForFunction(() => { const g = window.__game; return g && g.roundState === 'fight' && g.p1 && g.p2; }, null, { timeout: 400000, polling: 500 }),
  new Promise((_, rej) => setTimeout(() => rej(new Error('fight never reached')), 420000)),
]);
log('FIGHT');
const info = await p.evaluate(() => {
  const g = window.__game; g.running = false; g.timer = 9999; g._hitStop = 0;
  window.__vt = 1e6; if (g.input) g.input._pressT = () => window.__vt;
  const KEY = { 1: 'Digit1', 2: 'Digit2', 3: 'Digit3', 4: 'Digit4', f: 'KeyD', b: 'KeyA', u: 'KeyW', d: 'KeyS' };
  window.__key = (codes, type = 'keydown') => { for (const c of [].concat(codes)) window.dispatchEvent(new KeyboardEvent(type, { code: KEY[c] || c, key: c, bubbles: true })); };
  window.__step = (n) => { for (let i = 0; i < n; i++) { window.__vt += 1000 / 60; if (g._hitStop > 0) g._hitStop -= 1 / 60; else g._update(1 / 60); } };
  g.p1.root.position.set(-1.1, 0, 0); g.p2.root.position.set(1.1, 0, 0);
  const names = []; g.p1.root.traverse((o) => { if (/cape|cloth/i.test(o.name)) names.push(o.name + ':' + o.type); });
  return { p1: g.p1.name || g.p1.id, p2: g.p2.name || g.p2.id, capeNodes: names.slice(0, 30) };
});
log('fighters ' + JSON.stringify(info));
fs.writeFileSync(`${OUT}/fighters.json`, JSON.stringify(info, null, 1));
// Cape's script: a beat of guard, a dash in, then strings. Frame index -> keys.
const script = { 10: ['f'], 13: ['f'], 22: ['1'], 30: ['2'], 44: ['1', '3'], 62: ['f', '2'], 80: ['d', '4'], 100: ['1'], 106: ['2'], 112: ['1'], 126: ['f', '1', '2'] };
for (let i = 0; i < N; i++) {
  if (script[i]) { await p.evaluate((k) => { window.__key(k); window.__step(1); window.__key(k, 'keyup'); }, script[i]); }
  const data = await p.evaluate(([i, N]) => {
    const g = window.__game; window.__step(2);
    const a = g.arena, c = a.camera, x1 = g.p1.root.position.x, x2 = g.p2.root.position.x, m = (x1 + x2) / 2;
    a.setFreeCamera(true);
    // slow push-in on a low three-quarter angle, both fighters in frame
    const u = i / N, ang = -0.35 + 0.25 * u, d = 4.6 - 1.2 * u;
    c.position.set(m + Math.sin(ang) * d, 1.25 + 0.25 * (1 - u), Math.cos(ang) * d);
    c.lookAt(m, 1.05, 0); c.updateMatrixWorld(); a.render();
    return a.renderer.domElement.toDataURL('image/png');
  }, [i, N]);
  fs.writeFileSync(`${OUT}/wh_${String(i + 1).padStart(4, '0')}.png`, Buffer.from(data.split(',')[1], 'base64'));
  if (i % 12 === 0) log(`frame ${i + 1}/${N}`);
}
await b.close(); log('done');
