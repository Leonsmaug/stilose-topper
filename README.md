# Stiløse topper

Prosjektoppgave i IS-930 Geografisk IT og KI (UiA, høsten 2026). Hvor langt er det fra Norges 7 253 navngitte
topper over 1 000 moh. til nærmeste merkede fotrute i Turrutebasen, og hvor lang tid tar det å gå dit fra bilvei?

**Nettkart (prototype):** `nettkart/` publiseres på Cloudflare Workers som statiske filer (`wrangler.jsonc`, «Import a repository»). Bare statiske filer, ingen database.

## Toppene

Toppene bygges fra Sentralt stedsnavnregister (SSR, Kartverket, CC BY 4.0) og Copernicus DEM GLO-30 (steg 0b og 0c):
alle aktive navn av typen fjell, topp, høyde, haug eller ås som har en topp over 1 000 moh. i høydemodellen innen
300 m (600 m når terrenget stiger ut til 300 m). Toppunktet flyttes dit, og navn på samme toppunkt slås sammen.
Resultatet er 10 569 topper (hentet 20.11.2026). Av dem har 7 253 primærfaktor på minst 30 m (steg 0d og 0f),
og bare de er med i analysen. Primærfaktoren er regnet fra Copernicus med morfologisk rekonstruksjon og kontrollert
mot DTM 10 i Jotunheimen og Setesdal (steg 0e): median avvik 3 m, nesten samme antall over 30 m, men 9–12 % av
enkelttoppene havner på hver sin side av grensen. Et eldre datasett med 2 997 topper og ukjent opphav brukes bare
som kontroll, sammen med OpenStreetMap-toppene i Overture Maps (steg 4 og 4b).

## Hovedfunn (22.11.2026, topper med primærfaktor ≥ 30 m)

| | Resultat |
|---|---|
| Topper med fotrute innen 1 km i luftlinje | 21 % (av 7 253; 23 % av alle 10 569 uten krav til primærfaktor) |
| Median avstand til fotrute | 2,6 km |
| Flest topper uten rute innen 1 km | Innlandet (1 228) |
| Høyest andel uten rute (fylker med mange topper) | Nordland (92 %) |
| Jotunheimen (seks kommuner, 679 topper) innen 3 t fra bilvei | 51 % (median 3,0 t) |
| Setesdalsheiene (753 topper) innen 3 t fra bilvei | 67 % (median 2,4 t; Valle 61 %, Bykle 60 %) |
| Trasé-forslag, tidsgevinst | Jotunheimen 2,1–2,7 t, Setesdalsheiene 2,1–2,5 t per topp |
| Fotrutetetthet, median for 357 kommuner | 17,6 km per 100 km² (Valle 17,4, Bykle 14,7, Lom 16,4) |
| Samvariasjon tetthet og andel topper innen 1 km (Spearman, kommuner med ≥ 10 topper) | 0,72 |
| OSM-topper (Overture) med SSR-topp innen 200 m / SSR-topper med OSM-topp innen 200 m | 57 % / 44 % |
| Gamle topper (2 997) som finnes igjen innen 300 m | 72 % (85 % uten krav til primærfaktor) |

Detaljer i `resultater/*.json` og figurer i `figurer/`.

## Figurer, skjermbilder og KI-logg

- `figurer/figur_konsept.png`, `figur_arkitektur.png`, `figur_flyt.png`: utkast til figurene i løsningsskissen
  (kilde i `figurer/kilde/figurer.html`, lages med `node figurer/kilde/fig.cjs`).
- `figurer/skjermbilder/`: nettkartet 22.11.2026 (Playwright, `figurer/kilde/skjermbilder.cjs`). Bakgrunnskartet
  fra Kartverket mangler fordi skjermbildene er tatt i et miljø uten tilgang til kartcachen.
- `figurer/nettkart_reserve.pdf`: skjermbilder og all panelteksten, i tilfelle lenken ikke virker.
- `ki_logg.md`: hva KI-en gjorde, hva Ole bestemte og korrigerte, og stille feil som ble funnet.
- `ki_test/`: blindtest (Ø7) av en språkmodell uten nettsøk, 10 topper i Lom og 10 i Valle og Bykle.

## Skript (`skript/`)

| Steg | Hva |
|---|---|
| `00b_hent_ssr_topper.py` | Fjell, topper, høyder, hauger og åser fra SSR (ws.geonorge.no), kommune for kommune |
| `00c_topper_fra_ssr.py` | Toppdatasettet: toppunkt og høyde fra Copernicus, utvalg ≥ 1 000 moh., sammenslåing |
| `00d_primaerfaktor.py` | Primærfaktor per topp fra Copernicus (rekonstruksjon i vindu på 5/15/40 km) |
| `00e_primaerfaktor_dtm10.py` | Kontroll av primærfaktoren mot DTM 10 i ett analyseområde |
| `00f_filtrer_primaer.py` | Beholder toppene med primærfaktor ≥ 30 m (alle ligger i `topper_alle_4326.parquet`) |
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
