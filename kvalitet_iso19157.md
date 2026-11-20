# Datakvalitet etter ISO 19157

Underlag til kvalitetsdelen i rapporten (pensum 2.7). Tallene kommer fra skriptene i `skript/` og filene i
`resultater/`. Hvert element er vurdert opp mot **egnethet for formålet**: å si hvor langt det er fra en topp til
nærmeste merkede fotrute, og hvor lang tid det tar å gå dit fra bilvei. Kvalitet er ikke absolutt.

## Sammendrag

| Element | Fotruter (Turrutebasen) | Topper (eget datasett) | DTM 10 | Veier (Overture) | Gangtidsmodellen |
|---|---|---|---|---|---|
| Fullstendighet | Middels: bare registrerte, stort sett merkede ruter | God for topper over 1 000 m, ukjent definisjon av «topp» | God, hele landet | God for bilvei, varierer for skogsbilvei | Bare to områder (Jotunheimen, Setesdalsheiene) |
| Logisk konsistens | Svak topologi: 4 303 delnett, 740 T-kryss uten node | God (ingen ugyldige punkter) | God | Middels (adgangsregler mangler ofte) | Avhenger av vann- og veimaske |
| Posisjonsnøyaktighet | Ukjent: målemetode 99 på alle segmenter | 111 flagget som usikre (SSR eller høydemodell) | Oppgitt 2–3 m i høyde | Fra OSM, typisk 5–10 m | 20 m rutenett |
| Tematisk nøyaktighet | Gradering bare på 40 %, 13 % av lengden går på bilvei | Høyde avviker median −2,7 m fra Copernicus | Terrengmodell (ikke overflate) | Klasse og adgang fra OSM-tagger | Tobler: for rask i slakt, for treg i alpint terreng |
| Tidsmessig kvalitet | 448 segmenter med datafangst år 1800 (plassholder) | Ukjent alder | Laserdata, ulike år | Release 2026-11-18.0 | Sommerforhold, ikke snø |

## Fotruter (Turrutebasen, Kartverket, CC BY 4.0)

| Element | Hva er målt | Resultat | Betydning for formålet |
|---|---|---|---|
| Fullstendighet | Andel merket, sammenligning med umerkede stier | 96 % av segmentene er merket. Umerkede stier (N50, OSM) er ikke med. | Datasettet svarer på «merket rute», ikke «sti». Derfor ordlyden «uten merket rute». |
| Fullstendighet (kommisjon) | Fotrute som følger vei | 13 % av lengden (7 300 km) går på bilvei, 8 % på traktorvei | Testet: med bare merkede ruter som ikke går på vei, faller andelen innen 1 km fra 18,8 % til 18,1 %. Liten effekt. |
| Logisk konsistens | Topologi med snappetoleranse 0, 1, 5 og 20 m | 4 646 delnett eksakt, 4 303 med 5 m. 740 løse ender ligger innen 5 m fra en linje uten node. | Nettet kan ikke brukes til ruteberegning uten veilag og opprydding. Gangtid er derfor regnet på rutenett, ikke graf. |
| Logisk konsistens | Korte og lange segmenter | 348 segmenter under 1 m, ett segment på 47,9 km | Påvirker ikke avstand, men viser ujevn digitalisering. |
| Posisjonsnøyaktighet | Feltene `målemetode` og `nøyaktighet` | Målemetode 99 («ikke registrert») på alle. Oppgitt nøyaktighet median 100 cm, 10 % over 10 m. | I praksis ukjent. Ved 1 km-terskelen betyr 10–20 m lite. |
| Tematisk nøyaktighet | Utfylling av gradering og rutebetydning | Gradering 40 %, rutebetydning 33 % | Kan ikke brukes som vanskelighetsgrad nasjonalt. |
| Tidsmessig kvalitet | Datafangst- og oppdateringsdato | 58 % oppdatert 2026, 30 % i 2023 (masseoppdateringer). 448 med datafangst år 1800. | Datoene sier lite om når ruta sist ble gått. |

## Topper (2 997 punkter over 1 000 moh.)

| Element | Hva er målt | Resultat | Betydning |
|---|---|---|---|
| Posisjonsnøyaktighet | Avstand til høyeste punkt i høydemodellen innen 300 m (Copernicus 30 m) | Median 33 m, 90-persentil 271 m | De fleste punktene ligger på toppen. |
| Posisjonsnøyaktighet | Avstand til stedsnavnet i SSR | 75 % har 0 m: SSR er trolig kilden, så kontrollen er ikke uavhengig | Bare 74 punkter avviker over 200 m. |
| Posisjonsnøyaktighet | Flagg i kartet | 111 punkter (SSR over 200 m, eller tydelig høyere punkt 200–280 m unna). 249 «skuldre» der terrenget stiger helt ut til 300 m er ikke flagget. | Usikkerheten vises som ring i kartet. |
| Følsomhet | Flytte alle toppene til DEM-toppen | Andel innen 1 km endres fra 18,8 % til 18,6 %; 27 topper bytter klasse | Hovedtallet tåler posisjonsfeilen. |
| Tematisk nøyaktighet | Høyde mot Copernicus | Median −2,7 m, 74 avviker over 50 m | Brukes ikke i analysen ut over filteret ≥ 1 000 m. |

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
