const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 1400, height: 900 }, deviceScaleFactor: 2 })).newPage();
  await p.goto('file://' + __dirname + '/figurer.html');
  for (const id of ['konsept', 'arkitektur', 'flyt']) await (await p.$('#' + id)).screenshot({ path: `${__dirname}/../figur_${id}.png` });
  await b.close();
})();
