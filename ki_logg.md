# KI-logg: Stiløse topper

Utkast laget av Claude 22.11.2026 som grunnlag for kapitlet om KI-bruk. Ole går gjennom og retter.
Punkter merket **[sjekk]** husker Claude ikke sikkert hvem som tok initiativet til.

## Arbeidsdeling

- **Claude (Claude Code, Opus):** skrev all kode (skript 00–11, nettkart), hentet data, kjørte analysene,
  laget figurer, dokumentasjon, Supabase-tabell og Word-disposisjon.
- **Ole:** valgte oppgave og problemstilling, tok metodevalgene (grill-me 19.11.), skrev ned anslag før
  resultatene, kontrollerte resultater i kart og QGIS, og tok beslutningene om data og terskler.
  Ole skriver rapporten selv.

## Tidslinje

| Dato | Claude gjorde | Ole bestemte eller korrigerte |
|---|---|---|
| 17.11. | Fem forslag til prosjektoppgave, dypdykk i to av dem | Valgte «Stiløse topper», bare fotruter (ikke ski/sykkel), og at Claude ikke skulle røpe resultater før Ole hadde gjettet |
| 19.11. | Grill-me-runde med spørsmål om metode | Bestemte to lag (nasjonal luftlinje og gangtid i ett område), 1 km som hovedtall, at alle fotruter teller, ordlyden «uten merket rute» og ingen rangering |
| 19.11. | — | Skrev ned tre anslag før analysen (40 % innen 1 km, 60 % i Jotunheimen innen 3 t, Vestland/Finnmark) |
| 19.11. | Hentet Turrutebasen (WFS), avstandsanalyse, gangtid i Jotunheimen, trasé-forslag, nettkart, Setesdalsheiene | Ba om Setesdalsheiene som område nummer to |
| 20.11. | Nytt sidepanel, bakgrunnskart, metodetekst | Fjernet CARTO-kartene **[sjekk]** |
| 20.11. | Bygde toppene fra SSR og høydemodell (10 569) i stedet for det gamle settet på 2 997 med ukjent opphav | **[sjekk]** hvem som tok opp opphavet først |
| 21.11. | Viste det gamle settet som eget kartlag | Mente laget ikke burde være med fordi kilden er ukjent. Claude var enig og fjernet det |
| 21.11. | Regnet primærfaktor fra Copernicus (00d) | Spurte om DTM 10 burde vært brukt. Det førte til kontrollen i 00e |
| 21.11. | Laget Word-disposisjon med syntetisk tekst | — |
| 22.11. | Kjørte hele kjeden på nytt med 30 m-filteret, ny Supabase-tabell | Valgte terskel 30 m (7 253 topper) |
| 22.11. | Gjennomgang før levering, ny KI-test, figurer, skjermbilder, PDF-reserve, denne loggen | Valgte å levere som zip, med GitHub som backup |

## Stille feil KI-en gjorde, og hvordan de ble funnet

Dette er feil som ikke ga feilmelding, men gale tall. De er de viktigste eksemplene til pensumfellene.

| Feil | Hvordan den ble funnet | Rettet |
|---|---|---|
| SSR-API-et gir høyst ca. 2 500 treff per søk. Uten oppdeling per kommune manglet topper uten varsel | Antallet stemte ikke med forventet **[sjekk]** | Henting per kommune (00b) |
| Kommunenummer lest som tall mistet ledende null (0301 → 301) | Kobling mot kommuner ga tomme rader **[sjekk]** | Lest som tekst |
| Vann var ikke sperret i gangtidsflaten, så gangtiden gikk rett over innsjøer | Kartet viste korte tider over vann **[sjekk]** | Vann sperret unntatt der vei eller rute krysser (06) |
| Spisse tinder fikk opptil 156 timers gangtid, fordi helningen over eggen ble urimelig høy | Urimelige maksverdier i sammendraget | Minste gangtid innen 60 m fra toppen (06) |
| Primærfaktor i DTM 10: toppunktet fra Copernicus lå i lia, så mange topper fikk primærfaktor nær 0 | DTM 10 ga langt færre topper over terskelen enn Copernicus | Klatring til høyeste punkt i (h − 3 m)-området (00e) |
| Metodeteksten på nettsiden viste Tobler som `|s+0,05|`, mens koden bruker `|s|+0,05` | Gjennomgang 22.11. | Teksten rettet |
| KI-testen inneholdt 6 topper under 30 m primærfaktor etter at filteret kom | Gjennomgang 22.11. | Testen laget på nytt |
| `.gitignore` med `data/` utelot også `nettkart/data`, så kartet var tomt på Cloudflare | Kartet manglet data etter publisering | Endret til `/data/` |

## Hvordan resultatene ble kontrollert

- Ole skrev ned anslag før resultatene (se tabellen i nettkartet).
- Toppdatasettet ble sammenlignet med OSM-topper via Overture (04) og med det gamle settet (72 % gjenfunnet).
- Følsomhetstest: navnepunkt i stedet for toppunkt endrer hovedtallet fra 21,5 % til 21,6 %.
- Primærfaktoren ble kontrollert mot DTM 10 i to områder (00e).
- Ole så på toppene i QGIS (GeoPackage) og i nettkartet.

## Verktøy

- Claude Code i en sky-sandkasse (Python, GeoPandas, rasterio, scikit-image, Playwright). Noen kilder var
  sperret der (hoydedata.no, wcs.geonorge.no, Kartverkets kartcache), og det styrte noen valg, for eksempel
  Copernicus for primærfaktor i hele landet.
- Claude Docs for teknisk dokumentasjon og gjennomgang, Supabase for database, Cloudflare for publisering.
