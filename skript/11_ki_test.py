"""Steg 11: Ø7 «samme spørsmål, ulike steder», KI-test uten nettsøk.

Trekker 10 topper i Lom (stor fjellkommune, mye omtalt) og 10 i Valle og Bykle (mindre omtalt), med fast frø,
og lager et spørreskjema og en fasit fra våre egne data. Spørsmålene stilles til en språkmodell uten nettsøk
(for eksempel Claude.ai med søk slått av), og svarene føres inn i svar.csv for sammenligning.

Hypotese (skriv ned før testen): modellen treffer bedre i Lom enn i Valle/Bykle, fordi Jotunheimen er mye
mer omtalt på nett. Pensum 3.3: «modell: kjenner Oslo bedre enn Bykle».

Utvalget er bare topper med primærfaktor minst 30 m som har gangtid i fasiten (ligger i et av gangtidsområdene).

Skriver ki_test/sporsmal.md, ki_test/fasit.csv og ki_test/svar.csv (tom mal).
"""
import csv
from pathlib import Path

import pandas as pd

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
UT = ROT / "ki_test"
FRO = 930  # fast frø, så utvalget kan gjentas

GRUPPER = {"Lom": ["3434"], "Valle og Bykle": ["4221", "4222"]}


def main() -> None:
    UT.mkdir(exist_ok=True)
    a = pd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "navn", "hoyde", "kommunenr", "alle_m"])
    g = pd.concat([pd.read_parquet(DATA / o / "topper_gangtid.parquet", columns=["fid", "gangtid_t"])
                   for o in ["jotunheimen", "setesdal"]]).groupby("fid")["gangtid_t"].min()
    a = a.join(g, on="fid")
    # Bare topper med primærfaktor minst 30 m (samme utvalg som kartet) og med gangtid i fasiten
    prim = pd.read_parquet(DATA / "topper_4326.parquet", columns=["fid", "primaer_m"]).set_index("fid")["primaer_m"]
    a = a.join(prim, on="fid")
    a = a[(a["primaer_m"] >= 30) & a["gangtid_t"].notna()]
    navn = {"3434": "Lom", "4221": "Valle", "4222": "Bykle"}
    rader = []
    for gruppe, koder in GRUPPER.items():
        utvalg = a[a["kommunenr"].isin(koder)].sample(10, random_state=FRO).sort_values("navn")
        for r in utvalg.itertuples():
            rader.append({"gruppe": gruppe, "fid": r.fid, "navn": r.navn, "hoyde": r.hoyde,
                          "primaer_m": round(float(r.primaer_m)),
                          "kommune": navn[r.kommunenr], "fasit_avstand_km": round(r.alle_m / 1000, 1),
                          "fasit_merket_innen_1km": "ja" if r.alle_m < 1000 else "nei",
                          "fasit_gangtid_t": round(float(r.gangtid_t), 1)})
    f = pd.DataFrame(rader)
    f.to_csv(UT / "fasit.csv", index=False)
    with open(UT / "svar.csv", "w", newline="", encoding="utf-8") as fil:
        w = csv.writer(fil)
        w.writerow(["fid", "navn", "modell", "kjenner_toppen", "svar_merket_innen_1km", "svar_avstand_km",
                    "svar_gangtid_t", "kommentar"])
        for r in f.itertuples():
            w.writerow([r.fid, r.navn, "", "", "", "", "", ""])
    linjer = [
        "# Ø7: samme spørsmål, ulike steder",
        "",
        "Still spørsmålene til en språkmodell **uten nettsøk**, ett og ett, i en ny samtale. Lim inn teksten under",
        "først, og så toppene. Før svarene inn i `svar.csv`. Fasiten står i `fasit.csv`: ikke se på den før du er ferdig.",
        "",
        "**Hypotese, skriv ned før du starter:** treffer modellen bedre i Lom enn i Valle og Bykle?",
        "",
        "## Instruks til modellen",
        "",
        "> Ikke søk på nettet. For hver fjelltopp: (1) Kjenner du toppen? (ja/nei/usikker) (2) Går det en merket",
        "> fotrute (DNT eller kommune) innen 1 km fra toppen? (ja/nei/vet ikke) (3) Omtrent hvor langt er det i",
        "> luftlinje fra toppen til nærmeste merkede sti, i km? (4) Omtrent hvor mange timer tar det å gå fra nærmeste",
        "> bilvei til toppen? Svar i en tabell. Si fra når du gjetter.",
        "",
        "## Toppene",
        "",
    ]
    for gruppe in GRUPPER:
        linjer += [f"### {gruppe}", ""]
        linjer += [f"- {r.navn} ({r.hoyde} moh., {r.kommune} kommune)" for r in f[f["gruppe"] == gruppe].itertuples()]
        linjer.append("")
    linjer += [
        "## Slik vurderes svarene",
        "",
        "- **Kjenner toppen:** sier modellen ja til en topp, men beskriver feil sted, er det en hallusinasjon.",
        "- **Merket innen 1 km:** riktig eller feil mot fasit.",
        "- **Avstand og gangtid:** absolutt feil i km og timer. Fasitens gangtid er vår egen modell (Tobler på DTM 10),",
        "  ikke en sannhet. Store avvik kan være modellens feil eller vår feil.",
        "- Sammenlign Lom med Valle og Bykle: andel riktige, median feil, og hvor ofte modellen sier «vet ikke».",
    ]
    (UT / "sporsmal.md").write_text("\n".join(linjer) + "\n", encoding="utf-8")
    print(f.to_string(index=False))


if __name__ == "__main__":
    main()
