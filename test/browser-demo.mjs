// Headless browser check + screenshots of the demo.
//   NODE_PATH=<dir containing playwright> node test/browser-demo.mjs [baseUrl] [outDir] [--gpu]
// Serve the repo root first:  python3 -m http.server 18741 --bind 127.0.0.1
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const pos = args.filter((a) => !a.startsWith('--'));
const base = (pos[0] || 'http://127.0.0.1:18741').replace(/\/$/, '');
const out = pos[1] || path.resolve('docs/screenshots');
const gpu = args.includes('--gpu');
fs.mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ args: gpu
  ? ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu']
  : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1400, height: 820 } });
const errors = [];
page.on('pageerror', (e) => errors.push(String(e)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(base + '/docs/', { waitUntil: 'load' });
await page.waitForFunction(() => window.demo, null, { timeout: 180000 });
await page.evaluate(() => window.demo.pause());

const res = { gpu: await page.evaluate(() => window.demo.gpu()), shots: [], ok: true };
async function shot(name, set, view) {
  const info = await page.evaluate(([s, v]) => { window.demo.set(s); window.demo.look(v);
    return { ...window.demo.info(), drawn: window.demo.decalPixels() }; }, [set, view]);
  const file = path.join(out, name + '.png');
  await page.locator('#scene').screenshot({ path: file });
  const colors = await page.evaluate(() => {
    const gl = window.demo.renderer.getContext(); const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
    const b = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, b);
    const seen = new Set(); let bright = 0;
    for (let i = 0; i < b.length; i += 4 * 53) {
      seen.add((b[i] >> 3) << 10 | (b[i + 1] >> 3) << 5 | (b[i + 2] >> 3));
      if (b[i] > 170 && b[i + 1] > 170) bright++;
    }
    return { distinct: seen.size, bright };
  });
  // the decals must change a real share of the frame (hide/show diff), and the frame must not be flat
  const ok = colors.distinct > 12 && info.drawn.changed > 2000;
  res.ok &&= ok;
  res.shots.push({ name, file, ...colors, calls: info.calls, triangles: info.triangles, decals: info.decals, drawn: info.drawn, ok });
  console.log(name, JSON.stringify(colors), 'decal px', info.drawn.changed, 'calls', info.calls, 'tris', info.triangles, ok ? 'ok' : 'FAIL');
}
await shot('overview-day', { hour: 14, wet: 0, wear: 0 }, 'overview');
await shot('arrows-day', { hour: 14, wet: 0, wear: 0 }, 'arrows');
await shot('airport-day', { hour: 14, wet: 0, wear: 0 }, 'airport');
await shot('utility-day', { hour: 14, wet: 0, wear: 0 }, 'utility');
await shot('words-day', { hour: 14, wet: 0, wear: 0 }, 'words');
await shot('lines-day', { hour: 14, wet: 0, wear: 0 }, 'lines');
await shot('words-worn', { hour: 15, wet: 0, wear: 0.55 }, 'words');
await shot('overview-worn', { hour: 15, wet: 0, wear: 0.55 }, 'overview');
await shot('overview-wet', { hour: 15, wet: 1, wear: 0 }, 'overview');
await shot('overview-night', { hour: 22, wet: 0, wear: 0 }, 'overview');
// every item must be drawn: one instance per item, one batch per material/color
const st = res.shots[0].decals;
const items = await page.evaluate(() => window.demo.cat.items.length);
res.items = items;
if (st.instances !== items + 1) { res.ok = false; console.log('instances', st.instances, 'expected', items + 1); }
if (errors.length) { res.ok = false; console.log('errors', errors); }
res.errors = errors;
fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify(res, null, 1));
await browser.close();
console.log(res.ok ? 'PASS' : 'FAIL');
process.exit(res.ok ? 0 : 1);
