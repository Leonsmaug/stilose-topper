// Stiløse topper – nettkart (MapLibre GL JS 4.7.1, statiske filer i data/).
// All tekst fra datafilene escapes med esc() før den settes inn i HTML.

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const tall = (x, d = 0) => Number(x).toLocaleString("nb-NO", { maximumFractionDigits: d, minimumFractionDigits: d });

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

const fargeUttrykk = ["step", ["get", "avstand_m"], AVSTAND[0][1]];
AVSTAND.slice(0, -1).forEach(([grense], i) => fargeUttrykk.push(grense, AVSTAND[i + 1][1]));

const kart = new maplibregl.Map({
  container: "kart",
  style: {
    version: 8,
    glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
    sources: {
      kartverket: {
        type: "raster", tileSize: 256, maxzoom: 18,
        tiles: ["https://cache.kartverket.no/v1/wmts/1.0.0/topograatone/default/webmercator/{z}/{y}/{x}.png"],
        attribution: "© <a href=\"https://www.kartverket.no/\">Kartverket</a>",
      },
    },
    layers: [
      { id: "bakgrunn-farge", type: "background", paint: { "background-color": "#e9ecef" } },
      { id: "bakgrunn", type: "raster", source: "kartverket", paint: { "raster-opacity": 0.9 } },
    ],
  },
  center: [11.5, 64.2],
  zoom: 4.2,
  minZoom: 3,
  maxZoom: 15,
  attributionControl: { compact: true },
  hash: true,
});
window.kart = kart; // for testing og feilsøking i konsollen
kart.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
kart.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");

const LAG = {
  topper: ["topper", "topper-flagg", "topper-navn"],
  gangtid: ["gangtid"],
  fotrute: ["fotrute"],
  trase: ["trase", "trase-navn"],
};

async function hentJson(sti) {
  const r = await fetch(sti);
  if (!r.ok) throw new Error(`${sti}: ${r.status}`);
  return r.json();
}

kart.on("load", async () => {
  const [nokkel, gangtid] = await Promise.all([hentJson("data/nokkeltall.json"), hentJson("data/gangtid.json")]);
  const prosent = (x) => `${tall(x * 100)} %`;
  const verdier = { topper: tall(nokkel.topper), andel_innen_1km: prosent(nokkel.andel_innen_1km),
    jotunheimen_innen_3t: prosent(nokkel.jotunheimen_innen_3t) };
  document.querySelectorAll("[data-n]").forEach((el) => {
    if (verdier[el.dataset.n]) el.textContent = verdier[el.dataset.n];
  });

  kart.addSource("gangtid", { type: "image", url: "data/gangtid.png", coordinates: gangtid.hjorner });
  kart.addLayer({ id: "gangtid", type: "raster", source: "gangtid",
    paint: { "raster-opacity": 0.6, "raster-resampling": "nearest", "raster-fade-duration": 0 } });

  kart.addSource("fotrute", { type: "geojson", data: "data/fotrute_jotunheimen.geojson" });
  kart.addLayer({ id: "fotrute", type: "line", source: "fotrute", minzoom: 7,
    paint: { "line-color": "#7a4a1d", "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.6, 12, 2] } });

  kart.addSource("trase", { type: "geojson", data: "data/trase.geojson" });
  kart.addLayer({ id: "trase", type: "line", source: "trase",
    paint: { "line-color": "#c2186b", "line-width": 3, "line-dasharray": [2, 1.2] } });

  kart.addSource("topper", { type: "geojson", data: "data/topper.geojson" });
  kart.addLayer({ id: "topper", type: "circle", source: "topper",
    paint: {
      "circle-color": fargeUttrykk,
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 2.5, 9, 6, 13, 9],
      "circle-stroke-color": "rgba(0,0,0,.45)", "circle-stroke-width": 0.6,
    } });
  // Usikker posisjon: tydelig ring rundt punktet (beslutning Q5: usikkerheten skal synes i kartet)
  kart.addLayer({ id: "topper-flagg", type: "circle", source: "topper", filter: ["==", ["get", "flagg"], 1],
    paint: {
      "circle-color": "rgba(0,0,0,0)",
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 4, 4.5, 9, 9, 13, 13],
      "circle-stroke-color": "#1d2530", "circle-stroke-width": 1.4,
    } });
  kart.addLayer({ id: "topper-navn", type: "symbol", source: "topper", minzoom: 9.5,
    layout: { "text-field": ["concat", ["get", "navn"], " ", ["to-string", ["get", "hoyde"]]],
      "text-size": 11, "text-offset": [0, 1.1], "text-anchor": "top", "text-font": ["Noto Sans Regular"] },
    paint: { "text-color": "#1d2530", "text-halo-color": "#fff", "text-halo-width": 1.2 } });
  kart.addLayer({ id: "trase-navn", type: "symbol", source: "trase", minzoom: 8,
    layout: { "symbol-placement": "line", "text-field": ["concat", "Forslag: ", ["get", "navn"]],
      "text-size": 11, "text-font": ["Noto Sans Regular"] },
    paint: { "text-color": "#c2186b", "text-halo-color": "#fff", "text-halo-width": 1.2 } });

  kart.on("click", "topper", (e) => {
    const p = e.features[0].properties;
    const gang = p.gangtid_t !== undefined && p.gangtid_t !== null && p.gangtid_t !== "null"
      ? `<div>Gangtid fra bilvei: <b>${esc(tall(p.gangtid_t, 1))} t</b> (modell)</div>` : "";
    const flagg = Number(p.flagg) === 1
      ? `<div class="merk">Usikker posisjon: ${esc(tall(p.avvik_dem_m))} m til høyeste punkt i høydemodellen,
         ${esc(tall(p.avvik_ssr_m))} m til stedsnavnet i SSR.</div>` : "";
    new maplibregl.Popup({ maxWidth: "280px" }).setLngLat(e.lngLat).setHTML(
      `<h3>${esc(p.navn)}</h3><div>${esc(tall(p.hoyde))} moh. · ${esc(p.fylke)}</div>
       <div>Nærmeste fotrute: <b>${esc(tall(p.avstand_m / 1000, 1))} km</b> i luftlinje</div>${gang}${flagg}`,
    ).addTo(kart);
  });
  kart.on("click", "trase", (e) => {
    const p = e.features[0].properties;
    new maplibregl.Popup({ maxWidth: "280px" }).setLngLat(e.lngLat).setHTML(
      `<h3>Trasé-forslag: ${esc(p.navn)}</h3>
       <div>Gangtid i dag ${esc(tall(p.gangtid_naa_t, 1))} t, med ny sti ${esc(tall(p.ny_gangtid_t, 1))} t</div>
       <div>Ny sti: ${esc(tall(p.ny_sti_km, 1))} km</div>
       <div class="merk">Illustrasjon av metoden, ikke vurdert for vern, eierforhold eller fare.</div>`,
    ).addTo(kart);
  });
  for (const id of ["topper", "trase"]) {
    kart.on("mouseenter", id, () => { kart.getCanvas().style.cursor = "pointer"; });
    kart.on("mouseleave", id, () => { kart.getCanvas().style.cursor = ""; });
  }

  document.querySelectorAll("[data-lag]").forEach((boks) => {
    boks.addEventListener("change", () => {
      for (const id of LAG[boks.dataset.lag]) {
        if (kart.getLayer(id)) kart.setLayoutProperty(id, "visibility", boks.checked ? "visible" : "none");
      }
    });
  });
  document.body.dataset.klar = "1";
});

const panel = document.getElementById("panel");
const vis = document.getElementById("vis");
document.getElementById("lukk").addEventListener("click", () => { panel.hidden = true; vis.hidden = false; });
vis.addEventListener("click", () => { panel.hidden = false; vis.hidden = true; });
if (window.matchMedia("(max-width: 640px)").matches) { panel.hidden = true; vis.hidden = false; }
