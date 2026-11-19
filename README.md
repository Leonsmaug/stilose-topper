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
| Setesdalsheiene (170 topper i Valle, Bykle og nabokommuner) innen 3 t fra bilvei | 59 % (median 2,6 t; Valle 45 %, Bykle 64 %) |
| Trasé-forslag, tidsgevinst | Jotunheimen 2,1–2,7 t, Setesdalsheiene 1,9–2,0 t per topp |
| Fotrutetetthet, median for 357 kommuner | 17,6 km per 100 km² (Valle 17,4, Bykle 14,7, Lom 16,4) |
| Samvariasjon tetthet og andel topper innen 1 km (Spearman, kommuner med ≥ 10 topper) | 0,73 |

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
- Sentralt stedsnavnregister (SSR): Kartverket
- Copernicus DEM GLO-30: © DLR/Airbus, levert under Copernicus-programmet
- Overture Maps (transportation, base/water, divisions), release 2026-11-18.0: ODbL
- Punktinfo: Kartverkets API-er på ws.geonorge.no (høydedata, kommuneinfo, eiendom, adresser, stedsnavn)
- Breatlas: NVE, NLOD
- Toppene: eget datasett med 2 997 topper over 1 000 moh.

Dette er ikke en turplanlegger. «Uten merket rute» sier ingenting om at en topp er lett, trygg eller lovlig å gå til.
