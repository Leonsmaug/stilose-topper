// Stiløse topper – nettkart i EUREF89 UTM 33 (EPSG:25833) med OpenLayers 10 og proj4, begge lagt i vendor/.
// Kartlagene leser bare statiske filer i data/. Punktinfo ved klikk spør Kartverkets åpne API-er
// (ws.geonorge.no); svarer de ikke, vises koordinatene likevel.
// All tekst fra datafiler og API-er escapes med esc() før den settes inn i HTML.
// ol og proj4 er globale fra vendor/ol/ol.js og vendor/proj4/proj4.js

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tall = (x, d = 0) => Number(x).toLocaleString("nb-NO", { maximumFractionDigits: d, minimumFractionDigits: d });
const harVerdi = (x) => x !== undefined && x !== null && x !== "" && x !== "null" && !Number.isNaN(Number(x));

// Avstandsklasser (m) og farger (viridis, nær = lys, langt = mørk). Skalaen rangerer ikke toppene.
const AVSTAND = [
  [250, "#fde725", "under 250 m"],
  [500, "#7ad151", "250–500 m"],
  [1000, "#22a884", "0,5–1 km"],
  [2000, "#2a788e", "1–2 km"],
  [5000, "#414487", "2–5 km"],
  [Infinity, "#440154", "over 5 km"],
];
// Samme farger som gangtid_<område>.png (skript/08_lag_nettkart_data.py)
const GANGTID = [["#0b3d2e", "< 1 t"], ["#2f7a4a", "1–2 t"], ["#7fb069", "2–3 t"],
  ["#e6c229", "3–4 t"], ["#e07a2f", "4–5 t"], ["#b23a48", "> 5 t"]];
// Fotrutetetthet per kommune (km per 100 km²), sekvensiell skala (ColorBrewer YlOrBr, 5 klasser)
const TETTHET = [[5, "#ffffd4", "under 5"], [10, "#fed98e", "5–10"], [20, "#fe9929", "10–20"],
  [40, "#d95f0e", "20–40"], [Infinity, "#993404", "over 40"]];
const GANGTID_RGB = GANGTID.map(([hex]) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)));

document.getElementById("tegn-avstand").innerHTML = AVSTAND
  .map(([, f, t]) => `<li><i class="sirkel" style="background:${f}"></i>${t}</li>`).join("");
document.getElementById("tegn-tetthet").innerHTML = TETTHET
  .map(([, f, t]) => `<li><i class="rute-flate" style="background:${f}"></i>${t}</li>`).join("");
document.getElementById("tegn-gangtid").innerHTML = GANGTID
  .map(([f, t]) => `<li><i class="rute-flate" style="background:${f}"></i>${t}</li>`).join("");

// ---------- projeksjoner og bakgrunnskart ----------
const EPSG = "EPSG:25833";
proj4.defs(EPSG, "+proj=utm +zone=33 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs");
proj4.defs("EPSG:25832", "+proj=utm +zone=32 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs");
ol.proj.proj4.register(proj4);
// Kartverkets flisrutenett i UTM 33: 21664 m/piksel på nivå 0, halveres per nivå.
const UTSTREKNING = [-2500000, 3500000, 3045984, 9045984];
ol.proj.get(EPSG).setExtent(UTSTREKNING);
const NORGE = [-90000, 6430000, 1130000, 7970000];

// Bakgrunnskart. Kartverkets cache har ferdige fliser i UTM 33. De andre finnes bare i Web Mercator
// (EPSG:3857) og omprojiseres av OpenLayers i nettleseren. OpenFreeMap og andre vektorfliser kan ikke
// omprojiseres i OpenLayers, derfor er OpenTopoMap (raster) eneste alternativ til Kartverket.
const KV_RUTENETT = new ol.tilegrid.TileGrid({
  extent: UTSTREKNING, origin: [-2500000, 9045984], tileSize: 256,
  resolutions: Array.from({ length: 18 }, (_, z) => 21664 / 2 ** z),
});
const KV_ATTR = '© <a href="https://www.kartverket.no/" target="_blank" rel="noopener">Kartverket</a>';
const OSM_ATTR = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>-bidragsytere';
const kartverket = (lag) => new ol.source.XYZ({
  url: `https://cache.kartverket.no/v1/wmts/1.0.0/${lag}/default/utm33n/{z}/{y}/{x}.png`,
  projection: EPSG, crossOrigin: "anonymous", tileGrid: KV_RUTENETT, attributions: KV_ATTR,
});
const mercator = (url, attr, maxZoom = 19) => new ol.source.XYZ({ url, crossOrigin: "anonymous", attributions: attr, maxZoom });
const BAKGRUNNER = [
  { id: "graa", navn: "Kartverket gråtone", farge: "linear-gradient(135deg,#eee,#bbb)", kilde: () => kartverket("topograatone") },
  { id: "topo", navn: "Kartverket topo", farge: "linear-gradient(135deg,#f3efe3,#b9d39c 60%,#9cc3e6)", kilde: () => kartverket("topo") },
  { id: "opentopo", navn: "OpenTopo\u00adMap", farge: "linear-gradient(135deg,#e9e3c9,#a8c48a 55%,#c29a6b)",
    kilde: () => mercator("https://tile.opentopomap.org/{z}/{x}/{y}.png",
      `${OSM_ATTR}, SRTM · stil © <a href="https://opentopomap.org" target="_blank" rel="noopener">OpenTopoMap</a> (CC BY-SA)`, 17) },
  { id: "ingen", navn: "Ingen", farge: "repeating-linear-gradient(45deg,var(--flate) 0 6px,var(--bg) 6px 12px)", kilde: () => null },
];
const bakgrunn = new ol.layer.Tile({ opacity: 0.9 });
function velgBakgrunn(id) {
  const b = BAKGRUNNER.find((x) => x.id === id) ?? BAKGRUNNER[0];
  b.lagret ??= b.kilde();
  bakgrunn.setSource(b.lagret);
  bakgrunn.setVisible(!!b.lagret);
  document.querySelectorAll("#bakgrunner button").forEach((k) => k.setAttribute("aria-checked", String(k.dataset.id === b.id)));
  try { localStorage.setItem("bakgrunn", b.id); } catch { /* privat modus o.l. */ }
}
document.getElementById("bakgrunner").innerHTML = BAKGRUNNER.map((b) =>
  `<button role="radio" aria-checked="false" data-id="${b.id}"><i style="background:${b.farge}"></i>${esc(b.navn)}</button>`).join("");
document.querySelectorAll("#bakgrunner button").forEach((k) => k.addEventListener("click", () => velgBakgrunn(k.dataset.id)));

const kart = new ol.Map({
  target: "kart",
  layers: [bakgrunn],
  view: new ol.View({
    projection: EPSG, extent: UTSTREKNING, constrainOnlyCenter: true,
    center: ol.extent.getCenter(NORGE), resolution: 1500, minResolution: 1, maxResolution: 6000,
    enableRotation: false,
  }),
  interactions: ol.interaction.defaults.defaults({ altShiftDragRotate: false, pinchRotate: false }),
  controls: ol.control.defaults.defaults({ rotate: false, attributionOptions: { collapsible: true } })
    .extend([new ol.control.ScaleLine({ units: "metric" })]),
});
window.kart = kart; // for testing og feilsøking i konsollen
{
  let lagret = null;
  try { lagret = localStorage.getItem("bakgrunn"); } catch { /* ingen lagring */ }
  velgBakgrunn(lagret ?? "graa");
}

const mobil = () => window.matchMedia("(max-width: 640px)").matches;
const tilpass = (ext) => kart.getView().fit(ext, { padding: [20, 20, 20, mobil() ? 20 : 400], duration: 400 });

// Utsnittet i adressefeltet (#oppløsning/x/y), så en lenke viser samme utsnitt
function lesAdresse() {
  const [r, x, y] = location.hash.slice(1).split("/").map(Number);
  if ([r, x, y].every(Number.isFinite) && r > 0) {
    kart.getView().setCenter([x, y]);
    kart.getView().setResolution(r);
    return true;
  }
  return false;
}
if (!lesAdresse()) kart.getView().fit(NORGE, { padding: [20, 20, 20, mobil() ? 20 : 400] });
kart.on("moveend", () => {
  const v = kart.getView();
  const [x, y] = v.getCenter();
  history.replaceState(null, "", `#${Math.round(v.getResolution())}/${Math.round(x)}/${Math.round(y)}`);
});

// ---------- stiler ----------
const fargeFor = (m) => AVSTAND.find(([grense]) => m < grense)[1];
const radius = (res) => (res > 1500 ? 2.5 : res > 400 ? 3.5 : res > 100 ? 5 : res > 30 ? 7 : 9);
const stilBuffer = new Map();
function toppStil(f, res) {
  const flagg = Number(f.get("flagg")) === 1 && res < 400; // ringene skjules i oversikten (for mange)
  const r = radius(res);
  const farge = fargeFor(f.get("avstand_m"));
  const nokkel = `${farge}|${r}|${flagg}`;
  if (!stilBuffer.has(nokkel)) {
    const stiler = [new ol.style.Style({
      image: new ol.style.Circle({
        radius: r, fill: new ol.style.Fill({ color: farge }),
        stroke: new ol.style.Stroke({ color: "rgba(0,0,0,.45)", width: 0.6 }),
      }),
    })];
    // Usikker posisjon: tydelig ring rundt punktet (beslutning Q5: usikkerheten skal synes i kartet)
    if (flagg) {
      stiler.push(new ol.style.Style({
        image: new ol.style.Circle({ radius: r + 2.5, stroke: new ol.style.Stroke({ color: "#1d2530", width: 1.4 }) }),
      }));
    }
    stilBuffer.set(nokkel, stiler);
  }
  return stilBuffer.get(nokkel);
}
// Det gamle toppsettet (2 997, ukjent opphav): trekant, hvit når en ny topp ligger innen 300 m, oransje ellers
function gammelStil(f, res) {
  const funnet = Number(f.get("funnet")) === 1;
  const r = radius(res) + 1.5;
  const nokkel = `g|${funnet}|${r}`;
  if (!stilBuffer.has(nokkel)) {
    stilBuffer.set(nokkel, new ol.style.Style({
      image: new ol.style.RegularShape({
        points: 3, radius: r + 1, fill: new ol.style.Fill({ color: funnet ? "rgba(255,255,255,.85)" : "#f08c00" }),
        stroke: new ol.style.Stroke({ color: "#1d2530", width: 1.3 }),
      }),
      zIndex: funnet ? 0 : 1,
    }));
  }
  return stilBuffer.get(nokkel);
}
// Navn i eget lag med declutter, så etiketter som kolliderer skjules i stedet for å overlappe
const navnStil = (f, res) => new ol.style.Style({
  text: new ol.style.Text({
    text: `${f.get("navn") ?? ""} ${f.get("hoyde") ?? ""}`.trim(), offsetY: radius(res) + 9,
    font: "11px system-ui, sans-serif",
    fill: new ol.style.Fill({ color: "#1d2530" }), stroke: new ol.style.Stroke({ color: "#fff", width: 3 }),
  }),
});
const traseStil = (f, res) => [
  new ol.style.Style({ stroke: new ol.style.Stroke({ color: "#c2186b", width: 3, lineDash: [6, 4] }) }),
  ...(res < 150 ? [new ol.style.Style({
    text: new ol.style.Text({
      text: `Forslag: ${f.get("navn") ?? ""}`, placement: "line", font: "11px system-ui, sans-serif",
      fill: new ol.style.Fill({ color: "#c2186b" }), stroke: new ol.style.Stroke({ color: "#fff", width: 3 }),
    }),
  })] : []),
];
const tetthetStiler = {};
function tetthetStil(f) {
  const [, farge] = TETTHET.find(([g]) => f.get("km_per_100km2") < g);
  tetthetStiler[farge] ??= new ol.style.Style({
    fill: new ol.style.Fill({ color: farge }), stroke: new ol.style.Stroke({ color: "rgba(80,50,20,.5)", width: 0.6 }),
  });
  return tetthetStiler[farge];
}
const RUTEFARGE = "#7a4a1d";
const ruteStiler = {};
function ruteStil(f, res) {
  const merket = f.get("merket") === 1;
  const b = res > 150 ? 0.7 : res > 40 ? 1.2 : res > 10 ? 1.8 : 2.4;
  const nokkel = `${merket}|${b}`;
  ruteStiler[nokkel] ??= new ol.style.Style({
    stroke: new ol.style.Stroke({ color: RUTEFARGE, width: b, lineDash: merket ? undefined : [4, 3] }),
  });
  return ruteStiler[nokkel];
}

// ---------- hjelpere for data ----------
const geojson = new ol.format.GeoJSON({ dataProjection: "EPSG:4326", featureProjection: EPSG });
async function hentJson(sti) {
  const r = await fetch(sti);
  if (!r.ok) throw new Error(`${sti}: ${r.status}`);
  return r.json();
}
const vektorlag = (data, style, valg = {}) => new ol.layer.Vector({
  source: new ol.source.Vector({ features: geojson.readFeatures(data) }), style, ...valg,
});

// Fotrute-fliser fra skript/09_fotrute_fliser.py: delta-kodede heltallskoordinater i UTM 33
function lesRuter(d) {
  return d.l.map(([ai, ...xy]) => {
    const coords = [];
    let x = 0;
    let y = 0;
    for (let i = 0; i < xy.length; i += 2) {
      x += xy[i];
      y += xy[i + 1];
      coords.push([x, y]);
    }
    const [navn, merket, vedl] = d.a[ai];
    const f = new ol.Feature(new ol.geom.LineString(coords));
    f.setProperties({ rutenavn: navn, merket, vedlikehold: vedl });
    return f;
  });
}

const LAG = {};
const FLIS_GRENSE = 60; // m/piksel: finere enn dette hentes fliser, grovere vises oversikten
const OVERSIKT_GRENSE = 1200; // m/piksel: grovere enn dette vises ingen ruter (hele landet)

// Hele Turrutebasen: oversikt (forenklet 250 m) når man er zoomet ut, fliser (5 m) når man er zoomet inn
function lagFotrute() {
  const oversikt = new ol.layer.Vector({ source: new ol.source.Vector(), style: ruteStil,
    minResolution: FLIS_GRENSE, maxResolution: OVERSIKT_GRENSE });
  const fliser = new ol.layer.Vector({ source: new ol.source.Vector(), style: ruteStil, maxResolution: FLIS_GRENSE });
  const gruppe = new ol.layer.Group({ layers: [oversikt, fliser] });
  let indeks = null;
  let oversiktHentet = false;
  const hentet = new Set();
  async function oppdater() {
    const res = kart.getView().getResolution();
    if (!gruppe.getVisible()) return;
    try {
      if (res >= FLIS_GRENSE && res < OVERSIKT_GRENSE && !oversiktHentet) {
        oversiktHentet = true;
        oversikt.getSource().addFeatures(lesRuter(await hentJson("data/fotrute/oversikt.json")));
      }
      if (res < FLIS_GRENSE) {
        indeks ??= await hentJson("data/fotrute/indeks.json");
        const [v, s, o, n] = ol.extent.buffer(kart.getView().calculateExtent(), indeks.kant_m);
        const S = indeks.flis_m;
        const nye = indeks.fliser.filter(([i, j]) => !hentet.has(`${i}_${j}`)
          && (i + 1) * S > v && i * S < o && (j + 1) * S > s && j * S < n);
        await Promise.all(nye.map(async ([i, j]) => {
          hentet.add(`${i}_${j}`);
          fliser.getSource().addFeatures(lesRuter(await hentJson(`data/fotrute/${i}_${j}.json`)));
        }));
      }
    } catch (err) {
      console.error(err);
    }
  }
  kart.on("moveend", oppdater);
  gruppe.on("change:visible", oppdater);
  return { gruppe, lag: [oversikt, fliser], fliser, oppdater };
}

// Gangtidsbildene leses også inn i et lerret, så punktinfo kan slå opp båndet der man klikker
const gangtidBilder = [];
function lesGangtidBilde(omr) {
  const img = new Image();
  img.onload = () => {
    const c = document.createElement("canvas");
    c.width = img.naturalWidth;
    c.height = img.naturalHeight;
    const ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(img, 0, 0);
    gangtidBilder.push({ ...omr, ctx, w: c.width, h: c.height });
  };
  img.src = `data/${omr.bilde}`;
}
function gangtidBand(x, y) {
  for (const b of gangtidBilder) {
    const [v, s, o, n] = b.utstrekning;
    if (x < v || x > o || y < s || y > n) continue;
    const px = Math.min(b.w - 1, Math.floor(((x - v) / (o - v)) * b.w));
    const py = Math.min(b.h - 1, Math.floor(((n - y) / (n - s)) * b.h));
    const [r, g, bl, a] = b.ctx.getImageData(px, py, 1, 1).data;
    if (a === 0) return { omrade: b.navn, band: null };
    const i = GANGTID_RGB.findIndex(([R, G, B]) => Math.abs(R - r) + Math.abs(G - g) + Math.abs(B - bl) < 12);
    return { omrade: b.navn, band: i >= 0 ? GANGTID[i][1] : null };
  }
  return null;
}

async function lastData() {
  const [nokkel, topper, trase, kommuner] = await Promise.all(
    ["data/nokkeltall.json", "data/topper.geojson", "data/trase.geojson", "data/kommuner_tetthet.geojson"].map(hentJson));
  // Det gamle toppsettet lastes først når laget slås på
  LAG.gammel = new ol.layer.Vector({ source: new ol.source.Vector(), style: gammelStil, visible: false });
  let gammelLastet = false;
  LAG.gammel.on("change:visible", async () => {
    if (!LAG.gammel.getVisible() || gammelLastet) return;
    gammelLastet = true;
    try {
      LAG.gammel.getSource().addFeatures(geojson.readFeatures(await hentJson("data/topper_gammel.geojson")));
    } catch (err) { console.error(err); gammelLastet = false; }
  });
  const gammelTekst = document.getElementById("gammel-tall");
  if (gammelTekst && nokkel.gammel_topper) {
    gammelTekst.textContent = `${tall(nokkel.gammel_funnet)} av ${tall(nokkel.gammel_topper)} (${
      tall(100 * nokkel.gammel_funnet / nokkel.gammel_topper)} %) har en ny topp innen ${tall(nokkel.gammel_treff_m)} m.`;
  }

  const prosent = (x) => `${tall(x * 100)} %`;
  const verdier = { topper: tall(nokkel.topper), andel_innen_1km: prosent(nokkel.andel_innen_1km),
    median_avstand: `${tall(nokkel.median_avstand_m / 1000, 1)} km` };
  document.querySelectorAll("[data-n]").forEach((el) => {
    if (verdier[el.dataset.n]) el.textContent = verdier[el.dataset.n];
  });

  // Ett tall og én knapp per analyseområde
  document.getElementById("omrader").innerHTML = nokkel.omrader.map((o, i) => `
    <div class="omrade"><b>${esc(prosent(o.innen_3t))}</b><span class="navn">${esc(o.navn)}</span>
      <span class="svak">av ${esc(tall(o.topper))} topper nås innen 3 t fra bilvei · median ${esc(tall(o.median_t, 1))} t</span>
      <div class="maaler" aria-hidden="true"><i style="width:${Number(o.innen_3t) * 100}%"></i></div>
      <button class="gaa-til" data-i="${i}">Vis i kartet →</button></div>`).join("");
  document.querySelectorAll(".gaa-til").forEach((k) => k.addEventListener("click", () => {
    tilpass(nokkel.omrader[Number(k.dataset.i)].utstrekning);
    if (mobil()) { panel.hidden = true; vis.hidden = false; }
  }));

  // Gangtidsflatene er allerede i UTM 33, så bildene legges rett på uten omprojisering
  LAG.gangtid = new ol.layer.Group({
    layers: nokkel.omrader.map((o) => new ol.layer.Image({
      source: new ol.source.ImageStatic({ url: `data/${o.bilde}`, projection: EPSG,
        imageExtent: o.utstrekning, interpolate: false }),
      opacity: 1,
    })),
  });
  nokkel.omrader.forEach(lesGangtidBilde);
  const rute = lagFotrute();
  LAG.fotrute = rute.gruppe;
  LAG.fotruteLag = rute.lag;
  LAG.fotruteFliser = rute.fliser;
  LAG.tetthet = vektorlag(kommuner, tetthetStil, { opacity: 0.6 });
  LAG.trase = vektorlag(trase, traseStil);
  LAG.topper = vektorlag(topper, toppStil);
  LAG.navn = new ol.layer.Vector({ source: LAG.topper.getSource(), style: navnStil, declutter: true,
    maxResolution: 80 });
  LAG.markor = new ol.layer.Vector({ source: new ol.source.Vector(), style: new ol.style.Style({
    image: new ol.style.Circle({ radius: 6, fill: new ol.style.Fill({ color: "rgba(194,24,107,.25)" }),
      stroke: new ol.style.Stroke({ color: "#c2186b", width: 2 }) }),
  }) });
  for (const id of ["tetthet", "gangtid", "fotrute", "trase", "topper", "gammel", "navn", "markor"]) kart.addLayer(LAG[id]);

  document.querySelectorAll("[data-lag]").forEach((boks) => {
    // Navnelaget følger toppene
    const sett = () => (boks.dataset.lag === "topper" ? [LAG.topper, LAG.navn] : [LAG[boks.dataset.lag]])
      .forEach((l) => l?.setVisible(boks.checked));
    sett();
    boks.addEventListener("change", sett);
  });
  const alfa = document.getElementById("flate-alfa");
  const settAlfa = () => [LAG.gangtid, LAG.tetthet].forEach((l) => l.setOpacity(Number(alfa.value)));
  alfa.addEventListener("input", settAlfa);
  settAlfa();
  rute.oppdater();
  kart.once("rendercomplete", () => { document.body.dataset.klar = "1"; });
  kart.render();
}

// ---------- sprettopp ----------
const boble = document.createElement("div");
boble.className = "boble";
const overlegg = new ol.Overlay({ element: boble, positioning: "bottom-center", offset: [0, -12],
  autoPan: { animation: { duration: 200 }, margin: 40 } });
kart.addOverlay(overlegg);
function lukkBoble() {
  overlegg.setPosition(undefined);
  LAG.markor?.getSource().clear();
}
boble.addEventListener("click", (e) => {
  if (e.target.closest(".boble-lukk")) lukkBoble();
  const kopier = e.target.closest("[data-kopier]");
  if (kopier) {
    navigator.clipboard?.writeText(kopier.dataset.kopier).then(() => { kopier.textContent = "Kopiert"; });
  }
});
const visBoble = (html, pos) => {
  boble.innerHTML = `<button class="boble-lukk" aria-label="Lukk">×</button>${html}`;
  overlegg.setPosition(pos);
};

function toppHtml(p) {
  const gang = harVerdi(p.gangtid_t)
    ? `<div>Gangtid fra bilvei: <b>${esc(tall(p.gangtid_t, 1))} t</b> (modell, ${esc(p.omrade)})</div>` : "";
  const flagg = Number(p.flagg) === 1
    ? `<div class="merk">Usikker posisjon: toppunktet i høydemodellen ligger ${esc(tall(p.flytting_m))} m
       fra navnet i SSR. Navnet kan gjelde en annen topp.</div>` : "";
  const gml = harVerdi(p.gammel_m)
    ? `<div class="svak">Nærmeste topp i det gamle toppsettet: ${esc(tall(p.gammel_m))} m unna</div>` : "";
  return `<h3>${esc(p.navn)}</h3><div>${esc(tall(p.hoyde))} moh. (høydemodell) · ${esc(p.fylke)}</div>
    <div>Nærmeste fotrute: <b>${esc(tall(p.avstand_m / 1000, 1))} km</b> i luftlinje</div>${gang}${flagg}${gml}
    <p class="svak">Klikk ved siden av toppen for punktinfo (eiendom, adresse, koordinater).</p>`;
}
const gammelHtml = (p) => `<div class="svak">Gammelt toppsett (2 997)</div><h3>${esc(p.navn)}</h3>
  <div>${esc(tall(p.hoyde))} moh. (oppgitt i det gamle datasettet)</div>
  <div>Nærmeste nye topp: <b>${esc(p.ny_navn)} ${esc(tall(p.ny_hoyde))} moh.</b>, ${esc(tall(p.ny_m))} m unna</div>
  ${Number(p.funnet) === 1 ? "" : `<div class="merk">Ingen ny topp innen 300 m</div>`}`;
const traseHtml = (p) => `<h3>Trasé-forslag: ${esc(p.navn)}</h3>
  <div>${esc(p.omrade)} · ${esc(p.kommune)}</div>
  <div>Gangtid i dag ${esc(tall(p.gangtid_naa_t, 1))} t, med ny sti ${esc(tall(p.ny_gangtid_t, 1))} t</div>
  <div>Ny sti: ${esc(tall(p.ny_sti_km, 1))} km</div>
  <div class="merk">Illustrasjon av metoden, ikke vurdert for vern, villrein, eierforhold eller fare.</div>`;
const ruteHtml = (p) => `<h3>${esc(p.rutenavn || "Fotrute uten navn")}</h3>
  <div>${Number(p.merket) === 1 ? "Merket" : "Umerket"} fotrute i Turrutebasen</div>
  ${p.vedlikehold ? `<div>Vedlikehold: ${esc(p.vedlikehold)}</div>` : ""}`;

// ---------- punktinfo: klikk i kartet utenfor en topp, et forslag eller en rute ----------
const GEONORGE = "https://ws.geonorge.no";
async function api(sti) {
  const r = await fetch(`${GEONORGE}${sti}`);
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}
const grader = (v, pos, neg) => {
  const a = Math.abs(v);
  let g = Math.floor(a);
  let m = Math.floor((a - g) * 60);
  let s = Math.round(((a - g) * 60 - m) * 600) / 10;
  if (s >= 60) { s = 0; m += 1; }
  if (m >= 60) { m = 0; g += 1; }
  return `${g}° ${String(m).padStart(2, "0")}′ ${s.toFixed(1).padStart(4, "0")}″ ${v >= 0 ? pos : neg}`;
};
const rad = (navn, verdi, kopier) => `<tr><th>${navn}</th><td>${verdi}${kopier
  ? ` <button class="kopier" data-kopier="${esc(kopier)}" title="Kopier">Kopier</button>` : ""}</td></tr>`;
const avstand = (m) => (m < 1000 ? `${tall(m)} m` : `${tall(m / 1000, 1)} km`);

function naermesteTopp(xy) {
  const f = LAG.topper?.getSource().getClosestFeatureToCoordinate(xy);
  if (!f) return null;
  const [tx, ty] = f.getGeometry().getCoordinates();
  return { navn: f.get("navn"), hoyde: f.get("hoyde"), d: Math.hypot(tx - xy[0], ty - xy[1]) };
}
function kommuneVed(xy) {
  const f = LAG.tetthet?.getSource().getFeaturesAtCoordinate(xy)[0];
  return f ? f.getProperties() : null;
}
function naermesteRute(xy) {
  // Rutene i full oppløsning er bare hentet når man er zoomet inn
  if (kart.getView().getResolution() >= FLIS_GRENSE || !LAG.fotrute?.getVisible()) return null;
  const f = LAG.fotruteFliser.getSource().getClosestFeatureToCoordinate(xy);
  if (!f) return null;
  const p = f.getGeometry().getClosestPoint(xy);
  return { navn: f.get("rutenavn"), d: Math.hypot(p[0] - xy[0], p[1] - xy[1]) };
}

let sisteKlikk = 0;
async function punktinfo(xy) {
  const nr = ++sisteKlikk;
  const [x, y] = xy.map(Math.round);
  const [lon, lat] = ol.proj.transform(xy, EPSG, "EPSG:4326");
  const [x32, y32] = ol.proj.transform(xy, EPSG, "EPSG:25832").map(Math.round);
  const [xw, yw] = ol.proj.transform(xy, EPSG, "EPSG:3857").map(Math.round);
  LAG.markor.getSource().clear();
  LAG.markor.getSource().addFeature(new ol.Feature(new ol.geom.Point(xy)));

  const koord = `<table class="info">
    ${rad("UTM 33", `Ø ${tall(x)}<br>N ${tall(y)}`, `${x} ${y}`)}
    ${rad("UTM 32", `Ø ${tall(x32)}<br>N ${tall(y32)}`, `${x32} ${y32}`)}
    ${rad("WGS 84", `${lat.toFixed(5)}, ${lon.toFixed(5)}<br>${grader(lat, "N", "S")}<br>${grader(lon, "Ø", "V")}`,
    `${lat.toFixed(6)}, ${lon.toFixed(6)}`)}
    ${rad("Web Mercator", `x ${tall(xw)}<br>y ${tall(yw)}`, `${xw} ${yw}`)}
  </table>`;
  const topp = naermesteTopp(xy);
  const rute = naermesteRute(xy);
  const gang = gangtidBand(x, y);
  const kom = kommuneVed(xy);
  const pluss = [
    kom ? rad("Fotrutetetthet", `${esc(tall(kom.km_per_100km2, 1))} km per 100 km² i ${esc(kom.kommune)}<br><span class="svak">${
      esc(tall(kom.km_rute))} km fotrute, ${esc(tall(kom.topper))} topper over 1 000 moh.</span>`) : "",
    topp ? rad("Nærmeste topp", `${esc(topp.navn)} ${esc(topp.hoyde)} moh., ${avstand(topp.d)}`) : "",
    rute ? rad("Nærmeste fotrute", `${avstand(rute.d)}${rute.navn ? ` (${esc(rute.navn)})` : ""}`) : "",
    gang ? rad("Gangtid fra bilvei", gang.band ? `${esc(gang.band)} (modell, ${esc(gang.omrade)})` : "ikke beregnet her") : "",
  ].join("");
  const norgeskart = `https://norgeskart.no/#!?project=norgeskart&layers=1002&zoom=12&lat=${y}&lon=${x}&markerLat=${y}&markerLon=${x}`;
  visBoble(`<h3>Punktinfo</h3>
    <div class="kartverket"><p class="svak">Henter høyde, eiendom og adresse fra Kartverket …</p></div>
    <h4>Koordinater (EPSG 25833, 25832, 4326, 3857)</h4>${koord}
    ${pluss ? `<h4>Fra kartets data</h4><table class="info">${pluss}</table>` : ""}
    <p class="lenker"><a href="${esc(norgeskart)}" target="_blank" rel="noopener">Åpne i Norgeskart</a></p>`, xy);

  const q = `nord=${y}&ost=${x}&koordsys=25833`;
  const svar = await Promise.allSettled([
    api(`/hoydedata/v1/punkt?${q}&geojson=false`),
    api(`/kommuneinfo/v1/punkt?${q}`),
    api(`/eiendom/v1/punkt?${q}&radius=1&treffPerSide=5`),
    api(`/adresser/v1/punktsok?lat=${lat}&lon=${lon}&radius=3000&treffPerSide=10&utkoordsys=25833`),
    api(`/stedsnavn/v1/punkt?${q}&radius=1500&treffPerSide=5&utkoordsys=25833`),
  ]);
  if (nr !== sisteKlikk || !boble.querySelector(".kartverket")) return; // nytt klikk eller boblen er lukket
  const [hoyde, kommune, eiendom, adresse, navn] = svar.map((r) => (r.status === "fulfilled" ? r.value : null));
  const rader = [];
  const h = hoyde?.punkter?.[0];
  if (h && harVerdi(h.z)) {
    rader.push(rad("Høyde", `${esc(tall(h.z, 1))} moh.<br><span class="svak">${esc(String(h.datakilde ?? "").toUpperCase())}${
      h.terreng ? `, ${esc(h.terreng)}` : ""}</span>`));
  }
  if (kommune?.kommunenavn) {
    rader.push(rad("Kommune", `${esc(kommune.kommunenavn)} (${esc(kommune.kommunenummer)})<br>${esc(kommune.fylkesnavn)}`));
  }
  const e = eiendom?.eiendom?.[0];
  if (e) {
    const tekst = e.matrikkelnummertekst || `${e.gardsnummer}/${e.bruksnummer}`;
    rader.push(rad("Matrikkelnummer", `${esc(e.kommunenummer)}-${esc(tekst)}<br><span class="svak">gnr ${
      esc(e.gardsnummer)}, bnr ${esc(e.bruksnummer)}${e.festenummer ? `, fnr ${esc(e.festenummer)}` : ""}</span>`,
    `${e.kommunenummer}-${tekst}`));
  }
  // Med utkoordsys=25833 er representasjonspunktet {lon: øst, lat: nord} i meter
  const adr = (adresse?.adresser ?? []).map((a) => ({ ...a, d: harVerdi(a.meterDistanseTilPunkt)
    ? Number(a.meterDistanseTilPunkt)
    : Math.hypot((a.representasjonspunkt?.lon ?? NaN) - x, (a.representasjonspunkt?.lat ?? NaN) - y) }))
    .filter((a) => Number.isFinite(a.d)).sort((a, b) => a.d - b.d)[0];
  if (adresse) {
    rader.push(rad("Nærmeste adresse", adr
      ? `${esc(adr.adressetekst)}<br>${esc(adr.postnummer)} ${esc(adr.poststed)} <span class="svak">(${avstand(adr.d)})</span>`
      : "ingen innen 3 km"));
  }
  const sn = (navn?.navn ?? []).slice(0, 3).map((n) => `${esc(n.stedsnavn?.[0]?.skrivemåte)} <span class="svak">${
    esc(n.navneobjekttype)}, ${avstand(n.meterFraPunkt)}</span>`);
  if (sn.length) rader.push(rad("Stedsnavn", sn.join("<br>")));
  const feil = svar.filter((r) => r.status === "rejected").length;
  boble.querySelector(".kartverket").innerHTML = `<table class="info">${rader.join("")}</table>${feil
    ? `<p class="svak">${feil} av 5 oppslag mot Kartverket svarte ikke.</p>` : ""}`;
  overlegg.panIntoView?.({ animation: { duration: 200 }, margin: 40 });
}

function treff(pixel) {
  let funnet = null;
  const finn = (filter, tol) => kart.forEachFeatureAtPixel(pixel, (f, lag) => { funnet = { f, lag }; return true; },
    { hitTolerance: tol, layerFilter: filter });
  finn((l) => l === LAG.topper || l === LAG.gammel || l === LAG.trase, 4);
  if (!funnet) finn((l) => LAG.fotruteLag?.includes(l), 3);
  return funnet;
}
kart.on("singleclick", (e) => {
  if (!LAG.topper) return;
  const t = treff(e.pixel);
  if (!t) { punktinfo(e.coordinate); return; }
  sisteKlikk += 1;
  LAG.markor.getSource().clear();
  const p = t.f.getProperties();
  if (t.lag === LAG.topper) visBoble(toppHtml(p), t.f.getGeometry().getCoordinates());
  else if (t.lag === LAG.gammel) visBoble(gammelHtml(p), t.f.getGeometry().getCoordinates());
  else if (t.lag === LAG.trase) visBoble(traseHtml(p), e.coordinate);
  else visBoble(ruteHtml(p), e.coordinate);
});
kart.on("pointermove", (e) => {
  if (e.dragging || !LAG.topper) return;
  kart.getTargetElement().style.cursor = treff(e.pixel) ? "pointer" : "";
});

lastData().catch((err) => {
  console.error(err);
  const p = document.createElement("p");
  p.className = "feil";
  p.textContent = `Klarte ikke å laste kartdata (${err.message}).`;
  document.getElementById("panel").prepend(p);
});

// ---------- panel ----------
const panel = document.getElementById("panel");
const vis = document.getElementById("vis");
document.getElementById("lukk").addEventListener("click", () => { panel.hidden = true; vis.hidden = false; });
vis.addEventListener("click", () => { panel.hidden = false; vis.hidden = true; });
if (mobil()) { panel.hidden = true; vis.hidden = false; }

// ---------- faner ----------
function visFane(navn) {
  document.querySelectorAll(".faner button").forEach((k) => k.setAttribute("aria-selected", String(k.dataset.fane === navn)));
  document.querySelectorAll("section[data-fane]").forEach((f) => { f.hidden = f.dataset.fane !== navn; });
  document.querySelector(".innhold").scrollTop = 0;
}
document.querySelectorAll(".faner button").forEach((k) => k.addEventListener("click", () => visFane(k.dataset.fane)));
