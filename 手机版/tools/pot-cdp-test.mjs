// Runs app/src/main/assets/potoken.js in headless Chromium on a youtube.com page (emulates the app's hidden WebView origin).
// usage: node tools/pot-cdp-test.mjs videoId... → prints the JSON result
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
const ids = process.argv.slice(2);
const js = readFileSync(new URL('../app/src/main/assets/potoken.js', import.meta.url), 'utf8');
const port = 9333;
const chrome = spawn('/workspace/work/chromium.sh', ['--headless=new', '--disable-gpu', `--remote-debugging-port=${port}`, '--user-data-dir=/tmp/pot-chrome', ...(process.env.POT_PROXY ? [`--proxy-server=${process.env.POT_PROXY}`] : []),
  '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let ver; for (let i = 0; i < 40 && !ver; i++) { await sleep(500); try { ver = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch {} }
const page = ver.find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let n = 0; const pend = new Map();
ws.onmessage = ev => { const m = JSON.parse(ev.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
const send = (method, params = {}) => new Promise(r => { const id = ++n; pend.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
await send('Page.enable');
await send('Page.navigate', { url: 'https://www.youtube.com/robots.txt' });
await sleep(4000);
const loc = await send('Runtime.evaluate', { expression: 'location.href' });
console.error('page:', loc.result?.result?.value);
await send('Runtime.evaluate', { expression: js });
const r = await send('Runtime.evaluate', { expression: `shiyingPot(${JSON.stringify(ids)})`, awaitPromise: true, timeout: 60000 });
console.log(r.result?.result?.value ?? JSON.stringify(r).slice(0, 500));
chrome.kill('SIGKILL'); process.exit(0);
