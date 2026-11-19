# CLAUDE.md – Stiløse topper

Oles prosjektoppgave i IS-930 (frist 6.12.2026). Svar, kommentarer og commit-meldinger på norsk.
Oppgaven er plan, løsningsskisse og prototyper, ikke et ferdig gjennomført prosjekt. Ole skriver rapporten selv.

- `nettkart/` publiseres med Cloudflare Pages (tom byggekommando, utdatamappe `nettkart`). Ole installerer ingenting lokalt.
- Nettkartet skal bare lese statiske filer, så lenken virker for sensor selv om Supabase er pauset.
  Hver fil < 25 MB, helst < 5 MB.
- Resultater ligger også i Supabase-prosjektet «mitt prosjekt» (tabellene `topper`, `topp_resultat`, `trase_forslag`).
- Endrer du kartdata, kjør `skript/08_lag_nettkart_data.py` og test med Playwright (Chromium i `/opt/pw-browsers`,
- Nettkartet er i EUREF89 UTM 33 (EPSG:25833) med OpenLayers og proj4 fra `nettkart/vendor/` (ingen CDN).
  Kartverkets gråtonekart i UTM 33: origo (-2500000, 9045984), 21664 m/piksel på nivå 0.
  `--use-angle=swiftshader`). Sandkassen når ikke Kartverkets cache: avbryt flisene i testen.
- Escape all tekst fra datafilene i `nettkart/app.js` med `esc()`.
- Ordlyd: «uten merket rute», aldri «lett» eller «trygg». Ingen rangering av topper etter hvor enkle de er.
- Sperret i sandkassen: hoydedata.no, wcs.geonorge.no, stac.overturemaps.org. DTM 10 hentes via
  nedlasting.geonorge.no (`POST /api/order`), Overture direkte fra S3 med s3fs.
