/* Run a browser game headless: load, press keys, take screenshots, collect errors and sounds.
   Needs Node 22+ and an installed Chrome, Edge or Chromium. Installs nothing.

   node browser_test.mjs --dir dist --keys KeyW:1500,Space:500 --out build/shots
   node browser_test.mjs --url http://localhost:5173 --scenario checks.mjs
   node browser_test.mjs --dir dist --eval "window.__game.player.position"

   --dir serves a built folder; --url uses a running server. --browser gives a path to the browser.
   --wait ms after load (2000), or --ready "window.__game" to go on as soon as that is true (60 s at most).
   --size 1280x720. Exit code 1 on page errors or a throwing scenario.
   --frames times.json records three runs of frame times after the scenario for perf_compare.py: no frame cap,
   and each frame waits for the graphics card (WebGL), so it is processor plus card. Good for before and after;
   in play the two overlap and frames are shorter. Record one test at a time. --gpu high asks for the
   stronger card of a laptop; the card in use is printed, since numbers from another card, or from
   software rendering, cannot be compared.

   A scenario is a module: export default async ({ ev, key, shot, sleep, sounds }) => { ... }
     ev(js)            evaluate in the page (promises awaited), returns JSON values
     key(code, down)   hold or release, e.g. key('KeyW', true)
     shot(name)        screenshot      sounds()   [{ ms, seconds, src }] started so far
   Throw to fail. */
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = {};
const known = ['dir', 'url', 'keys', 'scenario', 'eval', 'out', 'browser', 'wait', 'size', 'frames', 'gpu', 'ready'];
for (let i = 2; i < process.argv.length; i += 2) {
  const k = process.argv[i].replace(/^--/, '');
  if (k === 'help' || !known.includes(k) || process.argv[i + 1] === undefined) {
    console.log(readFileSync(import.meta.filename, 'utf8').split('*/')[0].slice(3));
    process.exit(k === 'help' ? 0 : 2);
  }
  args[k] = process.argv[i + 1];
}
if (!args.dir === !args.url) { console.error('Give either --dir or --url'); process.exit(2); }
if (typeof WebSocket === 'undefined') { console.error('Needs Node 22 or newer'); process.exit(2); }

function findBrowser() {
  if (args.browser) return args.browser;
  const env = process.env, list = [];
  for (const base of [env.ProgramFiles, env['ProgramFiles(x86)'], env.LOCALAPPDATA].filter(Boolean))
    list.push(path.join(base, 'Google/Chrome/Application/chrome.exe'), path.join(base, 'Microsoft/Edge/Application/msedge.exe'));
  list.push('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/microsoft-edge');
  for (const root of [env.LOCALAPPDATA && path.join(env.LOCALAPPDATA, 'ms-playwright'), path.join(homedir(), '.cache/ms-playwright'), path.join(homedir(), 'Library/Caches/ms-playwright')])
    if (root && existsSync(root))
      for (const d of readdirSync(root).filter(d => d.startsWith('chromium-')))
        list.push(...['chrome-win64/chrome.exe', 'chrome-win/chrome.exe', 'chrome-linux64/chrome', 'chrome-linux/chrome'].map(p => path.join(root, d, p)));
  return list.find(existsSync);
}
const exe = findBrowser();
if (!exe) { console.error('No Chrome, Edge or Chromium found; pass --browser'); process.exit(2); }

const TYPES = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', wasm: 'application/wasm',
  png: 'image/png', jpg: 'image/jpeg', svg: 'image/svg+xml', webp: 'image/webp', wav: 'audio/wav', ogg: 'audio/ogg', mp3: 'audio/mpeg', glb: 'model/gltf-binary' };
let server, url = args.url;
if (args.dir) {
  const root = path.resolve(args.dir);
  server = createServer((req, res) => {
    let file = path.join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (existsSync(file) && statSync(file).isDirectory()) file = path.join(file, 'index.html');
    if ((file !== root && !file.startsWith(root + path.sep)) || !existsSync(file)) { res.writeHead(404).end(); return; }
    res.writeHead(200, { 'content-type': TYPES[path.extname(file).slice(1).toLowerCase()] ?? 'application/octet-stream' }).end(readFileSync(file));
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  url = `http://127.0.0.1:${server.address().port}/`;
}

const sleep = ms => new Promise(r => setTimeout(r, ms));
const out = path.resolve(args.out ?? 'browser-test');
const [w, h] = (args.size ?? '1280x720').split('x');
const profile = mkdtempSync(path.join(tmpdir(), 'game-test-'));
const chrome = spawn(exe, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--mute-audio',
  '--autoplay-policy=no-user-gesture-required', '--enable-unsafe-swiftshader', ...(args.frames ? ['--disable-frame-rate-limit', '--disable-gpu-vsync'] : []), ...(args.gpu === 'high' ? ['--force_high_performance_gpu'] : []), `--window-size=${w},${h}`, 'about:blank'], { stdio: 'ignore' });
const problems = [];
let ws;
try {
  let page;
  for (let i = 0; i < 80 && !page; i++) {
    await sleep(150);
    try {
      const port = readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0];
      page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page');
    } catch { /* still starting */ }
  }
  if (!page) throw new Error('The browser did not start');
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = () => no(new Error('No connection to the browser')); });
  const waiting = new Map();
  let id = 0;
  ws.onmessage = ({ data }) => {
    const m = JSON.parse(data), p = m.params;
    if (m.id) { waiting.get(m.id)(m); waiting.delete(m.id); }
    else if (m.method === 'Runtime.exceptionThrown') problems.push(p.exceptionDetails.exception?.description ?? p.exceptionDetails.text);
    else if (m.method === 'Runtime.consoleAPICalled' && p.type === 'error') problems.push(p.args.map(a => a.value ?? a.description).join(' '));
    else if (m.method === 'Log.entryAdded' && p.entry.level === 'error' && !/favicon/.test(p.entry.url ?? '')) problems.push(`${p.entry.text} ${p.entry.url ?? ''}`);
  };
  const send = (method, params = {}) => new Promise((ok, no) => {
    waiting.set(++id, m => m.error ? no(new Error(`${method}: ${m.error.message}`)) : ok(m.result));
    ws.send(JSON.stringify({ id, method, params }));
  });
  const ev = async expression => {
    const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  const key = (code, down) => {
    const name = /^Key/.test(code) ? code.slice(3).toLowerCase() : /^Digit/.test(code) ? code.slice(5) : code === 'Space' ? ' ' : code.replace(/(Left|Right)$/, m => code.startsWith('Arrow') ? m : '');
    return send('Input.dispatchKeyEvent', { type: down ? 'keyDown' : 'keyUp', code, key: name });
  };
  const shot = async name => {
    mkdirSync(out, { recursive: true });
    const file = path.join(out, `${name}.png`);
    writeFileSync(file, Buffer.from((await send('Page.captureScreenshot')).data, 'base64'));
    console.log(`screenshot ${file}`);
  };
  const sounds = () => ev('window.__sounds');
  await Promise.all([send('Runtime.enable'), send('Log.enable'), send('Page.enable')]);
  await send('Page.addScriptToEvaluateOnNewDocument', { source: `window.__sounds = []; window.__contexts = [];
    { const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...a) { const g = get.call(this, kind, ...a); if (g && /^webgl/.test(kind) && !__contexts.includes(g)) __contexts.push(g); return g; }; }
    { const start = AudioBufferSourceNode.prototype.start, play = HTMLMediaElement.prototype.play, ms = () => Math.round(performance.now());
      AudioBufferSourceNode.prototype.start = function (...a) { __sounds.push({ ms: ms(), seconds: +(this.buffer?.duration ?? 0).toFixed(3), src: 'buffer' }); return start.apply(this, a); };
      HTMLMediaElement.prototype.play = function () { __sounds.push({ ms: ms(), seconds: this.duration || 0, src: this.currentSrc || this.src }); return play.call(this); }; }` });
  const nav = await send('Page.navigate', { url });
  if (nav.errorText) throw new Error(`${url}: ${nav.errorText}`);
  if (args.ready) {
    const end = Date.now() + 60000;
    while (!(await ev(`(() => { try { return !!(${args.ready}); } catch { return false; } })()`).catch(() => false))) {
      if (Date.now() > end || problems.length) throw new Error(`not ready: ${args.ready}`);
      await sleep(100);
    }
  }
  await sleep(Number(args.wait ?? (args.ready ? 200 : 2000)));
  const gpu = await ev(`(() => { const g = document.createElement('canvas').getContext('webgl2'), e = g?.getExtension('WEBGL_debug_renderer_info'), n = e && g.getParameter(e.UNMASKED_RENDERER_WEBGL); g?.getExtension('WEBGL_lose_context')?.loseContext(); window.__contexts = window.__contexts.filter(c => c !== g); return n || 'unknown'; })()`);
  console.log(`graphics ${gpu}`);
  await shot('start');
  for (const step of args.keys?.split(',') ?? []) {
    const [code, ms = '300'] = step.split(':');
    await key(code, true);
    await sleep(Number(ms) / 2);
    await shot(`key-${code}`);
    await sleep(Number(ms) / 2);
    await key(code, false);
  }
  if (args.scenario) await (await import(pathToFileURL(path.resolve(args.scenario)))).default({ ev, key, shot, sleep, sounds });
  if (args.eval) console.log('eval', JSON.stringify(await ev(args.eval)));
  if (args.frames) {
    const runs = [];
    for (let i = 0; i < 3; i++) runs.push(await ev(`new Promise(done => { const t = [], end = performance.now() + 12000; let last = 0; const step = () => { for (const g of window.__contexts) { const f = g.READ_FRAMEBUFFER, was = f && g.getParameter(g.READ_FRAMEBUFFER_BINDING); if (f) g.bindFramebuffer(f, null); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); if (f) g.bindFramebuffer(f, was); } const now = performance.now(); if (last) t.push(+(now - last).toFixed(2)); last = now; t.length < 600 && now < end ? requestAnimationFrame(step) : done(t.slice(20)); }; requestAnimationFrame(step); })`));
    mkdirSync(path.dirname(path.resolve(args.frames)), { recursive: true });
    writeFileSync(path.resolve(args.frames), JSON.stringify(runs));
    const all = runs.flat().sort((a, b) => a - b);
    console.log(`frames ${all.length}, median ${all[all.length >> 1]} ms, on ${gpu}${/swiftshader|basic render/i.test(gpu) ? ' (SOFTWARE rendering: not a measurement of the game)' : ''}`);
  }
  const played = {};
  for (const s of await sounds()) { const n = `${s.src} ${s.seconds}s`; played[n] = (played[n] ?? 0) + 1; }
  console.log('sounds started', JSON.stringify(played));
} catch (e) {
  problems.push(`Test stopped: ${e.message}`);
} finally {
  ws?.close();
  server?.close();
  const gone = new Promise(r => chrome.once('exit', r));
  chrome.kill();
  await Promise.race([gone, sleep(3000)]);
  try { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { /* temp folder, still locked */ }
}
for (const p of new Set(problems)) console.log(`PAGE ERROR ${p}`);
console.log(problems.length ? 'FAILED' : 'OK: no page errors');
process.exit(problems.length ? 1 : 0);
