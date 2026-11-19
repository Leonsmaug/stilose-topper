# Stiløse topper – nettkart

Statisk prototype (IS-930, UiA, høsten 2026). Viser avstanden fra Norges 2 997 topper over 1 000 moh. til
nærmeste fotrute i Turrutebasen, gangtid fra bilvei i Jotunheimen og fem trasé-forslag.

- `index.html`, `app.js`, `stil.css`: OpenLayers 10 og proj4 (lagt i `vendor/`), kartet er i EUREF89 UTM 33
  (EPSG:25833) med Kartverkets gråtonekart som bakgrunn.
- `data/`: statiske filer laget av `skript/08_lag_nettkart_data.py`. Ingen database trengs for å vise kartet,
  så lenken virker selv om Supabase-prosjektet er satt på pause.

## Publisering på Cloudflare Pages

Workers & Pages → Create → Pages → Import an existing Git repository → velg repoet.
Build command: tomt. Build output directory: `nettkart` (eller `/` hvis mappen ligger i roten).

## Kilder

Turrutebasen og DTM 10: Kartverket (CC BY 4.0) · Veier og vann: Overture Maps Foundation (ODbL) ·
Breatlas: NVE (NLOD) · Bakgrunnskart: © Kartverket.

Dette er ikke en turplanlegger. «Uten merket rute» sier ingenting om at en topp er lett eller trygg.
