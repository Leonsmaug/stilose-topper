# Stiløse topper

Prosjektoppgave i IS-930 Geografisk IT og KI (UiA, høsten 2026). Hvor langt er det fra Norges 2 997 topper
over 1 000 moh. til nærmeste merkede fotrute i Turrutebasen, og hvor lang tid tar det å gå dit fra bilvei?

**Nettkart (prototype):** `nettkart/` publiseres på Cloudflare Pages. Bare statiske filer, ingen database.

## Hovedfunn (19.11.2026)

| | Resultat |
|---|---|
| Topper med fotrute innen 1 km i luftlinje | 19 % (562 av 2 997) |
| Median avstand til fotrute | 2,7 km |
| Flest topper uten rute innen 1 km | Innlandet (626) |
| Høyest andel uten rute (fylker med mange topper) | Nordland (95 %) |
| Jotunheimen (seks kommuner, 472 topper) innen 3 t fra bilvei | 44 % |
| Trasé-forslag, tidsgevinst | 2,1–2,7 t per topp |

Detaljer i `resultater/*.json` og figurer i `figurer/`.

## Skript (`skript/`)

| Steg | Hva |
|---|---|
| `00_hent_wfs.py` | Henter Fotrute og RuteInfoPunkt fra Turrutebasen-WFS (Kartverket) |
| `01_les_fotruter.py` | GML til GeoParquet, ett segment per rad |
| `02_topologi.py` | Topologi: delnett etter snappetoleranse, T-kryss uten node |
| `03_avstand_nasjonalt.py` | Avstand topp → nærmeste fotrute, kumulativ kurve, per fylke |
| `04_toppkontroll.py` | Toppenes posisjon mot SSR og Copernicus DEM (ISO 19157) |
| `05_hent_overture_veier.py` | Veier og vann fra Overture (GeoParquet på S3, bare relevante radgrupper) |
| `06_gangtid_jotunheimen.py` | Gangtidsflate på DTM 10 (Tobler, 20 m), isokroner |
| `07_trase.py` | Trasé-forslag: minste-kostnadsvei fra rutenettet, unngår bre og > 35° |
| `08_lag_nettkart_data.py` | Datafiler til nettkartet |

Mellomresultatene (GeoParquet, DTM-fliser, gangtidsraster) er for store for git og ligger utenfor repoet i
`data/`. Python-pakker: geopandas, pyogrio, shapely, numpy, pandas, pyarrow, s3fs, rasterio, scikit-image,
networkx, scipy, matplotlib, pillow, pyproj.

## Kilder

- Turrutebasen (Fotrute, RuteInfoPunkt): Kartverket, CC BY 4.0
- DTM 10 Terrengmodell (UTM33): Kartverket, CC BY 4.0
- Sentralt stedsnavnregister (SSR): Kartverket
- Copernicus DEM GLO-30: © DLR/Airbus, levert under Copernicus-programmet
- Overture Maps (transportation, base/water), release 2026-11-18.0: ODbL
- Breatlas: NVE, NLOD
- Toppene: eget datasett med 2 997 topper over 1 000 moh.

Dette er ikke en turplanlegger. «Uten merket rute» sier ingenting om at en topp er lett, trygg eller lovlig å gå til.
