#!/usr/bin/env node
// codefilm renderer: turns an HTML/SVG film page into an MP4, frame by frame.
//
// The film page must expose:
//   window.FILM = { duration, fps, width, height, seek(t) }   // seek draws the frame for time t (seconds)
//   window.FILM_READY                                         // promise that resolves when fonts/assets are loaded
//
// Usage:
//   node engine/render.mjs films/rain-noodle                         # full render -> films/rain-noodle/out/video.mp4
//   node engine/render.mjs films/rain-noodle --still 12.5            # one PNG at t=12.5s (for checking)
//   node engine/render.mjs films/rain-noodle --stills 1,5,9          # several PNGs
//   node engine/render.mjs films/rain-noodle --from 10 --to 20       # render a time range only
//   node engine/render.mjs films/rain-noodle --workers 4 --audio out/audio.wav
//   node engine/render.mjs films/carrot-slice --events                # FILM.events() -> out/events.json (sound cues)
//
// Each worker is a headless Chromium page that renders a contiguous block of frames and pipes JPEGs into
// its own ffmpeg; the blocks are joined with the concat demuxer (no re-encode) and the audio is muxed in.
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

// Playwright is resolved the CommonJS way so a globally installed copy (NODE_PATH) works as well as a local one.
const { chromium } = createRequire(import.meta.url)('playwright');

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

function parseArgs(argv) {
  const a = { film: null, workers: 4, still: null, stills: null, from: null, to: null, audio: null, crf: 16, scale: 1 };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    const v = () => argv[++i];
    if (k === '--workers') a.workers = +v();
    else if (k === '--still') a.still = +v();
    else if (k === '--stills') a.stills = v().split(',').map(Number);
    else if (k === '--from') a.from = +v();
    else if (k === '--to') a.to = +v();
    else if (k === '--audio') a.audio = v();
    else if (k === '--crf') a.crf = +v();
    else if (k === '--scale') a.scale = +v();
    else if (k === '--out') a.out = v();
    else if (k === '--events') a.events = true;
    else if (!a.film) a.film = k;
    else throw new Error(`unknown argument ${k}`);
  }
  if (!a.film) throw new Error('usage: render.mjs <film dir> [--still t | --stills a,b | --from s --to s] [--workers n] [--audio wav]');
  return a;
}

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.css': 'text/css', '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff2': 'font/woff2', '.png': 'image/png', '.svg': 'image/svg+xml' };

// Fonts loaded from file:// are blocked by CORS in Chromium, so the film is served over a local HTTP server.
function serve(root) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const p = path.normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^([/\\])+/, '');
      const file = path.join(root, p);
      if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream' });
      fs.createReadStream(file).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

async function openFilm(browser, url, scale) {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: scale });
  page.on('pageerror', (e) => console.error('[page error]', e.message));
  page.on('console', (m) => { if (m.type() === 'error') console.error('[console]', m.text()); });
  await page.goto(url);
  await page.waitForFunction(() => window.FILM && window.FILM_READY);
  await page.evaluate(() => window.FILM_READY);
  const meta = await page.evaluate(() => ({ duration: FILM.duration, fps: FILM.fps, width: FILM.width, height: FILM.height }));
  await page.setViewportSize({ width: meta.width, height: meta.height });
  return { page, meta };
}

function ffmpegSegment(out, fps, crf) {
  const ff = spawn('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps),
    '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', String(crf), '-pix_fmt', 'yuv420p',
    '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => ff.on('close', (c) => (c === 0 ? res() : rej(new Error(`ffmpeg exited ${c}`)))));
  return { ff, done };
}

function write(stream, buf) {
  return new Promise((res) => (stream.write(buf) ? res() : stream.once('drain', res)));
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const filmDir = path.resolve(args.film);
  const rel = path.relative(ROOT, filmDir);
  const outDir = path.join(filmDir, 'out');
  fs.mkdirSync(outDir, { recursive: true });
  const srv = await serve(ROOT);
  const url = `http://127.0.0.1:${srv.address().port}/${rel}/index.html`;
  // WebGL films (three.js) need a software GL in headless mode; SwiftShader via ANGLE works everywhere.
  const glArgs = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
  let browser;
  try { browser = await chromium.launch({ args: glArgs }); }
  catch (e) {   // the npm playwright may expect a browser build that is not downloaded; use a preinstalled Chromium
    const exe = [process.env.CHROMIUM_PATH, '/opt/pw-browsers/chromium/chrome-linux/chrome', '/opt/pw-browsers/chromium']
      .find((f) => f && fs.existsSync(f) && fs.statSync(f).isFile());
    if (!exe) throw e;
    browser = await chromium.launch({ args: glArgs, executablePath: exe });
  }
  try {
    if (args.events) {   // sound cues computed by the film itself: FILM.events() -> out/events.json (for audio.py)
      const { page } = await openFilm(browser, url, 1);
      const ev = await page.evaluate(() => FILM.events());
      const f = path.join(outDir, 'events.json');
      fs.writeFileSync(f, JSON.stringify(ev));
      console.log(f);
      return;
    }
    if (args.still !== null || args.stills) {
      const ts = args.stills || [args.still];
      const { page } = await openFilm(browser, url, args.scale);
      for (const t of ts) {
        await page.evaluate((t) => FILM.seek(t), t);
        const f = path.join(outDir, `still_${t.toFixed(2)}.png`);
        await page.screenshot({ path: f });
        console.log(f);
      }
      return;
    }

    const probe = await openFilm(browser, url, 1);
    const { duration, fps } = probe.meta;
    await probe.page.close();
    const f0 = Math.round((args.from ?? 0) * fps);
    const f1 = Math.round((args.to ?? duration) * fps);
    const total = f1 - f0;
    const W = Math.max(1, Math.min(args.workers, total));
    const per = Math.ceil(total / W);
    const segs = [];
    const t0 = Date.now();
    let rendered = 0;
    const tick = setInterval(() => {
      const s = (Date.now() - t0) / 1000;
      process.stdout.write(`\r  ${rendered}/${total} frames  ${(rendered / s).toFixed(1)} fps  ${s.toFixed(0)}s   `);
    }, 1000);
    await Promise.all(Array.from({ length: W }, async (_, w) => {
      const a = f0 + w * per;
      const b = Math.min(f1, a + per);
      if (a >= b) return;
      const seg = path.join(outDir, `seg_${String(w).padStart(2, '0')}.mp4`);
      segs[w] = seg;
      const { page } = await openFilm(browser, url, 1);
      const { ff, done } = ffmpegSegment(seg, fps, args.crf);
      for (let f = a; f < b; f++) {
        await page.evaluate((t) => FILM.seek(t), f / fps);
        const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
        await write(ff.stdin, buf);
        rendered++;
      }
      ff.stdin.end();
      await done;
      await page.close();
    }));
    clearInterval(tick);
    console.log(`\n  rendered ${total} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s`);

    const list = path.join(outDir, 'segments.txt');
    fs.writeFileSync(list, segs.filter(Boolean).map((s) => `file '${s}'`).join('\n'));
    const video = path.join(outDir, args.from !== null || args.to !== null ? 'range.mp4' : 'video.mp4');
    await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', video]);
    for (const s of segs.filter(Boolean)) fs.rmSync(s);
    fs.rmSync(list);
    console.log(`  video: ${video}`);

    if (args.audio) {
      const final = args.out ? path.resolve(args.out) : path.join(outDir, 'film.mp4');
      await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-i', path.resolve(args.audio),
        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', final]);
      console.log(`  film:  ${final}`);
    }
  } finally {
    await browser.close();
    srv.close();
  }
}

function run(cmd, argv) {
  return new Promise((res, rej) => {
    const p = spawn(cmd, argv, { stdio: 'inherit' });
    p.on('close', (c) => (c === 0 ? res() : rej(new Error(`${cmd} exited ${c}`))));
  });
}

main().catch((e) => { console.error(e); process.exit(1); });
