"""Steg 9: hele Turrutebasen (Fotrute) som statiske fliser til nettkartet.

138 000 segmenter og 54 000 km er for mye for én GeoJSON-fil (over 25 MB-grensen hos Cloudflare).
Derfor deles rutene i ruter på 25 × 25 km i UTM 33, og kartet henter bare flisene som er synlige
når man har zoomet inn. Utenfor flisene finnes en oversiktsfil, forenklet til 250 m.

Format (kompakt JSON, heltallskoordinater i EPSG:25833, delta-kodet):
  {"a": [[rutenavn, merket (1/0), vedlikeholdsansvarlig], ...],
   "l": [[attributtindeks, x0, y0, dx1, dy1, dx2, dy2, ...], ...]}
Skriver nettkart/data/fotrute/<i>_<j>.json, nettkart/data/fotrute/oversikt.json og indeks.json.
"""
import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np

ROT = Path(__file__).resolve().parents[1]
UT = ROT / "nettkart" / "data" / "fotrute"
FLIS = 25000
FORENKLE_FLIS = 5
FORENKLE_OVERSIKT = 250


def linjer(geom):
    if geom is None or geom.is_empty:
        return []
    return list(geom.geoms) if geom.geom_type == "MultiLineString" else [geom]


def koder(gdf: gpd.GeoDataFrame, toleranse: float) -> dict:
    attr, indeks, ut = [], {}, []
    for navn, merket, vedl, geom in zip(gdf["rutenavn"], gdf["merket"], gdf["vedlikeholdsansvarlig"],
                                        gdf.geometry.simplify(toleranse)):
        nokkel = (navn, merket, vedl)
        if nokkel not in indeks:
            indeks[nokkel] = len(attr)
            attr.append(list(nokkel))
        for linje in linjer(geom):
            xy = np.rint(np.asarray(linje.coords)[:, :2]).astype(np.int64)
            if len(xy) < 2:
                continue
            d = np.vstack([xy[:1], np.diff(xy, axis=0)])
            d = d[(d != 0).any(axis=1) | (np.arange(len(d)) == 0)]
            if len(d) < 2:
                continue
            ut.append([indeks[nokkel], *d.ravel().tolist()])
    return {"a": attr, "l": ut}


def skriv(sti: Path, data: dict) -> int:
    tekst = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    sti.write_text(tekst, encoding="utf-8")
    return len(tekst.encode())


def main() -> None:
    r = gpd.read_parquet(ROT / "data" / "fotrute.parquet",
                         columns=["rutenavn", "merking", "vedlikeholdsansvarlig", "geometry"])
    r["rutenavn"] = r["rutenavn"].fillna("")
    r["vedlikeholdsansvarlig"] = r["vedlikeholdsansvarlig"].fillna("")
    r["merket"] = (r["merking"] == "JA").astype(int)
    UT.mkdir(parents=True, exist_ok=True)
    for gammel in UT.glob("*.json"):
        gammel.unlink()

    # Hvert segment legges i flisen der midtpunktet ligger. Flisene hentes med en kant rundt
    # utsnittet, så segmenter som stikker inn fra en nabo blir med.
    mid = r.geometry.interpolate(0.5, normalized=True)
    r["i"] = np.floor(mid.x / FLIS).astype(int)
    r["j"] = np.floor(mid.y / FLIS).astype(int)
    fliser, storst = [], 0
    for (i, j), del_ in r.groupby(["i", "j"]):
        b = skriv(UT / f"{i}_{j}.json", koder(del_, FORENKLE_FLIS))
        fliser.append([int(i), int(j)])
        storst = max(storst, b)
    total = sum(p.stat().st_size for p in UT.glob("*_*.json"))
    b_over = skriv(UT / "oversikt.json", koder(r, FORENKLE_OVERSIKT))
    # Største utstikk fra en flis, så kartet vet hvor stor kant det må hente
    kant = 0.0
    for (i, j), del_ in r.groupby(["i", "j"]):
        v, s, o, n = del_.total_bounds
        kant = max(kant, i * FLIS - v, j * FLIS - s, o - (i + 1) * FLIS, n - (j + 1) * FLIS)
    skriv(UT / "indeks.json", {"flis_m": FLIS, "kant_m": math.ceil(max(kant, 0)), "fliser": fliser})
    print(f"{len(fliser)} fliser, til sammen {total / 1e6:.1f} MB, største {storst / 1e6:.2f} MB, "
          f"oversikt {b_over / 1e6:.1f} MB, kant {kant:.0f} m")


if __name__ == "__main__":
    main()
