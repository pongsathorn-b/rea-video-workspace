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
//   node engine/render.mjs films/rain-noodle --frames 0:450 --out part0.mp4   # exact frame range [a, b), video only
//   node engine/render.mjs films/rain-noodle --part 2/6 --out part2.mp4       # third of six equal parts (for several machines)
//   node engine/render.mjs films/rain-noodle --workers 4 --audio out/audio.wav
//   node engine/render.mjs films/carrot-slice --events                # FILM.events() -> out/events.json (sound cues)
//   node engine/render.mjs films/infinite-slice --info --query obj=moon --prefix moon   # FILM.info() -> out/moon_info.json
//   node engine/render.mjs films/slice-lab --query obj=cheese --prefix cheese --stills 1,5   # URL query + still file prefix
//
// Workers (headless Chromium pages) take chunks of frames from a queue and pipe JPEGs into one ffmpeg per chunk;
// failed chunks are retried, a rerun resumes from finished chunks, the joined video's frame count is verified,
// then the audio is muxed in.  Options: --chunk N (frames per chunk) --retries N (default 2) --frame-timeout S (default 120)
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
  const a = { film: null, workers: 4, still: null, stills: null, from: null, to: null, audio: null, crf: 16, scale: 1,
    chunk: 0, retries: 2, frameTimeout: 120 };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    const v = () => argv[++i];
    if (k === '--workers') a.workers = +v();
    else if (k === '--still') a.still = +v();
    else if (k === '--stills') a.stills = v().split(',').map(Number);
    else if (k === '--from') a.from = +v();
    else if (k === '--to') a.to = +v();
    else if (k === '--frames') a.frames = v().split(':').map(Number);
    else if (k === '--part') a.part = v().split('/').map(Number);
    else if (k === '--audio') a.audio = v();
    else if (k === '--crf') a.crf = +v();
    else if (k === '--scale') a.scale = +v();
    else if (k === '--out') a.out = v();
    else if (k === '--events') a.events = true;
    else if (k === '--info') a.info = true;
    else if (k === '--chunk') a.chunk = +v();
    else if (k === '--query') a.query = v();
    else if (k === '--prefix') a.prefix = v();
    else if (k === '--retries') a.retries = +v();
    else if (k === '--frame-timeout') a.frameTimeout = +v();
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
  page.setDefaultTimeout(10 * 60 * 1000);   // heavy objects on slow CI CPUs build/draw for well over Playwright's 30 s default; our own frame guard is the real limit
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
    '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', String(crf),
    '-maxrate', '8M', '-bufsize', '16M', '-pix_fmt', 'yuv420p',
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
  const url = `http://127.0.0.1:${srv.address().port}/${rel}/index.html` + (args.query ? `?${args.query}` : '');   // --query obj=cheese
  // WebGL films (three.js) need a software GL in headless mode; SwiftShader via ANGLE works everywhere.
  // Pure SVG films can opt out with <meta name="codefilm-raster" content="cpu">: plain CPU raster is ~8x faster than drawing 2D through SwiftShader.
  const cpu = /<meta name="codefilm-raster" content="cpu">/.test(fs.readFileSync(path.join(filmDir, 'index.html'), 'utf8'));
  const glArgs = cpu ? ['--disable-gpu'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
  async function launch() {
    try { return await chromium.launch({ args: glArgs }); }
    catch (e) {   // the npm playwright may expect a browser build that is not downloaded; use a preinstalled Chromium
      const exe = [process.env.CHROMIUM_PATH, '/opt/pw-browsers/chromium/chrome-linux/chrome', '/opt/pw-browsers/chromium']
        .find((f) => f && fs.existsSync(f) && fs.statSync(f).isFile());
      if (!exe) throw e;
      return chromium.launch({ args: glArgs, executablePath: exe });
    }
  }
  let browser = await launch();
  let relaunching = null;
  async function liveBrowser() {      // a crashed browser is relaunched once, shared by all workers
    if (browser.isConnected()) return browser;
    relaunching ??= launch().then((b) => { browser = b; relaunching = null; return b; });
    return relaunching;
  }
  try {
    if (args.info) {     // numbers the film reports about itself: FILM.info() -> out/[prefix_]info.json (titles, QA)
      const { page } = await openFilm(browser, url, 1);
      const has = await page.evaluate(() => typeof FILM.info === 'function');
      if (!has) throw new Error('this film has no FILM.info()');
      const f = path.join(outDir, args.prefix ? `${args.prefix}_info.json` : 'info.json');
      fs.writeFileSync(f, JSON.stringify(await page.evaluate(() => FILM.info()), null, 1));
      console.log(f);
      return;
    }
    if (args.events) {   // sound cues computed by the film itself: FILM.events() -> out/events.json (for audio.py)
      const { page } = await openFilm(browser, url, 1);
      const has = await page.evaluate(() => typeof FILM.events === 'function');
      if (!has) { console.log('  this film has no FILM.events(); nothing to export'); return; }
      const ev = await page.evaluate(() => FILM.events());
      const f = path.join(outDir, args.prefix ? `${args.prefix}_events.json` : 'events.json');
      fs.writeFileSync(f, JSON.stringify(ev));
      console.log(f);
      return;
    }
    if (args.still !== null || args.stills) {
      const ts = args.stills || [args.still];
      const { page } = await openFilm(browser, url, args.scale);
      for (const t of ts) {
        await page.evaluate((t) => FILM.seek(t), t);
        const f = path.join(outDir, `${args.prefix || 'still'}_${t.toFixed(2)}.png`);
        await page.screenshot({ path: f });
        console.log(f);
      }
      return;
    }

    const probe = await openFilm(browser, url, 1);
    const { duration, fps } = probe.meta;
    await probe.page.close();
    const all = Math.round(duration * fps);
    let f0 = Math.round((args.from ?? 0) * fps);
    let f1 = Math.round((args.to ?? duration) * fps);
    if (args.frames) [f0, f1] = args.frames;
    if (args.part) { const [k, n] = args.part; f0 = Math.floor((k * all) / n); f1 = Math.floor(((k + 1) * all) / n); }
    const ranged = args.from != null || args.to != null || !!args.frames || !!args.part;
    console.log(`  frames ${f0}-${f1 - 1} of ${all}`);
    const total = f1 - f0;

    // Reliability: frames are cut into chunks; each chunk becomes its own segment, marked done with a `.ok` file.
    // A failed chunk (page error, browser crash, ffmpeg error, hung frame) is retried on a fresh page; rerunning the
    // same command after a crash resumes from the chunks already done. The final video is checked frame by frame count.
    const CHUNK = args.chunk || Math.max(30, Math.min(240, Math.ceil(total / (args.workers * 6))));
    const qkey = args.query ? '_' + args.query.replace(/[^a-zA-Z0-9=]+/g, '-') : '';      // different ?query = different film: never share chunks
    const segDir = path.join(outDir, `segs${qkey}_${f0}-${f1}@${fps}_c${CHUNK}`);
    fs.mkdirSync(segDir, { recursive: true });
    const chunks = [];
    for (let a = f0, i = 0; a < f1; a += CHUNK, i++) chunks.push({ i, a, b: Math.min(f1, a + CHUNK), seg: path.join(segDir, `seg_${String(i).padStart(4, '0')}.mp4`) });
    const ok = (c) => fs.existsSync(c.seg + '.ok');
    const queue = chunks.filter((c) => !ok(c));
    let rendered = chunks.filter(ok).reduce((n, c) => n + c.b - c.a, 0);
    if (rendered) console.log(`  resuming: ${rendered}/${total} frames already rendered in ${path.relative(process.cwd(), segDir)}`);
    const W = Math.max(1, Math.min(args.workers, queue.length));
    const t0 = Date.now();
    const startDone = rendered;
    const report = () => {
      const s = (Date.now() - t0) / 1000, r = (rendered - startDone) / Math.max(s, 1e-3);
      const eta = r > 0 ? (total - rendered) / r : 0;
      return `${rendered}/${total} frames  ${r.toFixed(2)} fps  ${s.toFixed(0)}s elapsed  ~${(eta / 60).toFixed(1)} min left`;
    };
    const tick = setInterval(() => {
      if (process.stdout.isTTY) process.stdout.write(`\r  ${report()}   `);
    }, 1000);
    const tickLog = process.stdout.isTTY ? null : setInterval(() => console.log(`  ${report()}`), 30000);
    const withTimeout = (p, ms, what) => {   // the timer is cleared, so it never keeps the process alive
      let timer;
      const guard = new Promise((_, rej) => { timer = setTimeout(() => rej(new Error(`${what} timed out after ${ms / 1000}s`)), ms); });
      return Promise.race([p, guard]).finally(() => clearTimeout(timer));
    };

    async function renderChunk(c, state) {
      if (!state.page || state.page.isClosed()) {
        const b = await liveBrowser();
        state.page = (await withTimeout(openFilm(b, url, 1), 120000, 'opening the film page')).page;
        state.err = null;
        state.page.on('pageerror', (e) => { state.err = e; });
        state.page.on('crash', () => { state.err = new Error('page crashed'); });
      }
      const page = state.page;
      const { ff, done } = ffmpegSegment(c.seg, fps, args.crf);
      let ffErr = null;
      done.catch((e) => { ffErr = e; });
      let n = 0;
      try {
        for (let f = c.a; f < c.b; f++) {
          await withTimeout(page.evaluate((t) => FILM.seek(t), f / fps), args.frameTimeout * 1000, `frame ${f}`);
          if (state.err) throw new Error(`page error at frame ${f}: ${state.err.message}`);
          const buf = await withTimeout(page.screenshot({ type: 'jpeg', quality: 95 }), args.frameTimeout * 1000, `screenshot ${f}`);
          if (ffErr) throw ffErr;
          await write(ff.stdin, buf);
          n++; rendered++;
        }
        ff.stdin.end();
        await done;
        fs.writeFileSync(c.seg + '.ok', String(c.b - c.a));
      } catch (e) {
        rendered -= n;
        try { ff.stdin.destroy(); ff.kill('SIGKILL'); } catch {}
        fs.rmSync(c.seg, { force: true });
        try { await state.page.close(); } catch {}
        state.page = null;
        throw e;
      }
    }

    let failed = null;
    await Promise.all(Array.from({ length: W }, async () => {
      const state = { page: null, err: null };
      while (queue.length && !failed) {
        const c = queue.shift();
        for (let attempt = 1; ; attempt++) {
          try { await renderChunk(c, state); break; }
          catch (e) {
            console.error(`\n  ! chunk ${c.i} (frames ${c.a}-${c.b - 1}) attempt ${attempt}/${args.retries + 1} failed: ${e.message}`);
            if (attempt > args.retries) { failed = e; break; }
          }
        }
      }
      if (state.page) await state.page.close().catch(() => {});
    }));
    clearInterval(tick); if (tickLog) clearInterval(tickLog);
    if (failed) throw new Error(`render failed; rerun the same command to resume (${chunks.filter(ok).length}/${chunks.length} chunks done)`);
    console.log(`\n  rendered ${total - startDone} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s`);

    const list = path.join(segDir, 'segments.txt');
    fs.writeFileSync(list, chunks.map((c) => `file '${c.seg}'`).join('\n'));
    const video = path.join(outDir, ranged ? `range${qkey}_${f0}-${f1}.mp4` : 'video.mp4');
    await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', video]);
    const frames = await countFrames(video);
    if (frames !== total) throw new Error(`video has ${frames} frames, expected ${total}; segments kept in ${segDir}`);
    fs.rmSync(segDir, { recursive: true, force: true });
    console.log(`  video: ${video} (${frames} frames, checked)`);

    if (!args.audio && args.out) {     // video only (a part of a film, joined later): move it where it was asked for
      fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });
      fs.copyFileSync(video, path.resolve(args.out)); fs.rmSync(video);
      console.log(`  part:  ${path.resolve(args.out)}`);
    }
    if (args.audio) {
      const final = args.out ? path.resolve(args.out) : path.join(outDir, 'film.mp4');
      await run('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-i', path.resolve(args.audio),
        '-c:v', 'copy', '-af', 'apad', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', final]);   // apad: a sound a hair short never cuts frames
      console.log(`  film:  ${final}`);
    }
  } finally {
    await browser.close();
    srv.close();
  }
}

function countFrames(file) {
  return new Promise((res, rej) => {
    const p = spawn('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', file]);
    let out = ''; p.stdout.on('data', (d) => (out += d));
    p.on('close', (c) => (c === 0 ? res(parseInt(out, 10)) : rej(new Error('ffprobe failed'))));
  });
}

function run(cmd, argv) {
  return new Promise((res, rej) => {
    const p = spawn(cmd, argv, { stdio: 'inherit' });
    p.on('close', (c) => (c === 0 ? res() : rej(new Error(`${cmd} exited ${c}`))));
  });
}

main().catch((e) => { console.error(e); process.exit(1); });
