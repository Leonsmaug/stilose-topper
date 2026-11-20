"""Steg 0b: kandidater til toppdatasettet fra Sentralt stedsnavnregister (SSR), Kartverket, CC BY 4.0.

Henter alle stedsnavn med navneobjekttype fjell, topp, høyde, haug og ås fra
ws.geonorge.no/stedsnavn/v1/sted, kommune for kommune. API-et gir bare de første ca. 2 500 treffene
for et søk, så vi spør per kommune og type. Objekter som går over flere kommuner kommer flere ganger
og slås sammen på stedsnummer.

Navn: hovednavnet med høyest prioritet. Har stedet godkjente navn på flere språk (samisk, kvensk),
settes de sammen med « / », slik Kartverket viser dem.

Skriver data/ssr_kandidater.parquet (EPSG:4258 ≈ 4326).
Kjør: python skript/00b_hent_ssr_topper.py
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
API = "https://ws.geonorge.no/stedsnavn/v1/sted"
TYPER = ["fjell", "topp", "høyde", "haug", "ås"]


def hent(url: str) -> dict:
    for forsok in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if forsok == 4:
                raise
            time.sleep(2 * (forsok + 1))
            print(f"prøver igjen ({e})", file=sys.stderr)
    return {}


def kommuner() -> list[str]:
    d = hent("https://ws.geonorge.no/kommuneinfo/v1/kommuner")
    return sorted(k["kommunenummer"] for k in d)


def sok(knr: str, typ: str) -> list[dict]:
    ut, side = [], 1
    while True:
        q = urllib.parse.urlencode({"knr": knr, "navneobjekttype": typ, "utkoordsys": 4258,
                                    "treffPerSide": 500, "side": side})
        d = hent(f"{API}?{q}")
        ut += d.get("navn", [])
        if side * 500 >= d["metadata"]["totaltAntallTreff"] or not d.get("navn"):
            if d["metadata"]["totaltAntallTreff"] > 2500:
                print(f"ADVARSEL {knr} {typ}: {d['metadata']['totaltAntallTreff']} treff", file=sys.stderr)
            return ut
        side += 1


def navn(sted: dict) -> tuple[str, str]:
    navn = [n for n in sted.get("stedsnavn", []) if n.get("navnestatus") == "hovednavn"] or sted.get("stedsnavn", [])
    navn = sorted(navn, key=lambda n: n.get("stedsnavnnummer", 99))
    sett, tekst, sprak = set(), [], []
    for n in navn:
        if n["skrivemåte"] not in sett:
            sett.add(n["skrivemåte"])
            tekst.append(n["skrivemåte"])
            sprak.append(n.get("språk", ""))
    return " / ".join(tekst), " / ".join(sprak)


def main() -> None:
    knr = kommuner()
    jobber = [(k, t) for k in knr for t in TYPER]
    print(f"{len(knr)} kommuner × {len(TYPER)} typer = {len(jobber)} søk", file=sys.stderr)
    with ThreadPoolExecutor(8) as ex:
        svar = list(ex.map(lambda j: sok(*j), jobber))
    rader = {}
    for treff in svar:
        for s in treff:
            if s.get("stedstatus") != "aktiv" or s["stedsnummer"] in rader:
                continue
            p = s["representasjonspunkt"]
            nv, sp = navn(s)
            rader[s["stedsnummer"]] = {
                "stedsnummer": s["stedsnummer"], "navn": nv, "sprak": sp,
                "navneobjekttype": s["navneobjekttype"],
                "kommunenr": ",".join(k["kommunenummer"] for k in s.get("kommuner", [])),
                "oppdatert": s.get("oppdateringsdato"), "geometry": Point(p["øst"], p["nord"]),
            }
    g = gpd.GeoDataFrame(list(rader.values()), crs=4258).to_crs(4326)
    g.to_parquet(DATA / "ssr_kandidater.parquet")
    print(g["navneobjekttype"].value_counts().to_string())
    print(f"{len(g)} unike steder")


if __name__ == "__main__":
    main()
