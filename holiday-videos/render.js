// Χρήση: node render.js <html> <out.mp4> [--dur 30] [--fps 30] [--audio x.wav] [--stills 3,8,12]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

(async () => {
  const [html, out, ...rest] = process.argv.slice(2);
  const opt = { dur: 30, fps: 30, stills: null, audio: null };
  for (let i = 0; i < rest.length; i += 2) opt[rest[i].replace('--', '')] = rest[i + 1];
  const dur = +opt.dur, fps = +opt.fps;

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('console', m => console.log('[page]', m.text()));
  page.on('pageerror', e => console.error('[pageerror]', e.message));
  // τοπικός static server (το file:// «μολύνει» το canvas και μπλοκάρει το toDataURL)
  const http = require('http');
  const root = path.dirname(path.resolve(html));
  const types = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.woff2': 'font/woff2' };
  const srv = http.createServer((q, r) => {
    const f = path.join(root, decodeURIComponent(q.url.split('?')[0]));
    if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
  }).listen(0);
  await new Promise(r => srv.once('listening', r));
  await page.goto(`http://127.0.0.1:${srv.address().port}/${path.basename(html)}`);
  await page.evaluate(() => window.ready);

  const frame = async t => {
    const d = await page.evaluate(t => { window.draw(t); return document.querySelector('canvas').toDataURL('image/jpeg', 0.93); }, t);
    return Buffer.from(d.split(',')[1], 'base64');
  };

  if (opt.stills) {
    fs.mkdirSync(out, { recursive: true });
    for (const s of opt.stills.split(',')) fs.writeFileSync(path.join(out, `t${s}.jpg`), await frame(+s));
    await browser.close(); srv.close();
    return;
  }

  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    ...(opt.audio ? ['-i', opt.audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest'] : []),
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(dur * fps);
  for (let i = 0; i < n; i++) {
    const buf = await frame(i / fps);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(`frame ${i}/${n}`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close(); srv.close();
  console.log('done', out);
})();
