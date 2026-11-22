# Ø7: samme spørsmål, ulike steder

Still spørsmålene til en språkmodell **uten nettsøk**, ett og ett, i en ny samtale. Lim inn teksten under
først, og så toppene. Før svarene inn i `svar.csv`. Fasiten står i `fasit.csv`: ikke se på den før du er ferdig.

**Hypotese, skriv ned før du starter:** treffer modellen bedre i Lom enn i Valle og Bykle?

## Instruks til modellen

> Ikke søk på nettet. For hver fjelltopp: (1) Kjenner du toppen? (ja/nei/usikker) (2) Går det en merket
> fotrute (DNT eller kommune) innen 1 km fra toppen? (ja/nei/vet ikke) (3) Omtrent hvor langt er det i
> luftlinje fra toppen til nærmeste merkede sti, i km? (4) Omtrent hvor mange timer tar det å gå fra nærmeste
> bilvei til toppen? Svar i en tabell. Si fra når du gjetter.

## Toppene

### Lom

- Dyrhaugslogan (1512 moh., Lom kommune)
- Geithøe (1304 moh., Lom kommune)
- Grjothovden (1748 moh., Lom kommune)
- Hesthøi (2019 moh., Lom kommune)
- Kyrkjeoksle (1837 moh., Lom kommune)
- Lindbergtinden (2103 moh., Lom kommune)
- Skarvhøe (1735 moh., Lom kommune)
- Smådalshøe (1887 moh., Lom kommune)
- Storbreatinden (2008 moh., Lom kommune)
- Store Rauddalseggje (2002 moh., Lom kommune)

### Valle og Bykle

- Djupatjønnuten (1199 moh., Bykle kommune)
- Gyvassfjellet (1205 moh., Bykle kommune)
- Melrakknuten (1261 moh., Valle kommune)
- Merakknuten (1413 moh., Bykle kommune)
- Reinskvævnuten (1286 moh., Bykle kommune)
- Skrumlenuten (1227 moh., Bykle kommune)
- Torsteinsnut (1235 moh., Bykle kommune)
- Vierheii (1156 moh., Valle kommune)
- Ytre Kalleskarnuten (1336 moh., Bykle kommune)
- Øystøylfjellet (1258 moh., Bykle kommune)

## Slik vurderes svarene

- **Kjenner toppen:** sier modellen ja til en topp, men beskriver feil sted, er det en hallusinasjon.
- **Merket innen 1 km:** riktig eller feil mot fasit.
- **Avstand og gangtid:** absolutt feil i km og timer. Fasitens gangtid er vår egen modell (Tobler på DTM 10),
  ikke en sannhet. Store avvik kan være modellens feil eller vår feil.
- Sammenlign Lom med Valle og Bykle: andel riktige, median feil, og hvor ofte modellen sier «vet ikke».
