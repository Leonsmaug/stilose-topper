// Stiløse topper – nettkart i EUREF89 UTM 33 (EPSG:25833) med OpenLayers 10 og proj4, begge lagt i vendor/.
// Kartet leser bare statiske filer i data/. All tekst fra datafilene escapes med esc() før den settes inn i HTML.

// ol og proj4 er globale fra vendor/ol/ol.js og vendor/proj4/proj4.js
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tall = (x, d = 0) => Number(x).toLocaleString("nb-NO", { maximumFractionDigits: d, minimumFractionDigits: d });
const harVerdi = (x) => x !== undefined && x !== null && x !== "null" && !Number.isNaN(Number(x));

// Avstandsklasser (m) og farger (viridis, nær = lys, langt = mørk). Skalaen rangerer ikke toppene.
const AVSTAND = [
  [250, "#fde725", "under 250 m"],
  [500, "#7ad151", "250–500 m"],
  [1000, "#22a884", "0,5–1 km"],
  [2000, "#2a788e", "1–2 km"],
  [5000, "#414487", "2–5 km"],
  [Infinity, "#440154", "over 5 km"],
];
// Samme farger som gangtid.png (skript/08_lag_nettkart_data.py)
const GANGTID = [["#0b3d2e", "< 1 t"], ["#2f7a4a", "1–2 t"], ["#7fb069", "2–3 t"],
  ["#e6c229", "3–4 t"], ["#e07a2f", "4–5 t"], ["#b23a48", "> 5 t"]];

document.getElementById("tegn-avstand").innerHTML = AVSTAND
  .map(([, f, t]) => `<li><i class="sirkel" style="background:${f}"></i>${t}</li>`).join("");
document.getElementById("tegn-gangtid").innerHTML = GANGTID
  .map(([f, t]) => `<li><i class="rute-flate" style="background:${f}"></i>${t}</li>`).join("");

// ---------- projeksjon og bakgrunnskart ----------
const EPSG = "EPSG:25833";
proj4.defs(EPSG, "+proj=utm +zone=33 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs");
ol.proj.proj4.register(proj4);
// Kartverkets flisrutenett i UTM 33: 21664 m/piksel på nivå 0, halveres per nivå.
const UTSTREKNING = [-2500000, 3500000, 3045984, 9045984];
ol.proj.get(EPSG).setExtent(UTSTREKNING);
const NORGE = [-90000, 6430000, 1130000, 7970000];

const bakgrunn = new ol.layer.Tile({
  source: new ol.source.XYZ({
    url: "https://cache.kartverket.no/v1/wmts/1.0.0/topograatone/default/utm33n/{z}/{y}/{x}.png",
    projection: EPSG, crossOrigin: "anonymous",
    tileGrid: new ol.tilegrid.TileGrid({
      extent: UTSTREKNING, origin: [-2500000, 9045984], tileSize: 256,
      resolutions: Array.from({ length: 18 }, (_, z) => 21664 / 2 ** z),
    }),
    attributions: '© <a href="https://www.kartverket.no/" target="_blank" rel="noopener">Kartverket</a>',
  }),
  opacity: 0.9,
});

const kart = new ol.Map({
  target: "kart",
  layers: [bakgrunn],
  view: new ol.View({
    projection: EPSG, extent: UTSTREKNING, constrainOnlyCenter: true,
    center: ol.extent.getCenter(NORGE), resolution: 1500, minResolution: 2, maxResolution: 6000,
    enableRotation: false,
  }),
  interactions: ol.interaction.defaults.defaults({ altShiftDragRotate: false, pinchRotate: false }),
  controls: ol.control.defaults.defaults({ rotate: false, attributionOptions: { collapsible: true } })
    .extend([new ol.control.ScaleLine({ units: "metric" })]),
});
window.kart = kart; // for testing og feilsøking i konsollen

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
if (!lesAdresse()) {
  const panelBredde = window.matchMedia("(max-width: 640px)").matches ? 0 : 360;
  kart.getView().fit(NORGE, { padding: [20, 20, 20, 20 + panelBredde] });
}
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
  const flagg = Number(f.get("flagg")) === 1;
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
const ruteStil = (f, res) => new ol.style.Style({
  stroke: new ol.style.Stroke({ color: "#7a4a1d", width: res > 150 ? 0.8 : res > 40 ? 1.3 : 2 }),
});

// ---------- datalag ----------
const geojson = new ol.format.GeoJSON({ dataProjection: "EPSG:4326", featureProjection: EPSG });
async function hentJson(sti) {
  const r = await fetch(sti);
  if (!r.ok) throw new Error(`${sti}: ${r.status}`);
  return r.json();
}
const vektorlag = (data, style, valg = {}) => new ol.layer.Vector({
  source: new ol.source.Vector({ features: geojson.readFeatures(data) }), style, ...valg,
});

const LAG = {};

async function lastData() {
  const [nokkel, gangtid, topper, trase, fotrute] = await Promise.all([
    "data/nokkeltall.json", "data/gangtid.json", "data/topper.geojson", "data/trase.geojson",
    "data/fotrute_jotunheimen.geojson"].map(hentJson));

  const prosent = (x) => `${tall(x * 100)} %`;
  const verdier = { topper: tall(nokkel.topper), andel_innen_1km: prosent(nokkel.andel_innen_1km),
    jotunheimen_innen_3t: prosent(nokkel.jotunheimen_innen_3t) };
  document.querySelectorAll("[data-n]").forEach((el) => {
    if (verdier[el.dataset.n]) el.textContent = verdier[el.dataset.n];
  });

  // Gangtidsflaten er allerede i UTM 33, så bildet legges rett på uten omprojisering
  LAG.gangtid = new ol.layer.Image({
    source: new ol.source.ImageStatic({ url: "data/gangtid.png", projection: EPSG,
      imageExtent: gangtid.utstrekning, interpolate: false }),
    opacity: 0.6,
  });
  LAG.fotrute = vektorlag(fotrute, ruteStil, { maxResolution: 600 });
  LAG.trase = vektorlag(trase, traseStil);
  LAG.topper = vektorlag(topper, toppStil);
  LAG.navn = new ol.layer.Vector({ source: LAG.topper.getSource(), style: navnStil, declutter: true,
    maxResolution: 80 });
  for (const id of ["gangtid", "fotrute", "trase", "topper", "navn"]) kart.addLayer(LAG[id]);

  document.querySelectorAll("[data-lag]").forEach((boks) => {
    // Navnelaget følger toppene
    const sett = () => (boks.dataset.lag === "topper" ? [LAG.topper, LAG.navn] : [LAG[boks.dataset.lag]])
      .forEach((l) => l?.setVisible(boks.checked));
    sett();
    boks.addEventListener("change", sett);
  });
  kart.once("rendercomplete", () => { document.body.dataset.klar = "1"; });
  kart.render();
}

// ---------- sprettopp ----------
const boble = document.createElement("div");
boble.className = "boble";
const overlegg = new ol.Overlay({ element: boble, positioning: "bottom-center", offset: [0, -12],
  autoPan: { animation: { duration: 200 } } });
kart.addOverlay(overlegg);
boble.addEventListener("click", (e) => {
  if (e.target.closest(".boble-lukk")) overlegg.setPosition(undefined);
});

function toppHtml(p) {
  const gang = harVerdi(p.gangtid_t)
    ? `<div>Gangtid fra bilvei: <b>${esc(tall(p.gangtid_t, 1))} t</b> (modell)</div>` : "";
  const flagg = Number(p.flagg) === 1
    ? `<div class="merk">Usikker posisjon: ${esc(tall(p.avvik_dem_m))} m til høyeste punkt i høydemodellen,
       ${esc(tall(p.avvik_ssr_m))} m til stedsnavnet i SSR.</div>` : "";
  return `<h3>${esc(p.navn)}</h3><div>${esc(tall(p.hoyde))} moh. · ${esc(p.fylke)}</div>
    <div>Nærmeste fotrute: <b>${esc(tall(p.avstand_m / 1000, 1))} km</b> i luftlinje</div>${gang}${flagg}`;
}
const traseHtml = (p) => `<h3>Trasé-forslag: ${esc(p.navn)}</h3>
  <div>Gangtid i dag ${esc(tall(p.gangtid_naa_t, 1))} t, med ny sti ${esc(tall(p.ny_gangtid_t, 1))} t</div>
  <div>Ny sti: ${esc(tall(p.ny_sti_km, 1))} km</div>
  <div class="merk">Illustrasjon av metoden, ikke vurdert for vern, eierforhold eller fare.</div>`;

function treff(pixel) {
  let funnet = null;
  kart.forEachFeatureAtPixel(pixel, (f, lag) => { funnet = { f, lag }; return true; },
    { hitTolerance: 4, layerFilter: (l) => l === LAG.topper || l === LAG.trase });
  return funnet;
}
kart.on("singleclick", (e) => {
  const t = treff(e.pixel);
  if (!t) { overlegg.setPosition(undefined); return; }
  const p = t.f.getProperties();
  boble.innerHTML = `<button class="boble-lukk" aria-label="Lukk">×</button>
    ${t.lag === LAG.topper ? toppHtml(p) : traseHtml(p)}`;
  overlegg.setPosition(t.lag === LAG.topper ? t.f.getGeometry().getCoordinates() : e.coordinate);
});
kart.on("pointermove", (e) => {
  if (e.dragging) return;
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
if (window.matchMedia("(max-width: 640px)").matches) { panel.hidden = true; vis.hidden = false; }
