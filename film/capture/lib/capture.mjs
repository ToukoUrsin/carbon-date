#!/usr/bin/env node
// capture.mjs: record REAL product footage from a live URL with headless Chrome.
//
//   node lib/capture.mjs steps.json --out DIR [--shot ID] [--clock real|virtual] [--dpr 2] [--fps 30]
//
// steps.json: { "url": "...", "dpr": 2, "fps": 30, "clock": "real", "cursor": true, "seed": 7,
//               "track": { "name": "css selector", ... },          // boxes sampled every 0.5 s
//               "shots": [ { "id": "quote", "url": "...", "clock": "virtual", "steps": [ ... ] } ] }
// steps: {"do":"goto","url":...}            load (before "record" it is not filmed)
//        {"do":"record"}                    start filming here (default: right after the first goto)
//        {"do":"wait","ms":1500} | {"do":"wait","for":"css","timeout":20000}
//        {"do":"move","to":"css"|[x,y]}     human cursor move (curved, overshoot, settle)
//        {"do":"click","sel":"css"|[x,y]}   move + pause + press + real click
//        {"do":"type","sel":"css","text":"..."}   click into field, then type at human speed
//        {"do":"key","key":"ArrowRight"}    real key press
//        {"do":"scroll","dy":600,"sel":"css?","ms":900}   eased scroll (window or element)
//        {"do":"hover","sel":"css","ms":800}   move there and rest
//        {"do":"box","name":"price","sel":"css"}   save that element's box now
//        {"do":"mark","label":"approved"}   a named time in the shot
//        {"do":"eval","js":"..."}           run JS in the page (setup only; never fake product state)
//        {"do":"stop"}                      stop filming (rest of steps unfilmed)
// Out per shot: ID.mp4 (H.264, W*dpr x H*dpr, CFR fps), ID.json (boxes, cursor track, marks, timing stats).
// clock "real": DevTools Page.startScreencast in real time, resampled to CFR (frames repeat when nothing paints).
// clock "virtual": the page runs on a virtual clock advanced 1/fps per frame (rAF, timers, performance.now,
//   Date.now, CSS/Web animations, <video> time), one screenshot per frame: smooth 30 fps on any box, even for
//   heavy WebGL. Use it when "real" reports motion fps under ~24.
import fs from 'fs'
import path from 'path'
import os from 'os'
import { spawn } from 'child_process'
import { createRequire } from 'module'
const require = createRequire(import.meta.url)
const puppeteer = require('puppeteer-core')

const argv = process.argv.slice(2)
const opt = (k, d) => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : d }
const cfgPath = argv.find(a => a.endsWith('.json'))
if (!cfgPath) { console.error('usage: capture.mjs steps.json --out DIR [--shot ID] [--clock real|virtual]'); process.exit(2) }
const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf8'))
const OUT = path.resolve(opt('out', path.join(path.dirname(cfgPath), 'footage')))
fs.mkdirSync(OUT, { recursive: true })
const W = cfg.width || 1920, H = cfg.height || 1080
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a)
const sleep = (ms) => new Promise(r => setTimeout(r, ms))

function findChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) return process.env.CHROME_PATH
  const home = os.homedir()
  const cands = ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser']
  for (const base of [path.join(home, '.cache/ms-playwright'), '/ms-playwright', '/root/.cache/ms-playwright']) {
    if (!fs.existsSync(base)) continue
    for (const d of fs.readdirSync(base).sort().reverse()) {
      for (const sub of ['chrome-linux/chrome', 'chrome-linux64/chrome', 'chrome-headless-shell-linux64/chrome-headless-shell', 'chrome-linux/headless_shell']) cands.push(path.join(base, d, sub))
    }
  }
  const hit = cands.find(c => fs.existsSync(c))
  if (!hit) throw new Error('no Chrome found; set CHROME_PATH')
  return hit
}

// seeded PRNG so a re-capture moves the cursor the same way
function mulberry32(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 } }

const CLOCK_JS = String.raw`(() => {
  if (window.__clk) return;
  const rN = performance.now.bind(performance), rD = Date.now, rST = setTimeout.bind(window), rRAF = requestAnimationFrame.bind(window);
  globalThis.__realST = rST; globalThis.__realRAF = rRAF;
  const C = window.__clk = {v: rN(), timers: new Map(), id: 1, rafs: new Map(), rid: 1, vids: new Map(), anims: new WeakMap()};
  const d0 = rD() - rN();
  performance.now = () => C.v;
  Date.now = () => Math.floor(d0 + C.v);
  window.setTimeout = (f, ms, ...a) => { const id = C.id++; C.timers.set(id, {f, a, due: C.v + Math.max(0, +ms || 0), every: 0}); return id; };
  window.setInterval = (f, ms, ...a) => { const id = C.id++; const p = Math.max(4, +ms || 0); C.timers.set(id, {f, a, due: C.v + p, every: p}); return id; };
  window.clearTimeout = window.clearInterval = id => { C.timers.delete(id); };
  window.requestAnimationFrame = f => { const id = C.rid++; C.rafs.set(id, f); return id; };
  window.cancelAnimationFrame = id => { C.rafs.delete(id); };
  const run = (f, a) => { try { typeof f === 'function' ? f(...a) : (0, eval)(f); } catch (e) { console.error(e); } };
  C.advance = ms => {
    const target = C.v + ms;
    for (let guard = 0; guard < 5000; guard++) {
      let best = null;
      for (const [id, t] of C.timers) if (t.due <= target && (!best || t.due < best[1].due)) best = [id, t];
      if (!best) break;
      const [id, t] = best;
      C.v = Math.max(C.v, t.due);
      if (t.every) t.due += t.every; else C.timers.delete(id);
      run(t.f, t.a);
    }
    C.v = target;
    const list = [...C.rafs.values()]; C.rafs.clear();
    for (const f of list) run(f, [C.v]);
    for (const an of document.getAnimations()) {
      let s = C.anims.get(an);
      if (s === undefined) { s = C.v - (an.currentTime || 0); C.anims.set(an, s); }
      try { an.pause(); an.currentTime = C.v - s; } catch (e) {}
    }
  };
  C.seekVideos = () => {
    const ps = [];
    for (const v of document.querySelectorAll('video')) {
      if (!(v.duration > 0)) continue;
      if (!C.vids.has(v)) C.vids.set(v, C.v - (v.currentTime || 0) * 1000);
      if (!v.paused) v.pause();
      let want = (C.v - C.vids.get(v)) / 1000 * (v.playbackRate || 1);
      want = v.loop ? want % v.duration : Math.min(want, v.duration - 0.001);
      if (Math.abs(v.currentTime - want) > 0.004) {
        ps.push(new Promise(res => { v.addEventListener('seeked', () => res(), {once: true}); rST(res, 1500); }));
        v.currentTime = want;
      }
    }
    return Promise.all(ps);
  };
  // a video the page starts later gets its zero from the clock at that moment
  const rPlay = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () { C.vids.set(this, C.v - (this.currentTime || 0) * 1000); try { return rPlay.call(this).then(() => this.pause()).catch(() => {}); } catch (e) { return Promise.resolve(); } };
})();`

// cursor drawn in the page: real size (22 px), dark with a white edge, soft shadow
const CURSOR_JS = String.raw`(() => {
  const boot = () => {
    if (window.top !== window || document.getElementById('__hc')) return;
    const c = document.createElement('div'); c.id = '__hc';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 28 28"><path d="M4 2.5 L4 22 L9 17.3 L12.6 25 L16 23.5 L12.5 16 L19.5 16 Z" fill="#111" stroke="#fff" stroke-width="1.8" stroke-linejoin="round"/></svg>';
    Object.assign(c.style, {position: 'fixed', left: '0', top: '0', zIndex: 2147483647, pointerEvents: 'none', transformOrigin: '3px 2px', filter: 'drop-shadow(0 1px 1.5px rgba(0,0,0,.35))', opacity: '0'});
    document.documentElement.appendChild(c);
    const st = window.__hcState || (window.__hcState = {x: -50, y: -50, s: 1, on: 0});
    window.__hcSet = (x, y, s, on) => { st.x = x; st.y = y; if (s != null) st.s = s; if (on != null) st.on = on; c.style.transform = 'translate(' + (st.x - 3) + 'px,' + (st.y - 2) + 'px) scale(' + st.s + ')'; c.style.opacity = st.on; };
    window.__hcSet(st.x, st.y, st.s, st.on);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();`

const mj = u => 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5           // minimum-jerk easing
const eio = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2

async function shoot(browser, shot, idx) {
  const clock = opt('clock', shot.clock || cfg.clock || 'real')
  const dpr = Number(opt('dpr', shot.dpr || cfg.dpr || 2))
  const fps = Number(opt('fps', shot.fps || cfg.fps || 30))
  const DT = 1000 / fps
  const useCursor = (shot.cursor ?? cfg.cursor) !== false
  const rnd = mulberry32((shot.seed ?? cfg.seed ?? 7) + idx * 101)
  const track = { ...(cfg.track || {}), ...(shot.track || {}) }
  const id = shot.id || 'shot' + idx
  const page = await browser.newPage()
  const cdp = await page.createCDPSession()
  await page.setViewport({ width: W, height: H, deviceScaleFactor: dpr })
  if (cfg.userAgent) await page.setUserAgent(cfg.userAgent)
  if (clock === 'virtual') await page.evaluateOnNewDocument(CLOCK_JS)
  if (useCursor) await page.evaluateOnNewDocument(CURSOR_JS)
  const errors = []
  page.on('pageerror', e => errors.push(String(e).slice(0, 300)))

  // ---- frame sink -------------------------------------------------------------------------
  const outMp4 = path.join(OUT, id + '.mp4')
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cap-' + id + '-'))
  let recording = false, t0 = 0, nFrames = 0, ff = null
  const shots = []      // real mode: [{ts, file}]
  const cursor = [], boxes = [], marks = [], stepLog = []
  let cur = { x: W * 0.78, y: H * 0.8, on: 0, s: 1 }
  const now = () => clock === 'virtual' ? nFrames * DT / 1000 : (recording ? (Date.now() - t0) / 1000 : 0)

  const startFF = () => {
    ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-vf', 'scale=' + (W * dpr) + ':' + (H * dpr) + ':flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-r', String(fps),
      '-movflags', '+faststart', outMp4], { stdio: ['pipe', 'inherit', 'inherit'] })
  }
  const writeFrame = (buf) => new Promise(res => { if (!ff.stdin.write(buf)) ff.stdin.once('drain', res); else res() })

  // virtual clock: follow real time until filming starts
  let pump = null
  if (clock === 'virtual') {
    let last = Date.now()
    pump = setInterval(() => { const d = Date.now() - last; last = Date.now(); page.evaluate((d) => { if (window.__clk) { window.__clk.advance(d); window.__clk.seekVideos() } }, d).catch(() => {}) }, 33)
  }

  // screencast (real clock)
  let scState = null
  const startScreencast = async () => {
    let n = 0
    cdp.on('Page.screencastFrame', async (f) => {
      cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {})
      if (!recording) return
      const file = path.join(tmpDir, String(n++).padStart(6, '0') + '.jpg')
      fs.writeFileSync(file, Buffer.from(f.data, 'base64'))
      shots.push({ ts: f.metadata.timestamp, file })
    })
    await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: W * dpr, maxHeight: H * dpr, everyNthFrame: 1 })
    scState = true
  }

  // one frame of time passes: virtual = advance clock + screenshot; real = wait for the wall clock
  let nextDue = 0
  const tick = async () => {
    if (!recording) { await sleep(DT); return }
    if (clock === 'virtual') {
      await page.evaluate(async (dt) => { window.__clk.advance(dt); await window.__clk.seekVideos(); await new Promise(r => globalThis.__realRAF(() => globalThis.__realRAF(r))) }, DT)
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 92, captureBeyondViewport: false })
      await writeFrame(Buffer.from(data, 'base64'))
      nFrames++
      if (nFrames % (fps * 5) === 0) log(id, 'frame', nFrames, '(' + (nFrames / fps).toFixed(1) + ' s)')
    } else {
      nextDue += DT
      const wait = t0 + nextDue - Date.now()
      if (wait > 0) await sleep(wait)
    }
  }
  const frames = async (ms) => { const n = Math.max(1, Math.round(ms / DT)); for (let i = 0; i < n; i++) await tick() }

  const setCursor = async (x, y, s, on, mouse = true) => {
    cur = { x, y, s: s ?? cur.s, on: on ?? cur.on }
    if (useCursor) await page.evaluate((c) => window.__hcSet && window.__hcSet(c.x, c.y, c.s, c.on), cur).catch(() => {})
    if (mouse) await cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y }).catch(() => {})
    if (recording) cursor.push({ t: +now().toFixed(3), x: +x.toFixed(1), y: +y.toFixed(1), s: cur.s })
  }

  const rectOf = async (sel) => page.evaluate((sel) => {
    const e = document.querySelector(sel); if (!e) return null
    const r = e.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }
  }, sel)
  const saveBox = async (name, sel, step) => { const r = await rectOf(sel); if (r) boxes.push({ t: +now().toFixed(3), name, sel, step, ...r }); return r }
  let lastTrack = -1
  const sampleTrack = async () => {
    if (!recording || now() - lastTrack < 0.5) return
    lastTrack = now()
    for (const [name, sel] of Object.entries(track)) await saveBox(name, sel, 'track')
  }

  const target = async (to) => {
    if (Array.isArray(to)) return { x: to[0], y: to[1], w: 0, h: 0 }
    await page.waitForSelector(to, { timeout: 20000 }).catch(() => {})
    const r = await rectOf(to)
    if (!r) throw new Error('selector not found: ' + to)
    return r
  }

  // human move: cubic Bezier with a side bend, minimum-jerk timing, overshoot then settle
  const moveTo = async (to) => {
    const r = await target(to)
    const tx = r.x + r.w * (0.42 + rnd() * 0.16), ty = r.y + r.h * (0.42 + rnd() * 0.16)
    if (!cur.on) { await setCursor(Math.min(W - 40, tx + 260 + rnd() * 200), Math.min(H - 40, ty + 160 + rnd() * 120), 1, 1); await frames(120) }
    const x0 = cur.x, y0 = cur.y, dx = tx - x0, dy = ty - y0, d = Math.hypot(dx, dy) || 1
    const nx = -dy / d, ny = dx / d, bend = (0.06 + rnd() * 0.1) * d * (rnd() < .5 ? -1 : 1)
    const over = Math.min(14, d * (0.02 + rnd() * 0.025))
    const ox = tx + dx / d * over, oy = ty + dy / d * over
    const c1 = [x0 + dx * (0.2 + rnd() * .15) + nx * bend, y0 + dy * (0.2 + rnd() * .15) + ny * bend]
    const c2 = [x0 + dx * (0.65 + rnd() * .15) + nx * bend * .4, y0 + dy * (0.65 + rnd() * .15) + ny * bend * .4]
    const ms = Math.min(1400, 260 + 170 * Math.log2(1 + d / 30)) * (0.9 + rnd() * 0.25)
    const n = Math.max(4, Math.round(ms / DT))
    for (let i = 1; i <= n; i++) {
      const t = mj(i / n), a = (1 - t) ** 3, b = 3 * (1 - t) ** 2 * t, c = 3 * (1 - t) * t ** 2, e = t ** 3
      const px = a * x0 + b * c1[0] + c * c2[0] + e * ox, py = a * y0 + b * c1[1] + c * c2[1] + e * oy
      await setCursor(px + (rnd() - .5) * .6, py + (rnd() - .5) * .6); await tick()
    }
    const ns = Math.max(3, Math.round((90 + rnd() * 80) / DT))
    for (let i = 1; i <= ns; i++) { const u = eio(i / ns); await setCursor(ox + (tx - ox) * u, oy + (ty - oy) * u); await tick() }
    return { x: tx, y: ty }
  }
  const press = async (p) => {
    await frames(180 + rnd() * 240)                       // the pause before a click
    await setCursor(p.x, p.y, 0.84, null, false)
    await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: p.x, y: p.y, button: 'left', clickCount: 1 })
    await frames(70 + rnd() * 40)
    await cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: p.x, y: p.y, button: 'left', clickCount: 1 })
    await setCursor(p.x, p.y, 1, null, false)
  }
  const beginRecording = async () => {
    if (recording) return
    if (pump) { clearInterval(pump); pump = null; await sleep(60) }
    if (clock === 'real') await startScreencast()
    startFF()
    recording = true; t0 = Date.now(); nextDue = 0
    log(id, 'recording (' + clock + ' clock, ' + (W * dpr) + 'x' + (H * dpr) + ' @' + fps + ')')
  }

  // ---- run the steps ----------------------------------------------------------------------
  const steps = shot.steps || []
  const startUrl = shot.url || cfg.url
  const hasRecord = steps.some(s => s.do === 'record')
  let loaded = false
  const goto = async (url) => {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 })
    loaded = true
  }
  if (startUrl && !(steps[0] && steps[0].do === 'goto')) await goto(startUrl)
  if (!hasRecord && loaded) await beginRecording()
  for (const [i, s] of steps.entries()) {
    const ts = now()
    try {
      switch (s.do) {
        case 'goto': await goto(s.url); if (!hasRecord) await beginRecording(); break
        case 'record': await beginRecording(); break
        case 'stop': recording = false; break
        case 'wait':
          if (s.for) {
            const end = Date.now() + (s.timeout || 30000)
            while (Date.now() < end && !(await page.evaluate((sel) => { const e = document.querySelector(sel); if (!e) return false; const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 0 && cs.visibility !== 'hidden' && +cs.opacity > 0.05 && !e.disabled }, s.for))) await frames(200)
          } else await frames(s.ms || 1000)
          break
        case 'move': case 'hover': await moveTo(s.to || s.sel); if (s.ms) await frames(s.ms); break
        case 'click': { const p = await moveTo(s.sel || s.to); await press(p); if (s.ms) await frames(s.ms); break }
        case 'type': {
          if (s.sel) { const p = await moveTo(s.sel); await press(p) }
          for (const ch of s.text) {
            if (ch === '\n') await page.keyboard.press('Enter'); else await page.keyboard.sendCharacter(ch)
            await frames(55 + rnd() * 95 + (ch === ' ' ? 40 : 0))
          }
          break
        }
        case 'key': await page.keyboard.press(s.key); if (s.ms) await frames(s.ms); break
        case 'scroll': {
          const ms = s.ms || 900, n = Math.max(2, Math.round(ms / DT))
          const start = await page.evaluate((sel) => { const t = sel ? document.querySelector(sel) : document.scrollingElement; return t ? t.scrollTop : 0 }, s.sel || null)
          for (let k = 1; k <= n; k++) {
            await page.evaluate((sel, y) => { const t = sel ? document.querySelector(sel) : document.scrollingElement; if (t) t.scrollTop = y }, s.sel || null, start + s.dy * eio(k / n))
            await tick()
          }
          break
        }
        case 'box': await saveBox(s.name || s.sel, s.sel, i); break
        case 'mark': marks.push({ t: +now().toFixed(3), label: s.label }); break
        case 'eval': await page.evaluate(s.js); break
        case 'cursor': await setCursor(s.at ? s.at[0] : cur.x, s.at ? s.at[1] : cur.y, 1, s.on === false ? 0 : 1); break
        default: throw new Error('unknown step ' + JSON.stringify(s))
      }
    } catch (e) {
      if (s.optional) log(id, 'step', i, s.do, 'skipped:', e.message)
      else { log(id, 'step', i, s.do, 'FAILED:', e.message); throw e }
    }
    if (s.sel && typeof s.sel === 'string' && s.do !== 'box') await saveBox(s.name || s.sel, s.sel, i).catch(() => {})
    if (s.box) for (const [name, sel] of Object.entries(s.box)) await saveBox(name, sel, i).catch(() => {})
    await sampleTrack()
    stepLog.push({ i, do: s.do, at: +ts.toFixed(3), end: +now().toFixed(3), label: s.label || s.key || s.sel || s.url || '' })
  }
  if (!recording && !nFrames && !shots.length) throw new Error('nothing was recorded')
  recording = false
  const dur = clock === 'virtual' ? nFrames / fps : (Date.now() - t0) / 1000

  // real clock: resample the screencast to constant frame rate (repeat the last painted frame)
  let motionFps = null
  if (clock === 'real') {
    await cdp.send('Page.stopScreencast').catch(() => {})
    if (!shots.length) throw new Error('screencast produced no frames')
    const ts0 = shots[0].ts
    const total = Math.round(dur * fps)
    let j = 0
    for (let k = 0; k < total; k++) {
      const t = ts0 + k / fps
      while (j + 1 < shots.length && shots[j + 1].ts <= t) j++
      await writeFrame(fs.readFileSync(shots[j].file))
    }
    nFrames = total
    // painted frames per second over the busiest second: how smooth the motion really is
    let best = 0
    for (let a = 0, b = 0; a < shots.length; a++) { while (b < shots.length && shots[b].ts - shots[a].ts < 1) b++; best = Math.max(best, b - a) }
    motionFps = best
  }
  await new Promise(res => { ff.on('close', res); ff.stdin.end() })
  fs.rmSync(tmpDir, { recursive: true, force: true })
  const meta = {
    id, url: page.url(), start_url: startUrl, captured_at: new Date().toISOString(), clock, dpr, fps,
    width: W, height: H, video: path.basename(outMp4), video_px: [W * dpr, H * dpr], frames: nFrames, duration: +dur.toFixed(3),
    painted_frames: clock === 'real' ? shots.length : nFrames, motion_fps: motionFps,
    note: 'boxes and cursor are in CSS px of the ' + W + 'x' + H + ' viewport; t is seconds from the first filmed frame',
    steps: stepLog, marks, boxes, cursor, page_errors: errors.slice(0, 20),
  }
  fs.writeFileSync(path.join(OUT, id + '.json'), JSON.stringify(meta, null, 1))
  log(id, 'done', meta.duration + ' s', nFrames + ' frames', clock === 'real' ? 'motion fps ' + motionFps : '', '->', outMp4)
  if (clock === 'real' && motionFps < 24) log(id, 'WARNING: only ' + motionFps + ' painted frames per second in motion; re-run this shot with --clock virtual')
  await page.close()
  return meta
}

const browser = await puppeteer.launch({
  executablePath: findChrome(), headless: true, protocolTimeout: 600000,
  args: ['--no-sandbox', '--hide-scrollbars', '--autoplay-policy=no-user-gesture-required', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--mute-audio', '--window-size=' + W + ',' + H],
})
const only = opt('shot', null)
const results = []
try {
  for (const [i, shot] of (cfg.shots || [cfg]).entries()) {
    if (only && !only.split(',').includes(shot.id)) continue
    results.push(await shoot(browser, shot, i))
  }
} finally { await browser.close() }
fs.writeFileSync(path.join(OUT, only ? 'capture-summary-' + only.replace(/[^a-z0-9_-]+/gi, '_') + '.json' : 'capture-summary.json'), JSON.stringify(results.map(r => ({ id: r.id, duration: r.duration, clock: r.clock, motion_fps: r.motion_fps, captured_at: r.captured_at, url: r.url, page_errors: r.page_errors.length })), null, 1))
