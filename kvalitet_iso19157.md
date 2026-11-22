# Datakvalitet etter ISO 19157

Underlag til kvalitetsdelen i rapporten (pensum 2.7). Tallene kommer fra skriptene i `skript/` og filene i
`resultater/`. Hvert element er vurdert opp mot **egnethet for formålet**: å si hvor langt det er fra en topp til
nærmeste merkede fotrute, og hvor lang tid det tar å gå dit fra bilvei. Kvalitet er ikke absolutt.

## Sammendrag

| Element | Fotruter (Turrutebasen) | Topper (SSR + Copernicus) | DTM 10 | Veier (Overture) | Gangtidsmodellen |
|---|---|---|---|---|---|
| Fullstendighet | Middels: bare registrerte, stort sett merkede ruter | God: 7 253 navngitte topper med primærfaktor ≥ 30 m; 57 % av OSM-toppene og 72 % av det gamle datasettet finnes igjen innen 200–300 m | God, hele landet | God for bilvei, varierer for skogsbilvei | Bare to områder (Jotunheimen, Setesdalsheiene) |
| Logisk konsistens | Svak topologi: 4 303 delnett, 740 T-kryss uten node | God: 873 navn på samme toppunkt slått sammen | God | Middels (adgangsregler mangler ofte) | Avhenger av vann- og veimaske |
| Posisjonsnøyaktighet | Ukjent: målemetode 99 på alle segmenter | Toppunkt fra 30 m-modell; 676 flyttet over 200 m fra navnet (flagget) | Oppgitt 2–3 m i høyde | Fra OSM, typisk 5–10 m | 20 m rutenett |
| Tematisk nøyaktighet | Gradering bare på 40 %, 13 % av lengden går på bilvei | Høyde fra Copernicus, median −3 m mot OSM og mot gammelt datasett | Terrengmodell (ikke overflate) | Klasse og adgang fra OSM-tagger | Tobler: for rask i slakt, for treg i alpint terreng |
| Tidsmessig kvalitet | 448 segmenter med datafangst år 1800 (plassholder) | SSR hentet 20.11.2026 | Laserdata, ulike år | Release 2026-11-18.0 | Sommerforhold, ikke snø |

## Fotruter (Turrutebasen, Kartverket, CC BY 4.0)

| Element | Hva er målt | Resultat | Betydning for formålet |
|---|---|---|---|
| Fullstendighet | Andel merket, sammenligning med umerkede stier | 96 % av segmentene er merket. Umerkede stier (N50, OSM) er ikke med. | Datasettet svarer på «merket rute», ikke «sti». Derfor ordlyden «uten merket rute». |
| Fullstendighet (kommisjon) | Fotrute som følger vei | 13 % av lengden (7 300 km) går på bilvei, 8 % på traktorvei | Testet: med bare merkede ruter som ikke går på vei, faller andelen innen 1 km fra 21,5 % til 20,4 %. Liten effekt. |
| Logisk konsistens | Topologi med snappetoleranse 0, 1, 5 og 20 m | 4 646 delnett eksakt, 4 303 med 5 m. 740 løse ender ligger innen 5 m fra en linje uten node. | Nettet kan ikke brukes til ruteberegning uten veilag og opprydding. Gangtid er derfor regnet på rutenett, ikke graf. |
| Logisk konsistens | Korte og lange segmenter | 348 segmenter under 1 m, ett segment på 47,9 km | Påvirker ikke avstand, men viser ujevn digitalisering. |
| Posisjonsnøyaktighet | Feltene `målemetode` og `nøyaktighet` | Målemetode 99 («ikke registrert») på alle. Oppgitt nøyaktighet median 100 cm, 10 % over 10 m. | I praksis ukjent. Ved 1 km-terskelen betyr 10–20 m lite. |
| Tematisk nøyaktighet | Utfylling av gradering og rutebetydning | Gradering 40 %, rutebetydning 33 % | Kan ikke brukes som vanskelighetsgrad nasjonalt. |
| Tidsmessig kvalitet | Datafangst- og oppdateringsdato | 58 % oppdatert 2026, 30 % i 2023 (masseoppdateringer). 448 med datafangst år 1800. | Datoene sier lite om når ruta sist ble gått. |

## Topper (7 253 navngitte topper over 1 000 moh. med primærfaktor ≥ 30 m)

Opphav (lineage): bygget 20.11.2026 i `skript/00b` og `00c`. Grunnlaget er alle aktive stedsnavn i SSR av typen fjell,
topp, høyde, haug og ås (141 140 navn). Et navn blir en topp når høydemodellen (Copernicus GLO-30) har en topp over
1 000 moh. innen 300 m fra navnepunktet. Stiger terrenget helt ut til 300 m, søkes det innen 600 m. 5 392 navn i
lisider uten topp innen 600 m er tatt ut, og 873 navn som peker på samme toppunkt er slått sammen. Det gamle
datasettet med 2 997 topper hadde ukjent opphav og brukes nå bare som kontroll.

| Element | Hva er målt | Resultat | Betydning |
|---|---|---|---|
| Fullstendighet (mot OSM) | OSM-topper ≥ 1 000 m fra Overture (5 619) med SSR-topp innen 200 m | 57 % | Over en tredel av OSM-toppene mangler i utvalget: unavngitte topper, andre navnetyper eller avvikende posisjon. |
| Fullstendighet (OSM mot SSR) | SSR-topper med OSM-topp innen 200 m | 44 % | OSM er langt mindre fullstendig enn det autoritative registeret. |
| Fullstendighet (gammelt datasett) | Gamle topper med ny topp innen 300 m | 72 % (85 % uten krav til primærfaktor) | Resten er f.eks. topper der SSR bruker en annen navnetype (Buanosi, Veslfjellkyrkja). |
| Posisjonsnøyaktighet | Flytting fra navnepunkt til toppunkt | Median 37 m, 90-persentil 188 m. 676 over 200 m (flagget med ring) | Over 200 m kan navnet gjelde en annen topp enn den som ble funnet. |
| Følsomhet | Avstand til fotrute fra navnepunktet i stedet for toppunktet | 21,5 % → 21,6 % innen 1 km; 56 topper bytter klasse | Hovedtallet tåler posisjonsusikkerheten. |
| Tematisk nøyaktighet (primærfaktor) | Copernicus mot DTM 10 i Jotunheimen (2 672) og Setesdal (1 676) | Median avvik −0,2 og −0,5 m, absolutt avvik median 3 m, 90-persentil 16–20 m. Ved 30 m er 91 % og 88 % enige | Totalen over grensen er robust, enkelttopper nær 30 m er usikre. |
| Tematisk nøyaktighet | Høyde mot OSM-taggen ele og mot det gamle datasettet | Median −3 m mot begge; 57 avvik over 50 m mot OSM | Copernicus er en 30 m overflatemodell: spisse tinder blir litt for lave. |
| Tematisk nøyaktighet | Navnetype | Fjell 6 394, topp 2 046, haug 1 110, ås 519, høyde 500 | «Fjell» i SSR kan gjelde hele massivet; toppunktet er da det høyeste nær navnet. |

## DTM 10 (Kartverket, CC BY 4.0) og Copernicus DEM

| Element | Resultat | Betydning |
|---|---|---|
| Posisjon og høyde | DTM 10 er en terrengmodell fra laser og fotogrammetri, oppgitt 2–3 m i høyde. Copernicus GLO-30 er en overflatemodell (skog med). | DTM 10 brukes for gangtid. Copernicus bare til toppkontrollen, over tregrensen. |
| Oppløsning | Slått sammen til 20 m (snitt av 2×2) | Spisse tinder får urimelig helning i toppcellen. Løst ved å ta minste gangtid innen 60 m (ellers 156 t for Store Tverråtinden). |

## Veier og vann (Overture Maps, ODbL)

| Element | Resultat | Betydning |
|---|---|---|
| Fullstendighet | Jotunheimen 16 197 km bilvei av 36 746 km veier i alt; Setesdalsheiene se `gangtid_sammendrag.json` | Startpunktene er alle celler med bilvei. |
| Tematisk nøyaktighet | Filter: klasser motorway–living_street og service uten underklasse, uten private/forestry/foot | Bomveier og stengte seterveier kan bli med, private veier som er åpne kan falle ut. Bør kontrolleres mot N50 eller NVDB. |
| Logisk konsistens | Vann (innsjø, elveflate) er sperret der det ikke krysses av vei eller fotrute | Uten vannmaske «gikk» modellen over Gjende. |

## Gangtidsmodellen (eget produkt)

| Kontroll | Resultat |
|---|---|
| Glittertind | 3,8 t i modellen, virker rimelig (bør sjekkes mot DNTs oppgitte tid) |
| Galdhøpiggen | 2,1 t, trolig for raskt (modellen kjenner ikke breen på normalruta fra Juvasshytta) |
| Store Skagastølstind | 9 t, trolig for tregt, og ruta krever klatring som modellen ikke kan |
| Bre | Bre regnes som vanlig terreng i gangtiden (bare trasé-forslagene unngår bre) |

Forslag til videre kontroll: sammenlign med DNTs oppgitte gangtider for 20–30 merkede turer, og la lokalkjente
vurdere gangtidene i Setesdalsheiene.
