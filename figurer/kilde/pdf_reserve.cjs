// Lager nettkart_reserve.pdf: skjermbilder og all tekst fra panelet, til bruk hvis lenken ikke virker.
// Kjør med en lokal server på port 8767 som serverer nettkart/: node figurer/kilde/pdf_reserve.cjs
const { chromium } = require('playwright');
const path = require('path');
const fig = path.resolve(__dirname, '..');
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await (await b.newContext({ viewport: { width: 1400, height: 900 } })).newPage();
  await p.route(/cache\.kartverket\.no|ws\.geonorge|opentopomap/, (r) => r.abort());
  await p.goto('http://localhost:8767/');
  await p.waitForSelector('body[data-klar="1"]', { timeout: 120000, state: 'attached' });
  const faner = await p.evaluate(() => [...document.querySelectorAll('section[role=tabpanel]:not([data-fane=kartlag])')].map((s) => {
    const c = s.cloneNode(true);
    c.querySelectorAll('button, input, label.glider, #bakgrunner').forEach((e) => e.remove());
    return { navn: document.querySelector(`button[data-fane=${s.dataset.fane}]`).textContent, html: c.innerHTML };
  }));
  const bilder = [
    ['1_oversikt_funn.png', 'Oversikt over hele landet med fanen «Funn» og fotrutetetthet per kommune.'],
    ['2_jotunheimen.png', 'Jotunheimen: gangtid fra bilvei, fotruter, trasé-forslag og informasjonsboble for en topp.'],
    ['3_setesdal.png', 'Setesdalsheiene: samme lag som i Jotunheimen.'],
    ['4_kartlag_tetthet.png', 'Fanen «Kartlag» med tegnforklaring.'],
    ['7_mobil_kart.png', 'Mobilvisning.'],
  ];
  const html = `<!doctype html><html lang="no"><head><meta charset="utf-8"><style>
    body{font-family:Inter,Arial,sans-serif;color:#1d2329;font-size:11pt;line-height:1.45;margin:0}
    h1{font-size:22pt;margin:0 0 4pt} h2{font-size:15pt;margin:18pt 0 6pt;page-break-after:avoid}
    h3{font-size:12pt;margin:12pt 0 4pt} figure{margin:0 0 14pt;page-break-inside:avoid}
    img{width:100%;border:1px solid #ccd} figcaption{font-size:9.5pt;color:#5b6670}
    .mobil img{width:40%} table{border-collapse:collapse;margin:6pt 0} td,th{border:1px solid #ccd;padding:3pt 6pt;font-size:10pt}
    .side{page-break-before:always} .svak{color:#5b6670}
  </style></head><body>
  <h1>Stiløse topper – nettkart (reserve)</h1>
  <p>IS-930 prosjektoppgave, prototype. Nettkartet ligger på <b>https://stilose-topper.leonsmaug.workers.dev</b>.
  Denne PDF-en viser kartet og all tekst i sidepanelet, i tilfelle lenken ikke virker. Bakgrunnskartet fra Kartverket
  mangler i skjermbildene fordi de er tatt i et miljø uten tilgang til Kartverkets kartcache.</p>
  ${bilder.map(([f, t]) => `<figure class="${f.includes('mobil') ? 'mobil' : ''}"><img src="data:image/png;base64,${require("fs").readFileSync(path.join(fig, "skjermbilder", f)).toString("base64")}"><figcaption>${t}</figcaption></figure>`).join('')}
  ${faner.map((f) => `<div class="side"><h2>Fanen «${f.navn}»</h2>${f.html}</div>`).join('')}
  </body></html>`;
  const q = await (await b.newContext()).newPage();
  await q.setContent(html, { waitUntil: 'load' });
  await q.pdf({ path: path.join(fig, 'nettkart_reserve.pdf'), format: 'A4', margin: { top: '18mm', bottom: '18mm', left: '16mm', right: '16mm' }, printBackground: true });
  await b.close();
  console.log('ok');
})();
