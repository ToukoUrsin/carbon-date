import { chromium } from 'playwright';
const base = process.argv[2] || 'http://localhost:8080';
const b = await chromium.launch();
const pages = [['home', '/'], ['report-red', '/r/example/backdated-portfolio'], ['report-green', '/r/typicode/json-server'], ['method', '/method'], ['cand', '/r/example/backdated-portfolio?view=candidate']];
for (const [w, h, tag] of [[1440, 900, 'd'], [390, 844, 'm']]) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()) });
  for (const [name, path] of pages) {
    await p.goto(base + path, { waitUntil: 'networkidle' }); await p.waitForTimeout(3500);
    await p.screenshot({ path: 'dev/shots/' + name + '-' + tag + '.png', fullPage: true });
  }
  console.log(tag, 'errors', JSON.stringify(errs));
  await ctx.close();
}
await b.close();
