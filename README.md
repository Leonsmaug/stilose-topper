# Stiløse topper

Prosjektoppgave i IS-930 Geografisk IT og KI (UiA, høsten 2026). Hvor langt er det fra Norges 10 569 navngitte
topper over 1 000 moh. til nærmeste merkede fotrute i Turrutebasen, og hvor lang tid tar det å gå dit fra bilvei?

**Nettkart (prototype):** `nettkart/` publiseres på Cloudflare Pages. Bare statiske filer, ingen database.

## Toppene

Toppene bygges fra Sentralt stedsnavnregister (SSR, Kartverket, CC BY 4.0) og Copernicus DEM GLO-30 (steg 0b og 0c):
alle aktive navn av typen fjell, topp, høyde, haug eller ås som har en topp over 1 000 moh. i høydemodellen innen
300 m (600 m når terrenget stiger ut til 300 m). Toppunktet flyttes dit, og navn på samme toppunkt slås sammen.
Resultatet er 10 569 topper (hentet 20.11.2026). Et eldre datasett med 2 997 topper og ukjent opphav brukes bare
som kontroll, sammen med OpenStreetMap-toppene i Overture Maps (steg 4 og 4b).

## Hovedfunn (20.11.2026)

| | Resultat |
|---|---|
| Topper med fotrute innen 1 km i luftlinje | 23 % (av 10 569) |
| Median avstand til fotrute | 2,5 km |
| Flest topper uten rute innen 1 km | Innlandet (1 940) |
| Høyest andel uten rute (fylker med mange topper) | Nordland (93 %) |
| Jotunheimen (seks kommuner, 1 012 topper) innen 3 t fra bilvei | 56 % (median 2,7 t) |
| Setesdalsheiene (1 135 topper) innen 3 t fra bilvei | 69 % (median 2,3 t; Valle 67 %, Bykle 66 %) |
| Trasé-forslag, tidsgevinst | Jotunheimen 2,1–2,7 t, Setesdalsheiene 2,1–2,5 t per topp |
| Fotrutetetthet, median for 357 kommuner | 17,6 km per 100 km² (Valle 17,4, Bykle 14,7, Lom 16,4) |
| Samvariasjon tetthet og andel topper innen 1 km (Spearman, kommuner med ≥ 10 topper) | 0,73 |
| OSM-topper (Overture) med SSR-topp innen 200 m / SSR-topper med OSM-topp innen 200 m | 66 % / 35 % |
| Gamle topper (2 997) som finnes igjen innen 300 m | 85 % |

Detaljer i `resultater/*.json` og figurer i `figurer/`.

## Skript (`skript/`)

| Steg | Hva |
|---|---|
| `00b_hent_ssr_topper.py` | Fjell, topper, høyder, hauger og åser fra SSR (ws.geonorge.no), kommune for kommune |
| `00c_topper_fra_ssr.py` | Toppdatasettet: toppunkt og høyde fra Copernicus, utvalg ≥ 1 000 moh., sammenslåing |
| `00_hent_wfs.py` | Henter Fotrute og RuteInfoPunkt fra Turrutebasen-WFS (Kartverket) |
| `01_les_fotruter.py` | GML til GeoParquet, ett segment per rad |
| `02_topologi.py` | Topologi: delnett etter snappetoleranse, T-kryss uten node |
| `03_avstand_nasjonalt.py` | Avstand topp → nærmeste fotrute, kumulativ kurve, per fylke |
| `04_toppkontroll.py` | Kvalitetskontroll av toppene mot Overture/OSM og det gamle datasettet (ISO 19157) |
| `04b_overture_topper.py` | OSM-topper over 1 000 moh. fra Overture Maps (base/land, peak) til kontrollen |
| `05_hent_overture_veier.py` | Veier og vann fra Overture (GeoParquet på S3, bare relevante radgrupper) |
| `omrader.py` | Analyseområdene for gangtid (velg med `OMRADE=jotunheimen` eller `OMRADE=setesdal`) |
| `06_gangtid.py` | Gangtidsflate på DTM 10 (Tobler, 20 m), isokroner (`--uten-isokroner` for Setesdal) |
| `07_trase.py` | Trasé-forslag: minste-kostnadsvei fra rutenettet, unngår bre og > 35° |
| `08_lag_nettkart_data.py` | Datafiler til nettkartet (begge områder) |
| `09_fotrute_fliser.py` | Hele Turrutebasen som 25 km-fliser og en forenklet oversiktsfil for kartet |
| `10_tetthet.py` | Fotrutetetthet og andel topper innen 1 km per kommune (Overture kommunegrenser) |
| `11_ki_test.py` | Ø7 KI-test: spørreskjema og fasit for 10 topper i Lom og 10 i Valle/Bykle (`ki_test/`) |

Steg 05–07 kjøres én gang per område, f.eks. `OMRADE=setesdal python skript/06_gangtid.py dtm10 --uten-isokroner`.

Mellomresultatene (GeoParquet, DTM-fliser, gangtidsraster) er for store for git og ligger utenfor repoet i
`data/`. Python-avhengighetene står i `pyproject.toml` (`uv sync`, eller Colab med `pip install`).

Datakvaliteten er vurdert etter ISO 19157 i `kvalitet_iso19157.md`.

## Nettkartet

Topper farget etter avstand til fotrute, gangtid fra bilvei i begge fjellområdene, hele Turrutebasen
(fliser lastes når du zoomer inn), trasé-forslag og fotrutetetthet per kommune. Klikk i kartet uten å treffe
et objekt gir punktinfo: høyde, kommune, matrikkelnummer, nærmeste adresse, stedsnavn, koordinater i
UTM 33, UTM 32, WGS 84 og Web Mercator, og tall fra kartets egne data. Punktinfo hentes direkte fra
Kartverkets åpne API-er på ws.geonorge.no (det eneste kartet henter utenfra, i tillegg til bakgrunnskartet).

## Kilder

- Turrutebasen (Fotrute, RuteInfoPunkt): Kartverket, CC BY 4.0
- DTM 10 Terrengmodell (UTM33): Kartverket, CC BY 4.0
- Sentralt stedsnavnregister (SSR): Kartverket, CC BY 4.0 (toppene)
- Copernicus DEM GLO-30: © DLR/Airbus, levert under Copernicus-programmet
- Overture Maps (transportation, base/water, divisions), release 2026-11-18.0: ODbL
- Punktinfo: Kartverkets API-er på ws.geonorge.no (høydedata, kommuneinfo, eiendom, adresser, stedsnavn)
- Breatlas: NVE, NLOD
- Kontroll: eldre toppdatasett (2 997 topper, ukjent opphav)

Dette er ikke en turplanlegger. «Uten merket rute» sier ingenting om at en topp er lett, trygg eller lovlig å gå til.
