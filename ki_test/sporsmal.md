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

- Kniven (2133 moh., Lom kommune)
- Kvitingskjølen (2064 moh., Lom kommune)
- Mjefjellsknubban (1247 moh., Lom kommune)
- Nørdre Bukkehøe (2100 moh., Lom kommune)
- Spiterhøe (2033 moh., Lom kommune)
- Store Tverråtinden (2309 moh., Lom kommune)
- Svarttinden (1936 moh., Lom kommune)
- Søre Smørstabbtindan (2033 moh., Lom kommune)
- Vestre Skardstinden (2221 moh., Lom kommune)
- Ymelsfjellet (2060 moh., Lom kommune)

### Valle og Bykle

- Beinleinuten (1303 moh., Valle kommune)
- Den svarte nuten (1083 moh., Valle kommune)
- Glitbjørgsnutane, øystre (1210 moh., Bykle kommune)
- Hyttenuten (1163 moh., Bykle kommune)
- Maurliristi (1002 moh., Bykle kommune)
- Nuten (1136 moh., Valle kommune)
- Riskefjell (1113 moh., Valle kommune)
- Skarveheii (1142 moh., Valle kommune)
- Skrenuten (1215 moh., Bykle kommune)
- Urevassnutane (1389 moh., Bykle kommune)

## Slik vurderes svarene

- **Kjenner toppen:** sier modellen ja til en topp, men beskriver feil sted, er det en hallusinasjon.
- **Merket innen 1 km:** riktig eller feil mot fasit.
- **Avstand og gangtid:** absolutt feil i km og timer. Fasitens gangtid er vår egen modell (Tobler på DTM 10),
  ikke en sannhet. Store avvik kan være modellens feil eller vår feil.
- Sammenlign Lom med Valle og Bykle: andel riktige, median feil, og hvor ofte modellen sier «vet ikke».
