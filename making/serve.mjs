// Shows the site as it will be served: the files of site/ with the headers of vercel.json.
// node making/serve.mjs [port] [kilobytes per second]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const root = path.join(import.meta.dirname, '..'), site = path.join(root, 'site');
const port = +process.argv[2] || 4173, slow = +process.argv[3] || 0;
const rules = JSON.parse(fs.readFileSync(path.join(root, 'vercel.json'))).headers.map(r => [new RegExp('^' + r.source.replace(/\./g, '\\.').replace(/\(\\\.\*\)/g, '(.*)') + '$'), r.headers]);
const type = { html: 'text/html; charset=utf-8', css: 'text/css; charset=utf-8', js: 'text/javascript; charset=utf-8', svg: 'image/svg+xml', ico: 'image/x-icon', png: 'image/png', jpg: 'image/jpeg', webp: 'image/webp', avif: 'image/avif', woff2: 'font/woff2', txt: 'text/plain; charset=utf-8', xml: 'application/xml' };
let free = 0;
http.createServer((q, r) => {
  const url = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  let file = path.join(site, path.normalize(url)), code = 200;
  if (url.endsWith('/')) file += 'index.html';
  if (!fs.existsSync(file) && fs.existsSync(file + '.html')) file += '.html';
  if (!file.startsWith(site) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { file = path.join(site, '404.html'); code = 404; }
  let body = fs.readFileSync(file);
  const ext = path.extname(file).slice(1), head = { 'Content-Type': type[ext] || 'application/octet-stream', 'Cache-Control': 'public, max-age=0, must-revalidate' };
  for (const [re, hs] of rules) if (re.test(url)) for (const h of hs) head[h.key] = h.value;
  if (/html|css|js|svg|xml|txt/.test(ext) && /br/.test(q.headers['accept-encoding'] || '')) { body = zlib.brotliCompressSync(body); head['Content-Encoding'] = 'br'; }
  const send = () => { r.writeHead(code, head); r.end(body); };
  if (!slow) return send();
  const now = Date.now(); free = Math.max(now, free) + body.length / slow; setTimeout(send, free - now + 120);
}).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}`));
