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

- Austre Memurutinden (2295 moh., Lom kommune)
- Blåhøe (1437 moh., Lom kommune)
- Hesthøi (2019 moh., Lom kommune)
- Kalven (2017 moh., Lom kommune)
- Rundhøe (1820 moh., Lom kommune)
- Skarddalstinden (2087 moh., Lom kommune)
- Steinbukampen (1989 moh., Lom kommune)
- Storhøe (1774 moh., Lom kommune)
- Veslfjellet (1095 moh., Lom kommune)
- Veslivilen (1831 moh., Lom kommune)

### Valle og Bykle

- Buktenuten (1387 moh., Bykle kommune)
- Gyvassfjellet (1205 moh., Bykle kommune)
- Hallvorsnuten (1028 moh., Valle kommune)
- Nyestøylfjødd (1133 moh., Valle kommune)
- Raudrokknuten (1104 moh., Bykle kommune)
- Rundeberget (1183 moh., Bykle kommune)
- Skargjevassnuten (1293 moh., Bykle kommune)
- Smalevasseggi (1257 moh., Bykle kommune)
- Valefjell (1162 moh., Valle kommune)
- Vermålsåsen (1024 moh., Valle kommune)

## Slik vurderes svarene

- **Kjenner toppen:** sier modellen ja til en topp, men beskriver feil sted, er det en hallusinasjon.
- **Merket innen 1 km:** riktig eller feil mot fasit.
- **Avstand og gangtid:** absolutt feil i km og timer. Fasitens gangtid er vår egen modell (Tobler på DTM 10),
  ikke en sannhet. Store avvik kan være modellens feil eller vår feil.
- Sammenlign Lom med Valle og Bykle: andel riktige, median feil, og hvor ofte modellen sier «vet ikke».
