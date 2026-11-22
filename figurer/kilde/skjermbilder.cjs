const { chromium } = require('playwright');
const ut = process.argv[2];
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
    proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost' } : undefined });
  const feil = [];
  async function side(vp, dpr) {
    const ctx = await b.newContext({ viewport: vp, ignoreHTTPSErrors: true, deviceScaleFactor: dpr });
    const p = await ctx.newPage();
    p.on('pageerror', (e) => feil.push(String(e)));
    await p.route(/cache\.kartverket\.no|ws\.geonorge/, (r) => r.abort());
    await p.goto('http://localhost:8767/');
    await p.waitForSelector('body[data-klar="1"]', { timeout: 120000, state: 'attached' });
    if (vp.width < 600) { await p.waitForTimeout(4000); return [ctx, p]; }
    await p.click('button[data-fane=kartlag]');
    await p.click('#bakgrunner button[data-id=opentopo]');
    await p.click('button[data-fane=funn]');
    await p.waitForTimeout(4000);
    return [ctx, p];
  }
  let [ctx, p] = await side({ width: 1400, height: 900 }, 2);
  await p.click('button[data-fane=kartlag]');
  await p.click('input[data-lag=tetthet] + span');
  await p.click('button[data-fane=funn]');
  await p.waitForTimeout(3000);
  await p.screenshot({ path: `${ut}/1_oversikt_funn.png` });
  await p.click('button[data-fane=kartlag]');
  await p.click('input[data-lag=tetthet] + span');
  await p.click('button[data-fane=funn]');
  const kn = await p.$$('#omrader button');
  await kn[0].click(); await p.waitForTimeout(5000);
  const px = await p.evaluate(() => {
    const ext = kart.getView().calculateExtent();
    const f = LAG.topper.getSource().getFeatures().filter((f) => ol.extent.containsCoordinate(ext, f.getGeometry().getCoordinates()) && f.get('gangtid_t') != null);
    const g = f.find((x) => x.get('navn') === 'Hesthøi') || f[Math.floor(f.length / 2)];
    return kart.getPixelFromCoordinate(g.getGeometry().getCoordinates());
  });
  const r = await (await p.$('#kart')).boundingBox();
  await p.mouse.click(r.x + px[0], r.y + px[1]); await p.waitForTimeout(1500);
  await p.screenshot({ path: `${ut}/2_jotunheimen.png` });
  await p.click('.boble-lukk');
  await kn[kn.length - 1].click(); await p.waitForTimeout(5000);
  await p.screenshot({ path: `${ut}/3_setesdal.png` });
  await p.click('button[data-fane=kartlag]');
  await p.click('input[data-lag=tetthet] + span');
  await p.evaluate(() => kart.getView().fit([-80000, 6450000, 1100000, 7950000]));
  await p.waitForTimeout(5000);
  await p.screenshot({ path: `${ut}/4_kartlag_tetthet.png` });
  await p.click('button[data-fane=metode]'); await p.waitForTimeout(500);
  await p.screenshot({ path: `${ut}/5_metode.png` });
  await p.click('button[data-fane=om]'); await p.waitForTimeout(500);
  await p.screenshot({ path: `${ut}/6_om.png` });
  await ctx.close();
  [ctx, p] = await side({ width: 390, height: 800 }, 3);
  await p.screenshot({ path: `${ut}/7_mobil_kart.png` });
  await p.click('#vis'); await p.waitForTimeout(800);
  await p.screenshot({ path: `${ut}/8_mobil_panel.png` });
  await ctx.close();
  console.log('feil', feil); await b.close();
})();
