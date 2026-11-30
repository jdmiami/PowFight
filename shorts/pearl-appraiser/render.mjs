// Renders scene.html to PNG frames with Playwright.
// Usage: node render.mjs <outDir> [time1 time2 ...]   (no times = all 180 frames)
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const here = dirname(fileURLToPath(import.meta.url));
const FPS = 30, DURATION = 6;

const outDir = resolve(process.argv[2] || 'frames');
const stills = process.argv.slice(3).map(Number);
mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(resolve(here, 'scene.html')).href);
await page.evaluate(() => window.ready);

const jobs = stills.length
  ? stills.map(t => ({ t, name: `still_${t.toFixed(2)}.png` }))
  : Array.from({ length: FPS * DURATION }, (_, i) => ({ t: i / FPS, name: `f_${String(i).padStart(4, '0')}.png` }));

for (const { t, name } of jobs) {
  const data = await page.evaluate(tt => { window.draw(tt); return document.getElementById('c').toDataURL('image/png'); }, t);
  writeFileSync(resolve(outDir, name), Buffer.from(data.split(',')[1], 'base64'));
}
await browser.close();
console.log(`wrote ${jobs.length} image(s) to ${outDir}`);
