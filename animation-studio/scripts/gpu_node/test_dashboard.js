// Playwright UI tests for the render-node dashboard (D-044).
// Usage: node test_dashboard.js <studio_dir> <out_dir>
// The test studio needs: node/frame_totals.json (ep2 s01,s02 x10; ep4 s01..s03 x10; others s01 x8), ep2 complete with a video
// and an "edit READY" log line, ep4 14/30 frames and "ep4_swapper render start" in node/logs/render_all.log.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const studio = process.argv[2], out = process.argv[3];
const port = 8790 + Math.floor(Math.random() * 100);
const base = `http://127.0.0.1:${port}`;
const results = [];
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`); };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const py = process.env.PY || 'python3';
const start = () => spawn(py, [path.join(__dirname, 'dashboard.py'), `--port=${port}`, `--studio=${studio}`], { stdio: 'inherit' });

(async () => {
  fs.mkdirSync(out, { recursive: true });
  let srv = start();
  await sleep(2500);
  const browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: base });
    const page = await ctx.newPage();
    const errors = [];
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(base);
    await page.waitForSelector('#ep-ep1_shadows', { timeout: 10000 });
    await sleep(1200);

    // 1. the page answers its questions
    check('header says it is live', /^Live · updated/.test(await page.textContent('#conntext')), await page.textContent('#conntext'));
    check('show font loaded for titles', await page.evaluate(() => document.fonts.check('20px Show')));
    check('overall progress shown', /^\d+%$/.test(await page.textContent('#pct')), (await page.textContent('#pct')) + ' ' + await page.textContent('#sum'));
    check('summary says which episode is rendering', /rendering episode 2 of 5, The Swapper/.test(await page.textContent('#sum')), await page.textContent('#sum'));
    const segs = await page.$$eval('#reel .seg', s => s.map(x => x.textContent));
    check('reel has one segment per episode in render order', JSON.stringify(segs) === JSON.stringify(['Taker', 'Swapper', 'Listener', 'Looker', 'Shadows']), segs.join(','));
    check('rendering segment is highlighted', await page.$eval('#reel .seg[data-id=ep4_swapper]', b => b.classList.contains('rendering')));
    check('ready-to-post shows The Taker with its video', (await page.textContent('#post h2')) === 'The Taker' && !!(await page.$('#post video')));
    check('ready-to-post shows the caption', (await page.textContent('#post .caption')).includes('#inthistown'));
    check('download button names the file', (await page.getAttribute('#post a[download]', 'download')) === 'monster-town-ep2-taker.mp4');
    check('rendering-now shows The Swapper and its newest frame', (await page.textContent('#now h2')) === 'The Swapper' && await page.$eval('#now img', i => i.complete && i.naturalWidth > 0));
    check('rendering-now shows frame count', /14 of 30 frames/.test(await page.textContent('#now .info')), await page.textContent('#now .info'));
    const badges = await page.$$eval('#eps .badge', b => b.map(x => x.textContent));
    check('episode badges', JSON.stringify(badges) === JSON.stringify(['Video ready', 'Rendering', 'Queued', 'Queued', 'Queued']), badges.join(', '));
    check('no huge empty boxes: queued rows are compact', (await page.$eval('#ep-ep5_listener', r => r.getBoundingClientRect().height)) < 90);
    await page.screenshot({ path: path.join(out, 'desktop.png'), fullPage: true });

    // 1b. every finished video is reachable: row download + switcher (make ep4 ready too)
    const mt = path.join(studio, 'animation-studio/productions/monster-town/previews');
    fs.copyFileSync(path.join(mt, 'ep2_taker.mp4'), path.join(mt, 'ep4_swapper.mp4'));
    await sleep(6000);
    check('row download on the finished episode', !(await page.$eval('#ep-ep2_taker a.dl', a => a.hidden)) && (await page.getAttribute('#ep-ep2_taker a.dl', 'download')) === 'monster-town-ep2-taker.mp4');
    check('no download on unfinished rows', await page.$eval('#ep-ep5_listener a.dl', a => a.hidden));
    const chips = await page.$$eval('#post .pick button', b => b.map(x => x.textContent));
    check('switcher lists every finished video', chips.length === 2, chips.join(', '));
    await page.click('#post .pick button[data-id=ep2_taker]'); await sleep(300);
    check('switcher shows the chosen episode', (await page.textContent('#post h2')) === 'The Taker');
    await sleep(5500);
    check('choice survives a refresh', (await page.textContent('#post h2')) === 'The Taker');
    fs.unlinkSync(path.join(mt, 'ep4_swapper.mp4'));
    await sleep(5500);

    // 2. copy caption
    await page.click('#post [data-copy]');
    check('copy puts the caption on the clipboard', (await page.evaluate(() => navigator.clipboard.readText())).includes('#robloxstories'));
    check('copy confirms', (await page.textContent('#post [data-copy]')).includes('Copied'));

    // 3. media survives refreshes
    await page.$eval('#post video', v => { v.muted = true; v.dataset.m = 'same'; return v.play(); });
    const t0 = await page.$eval('#post video', v => v.currentTime);
    await sleep(11000);
    const st = await page.$eval('#post video', v => ({ m: v.dataset.m, paused: v.paused, t: v.currentTime }));
    check('playing video survives two refreshes', st.m === 'same' && !st.paused && st.t > t0 + 5, JSON.stringify(st));
    await page.$eval('#post video', v => v.pause());

    // 4. episode details: voice, script, caption; stays open
    await page.click('#ep-ep4_swapper .toggle');
    check('details open', await page.$eval('#ep-ep4_swapper', r => r.classList.contains('open')));
    check('aria-expanded follows', (await page.getAttribute('#ep-ep4_swapper .toggle', 'aria-expanded')) === 'true');
    await page.$eval('#ep-ep4_swapper audio', a => { a.muted = true; a.dataset.m = 'same'; return a.play(); });
    await page.click('#ep-ep4_swapper details summary');
    await sleep(6500);
    const d = await page.$eval('#ep-ep4_swapper', r => ({ open: r.classList.contains('open'), sc: r.querySelector('details').open, txt: r.querySelector('pre').textContent.slice(0, 30), a: r.querySelector('audio').dataset.m, playing: !r.querySelector('audio').paused }));
    check('details, script and audio survive a refresh', d.open && d.sc && d.txt.includes('Swapper') && d.a === 'same' && d.playing, JSON.stringify(d));
    await page.$eval('#ep-ep4_swapper audio', a => a.pause());
    await page.click('#reel .seg[data-id=ep3_looker]');
    await sleep(700);
    check('clicking a reel segment opens that episode', await page.$eval('#ep-ep3_looker', r => r.classList.contains('open')));
    check('queued episode has a clear empty state', (await page.textContent('#ep-ep3_looker .phone')).includes('No frames yet'));

    // 5. keyboard
    await page.focus('#ep-ep5_listener .toggle'); await page.keyboard.press('Enter');
    check('keyboard Enter opens details', await page.$eval('#ep-ep5_listener', r => r.classList.contains('open')));
    await page.keyboard.press('Tab'); await page.keyboard.press('Shift+Tab');
    const ring = await page.$eval('#ep-ep5_listener .toggle', b => getComputedStyle(b).outlineStyle);
    check('visible focus ring', ring !== 'none', ring);

    // 6. TikTok panel
    const tt = await page.textContent('#ttrows');
    check('TikTok panel lists the posted video', /HUSS/.test(tt), tt.replace(/\s+/g, ' ').slice(0, 90));

    // 7. live changes without reload: new frames, then a failed edit
    const m = path.join(studio, 'animation-studio/productions/monster-town/previews/ep4_swapper/w720/s02');
    for (let i = 5; i <= 10; i++) fs.copyFileSync(path.join(m, 'frame_00001.png'), path.join(m, `frame_${String(i).padStart(5, '0')}.png`));
    fs.appendFileSync(path.join(studio, 'node/logs/render_all.log'), '18:10:00 ep4_swapper edit start\n18:11:00 ep4_swapper edit FAILED, see ep4_swapper.edit.log (1.0 min) -> previews\\ep4_swapper.mp4\n');
    await sleep(6500);
    check('new frames counted', /20 \/ 30/.test(await page.textContent('#ep-ep4_swapper .prog .t')), await page.textContent('#ep-ep4_swapper .prog .t'));
    check('failed build shows "Needs attention"', (await page.textContent('#ep-ep4_swapper .badge')) === 'Needs attention');
    check('failure explained in details', (await page.textContent('#ep-ep4_swapper .problem')).includes('edit.log'));
    check('failure highlighted in the log', await page.$eval('#log', p => !!p.querySelector('.ln-fail')));
    check('no console errors during normal use', errors.length === 0, errors.slice(0, 3).join(' | '));

    // 8. phone
    const ph = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true });
    const pp = await ph.newPage();
    await pp.goto(base); await pp.waitForSelector('#ep-ep1_shadows'); await sleep(1000);
    check('phone: no sideways scrolling', (await pp.evaluate(() => document.documentElement.scrollWidth - innerWidth)) <= 1);
    const tap = await pp.$eval('#post [data-copy]', b => b.getBoundingClientRect().height);
    check('phone: buttons are a comfortable tap size', tap >= 34, tap + 'px');
    await pp.screenshot({ path: path.join(out, 'phone.png'), fullPage: true });
    await ph.close();

    // 9. safety
    for (const p of ['/f/../../etc/passwd', '/f/%2e%2e/%2e%2e/etc/passwd', '/f/node/../../etc/hosts', '/font/..%2f..%2fetc%2fpasswd']) {
      const r = await page.request.get(base + p);
      check(`blocks ${p}`, r.status() === 404, String(r.status()));
    }
    const range = await page.request.get(base + '/f/animation-studio/productions/monster-town/previews/ep2_taker.mp4', { headers: { Range: 'bytes=0-99' } });
    check('video seeking (HTTP range)', range.status() === 206 && (await range.body()).length === 100);

    // 10. server down, then back
    srv.kill(); await sleep(6500);
    check('lost connection is shown', /Can't reach the render node/.test(await page.textContent('#conntext')), await page.textContent('#conntext'));
    srv = start(); await sleep(8000);
    check('recovers when the server is back', /^Live/.test(await page.textContent('#conntext')), await page.textContent('#conntext'));
  } catch (e) {
    check('test run', false, String(e));
  } finally {
    await browser.close(); srv.kill();
    const failed = results.filter(r => !r.ok).length;
    fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify(results, null, 1));
    console.log(`\n${results.length - failed}/${results.length} passed`);
    process.exit(failed ? 1 : 0);
  }
})();
