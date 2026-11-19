"""Steg 8: data til nettkartet (statiske filer, beslutning Q18).

Skriver til nettkart/data/ (EPSG:4326, koordinater med 5 desimaler ≈ 1 m):
- topper.geojson: alle 2 997 topper med avstand til fotrute, fylke, posisjonsflagg og gangtid (Jotunheimen)
- gangtid.png + gangtid.json: gangtidsbånd 1–5 t for Jotunheimen som fargebilde i Web Mercator (80 m i Mercator, ca. 38 m på bakken),
  med hjørnekoordinater til MapLibre sin image-kilde. Som GeoJSON ble båndene 16 MB.
- trase.geojson: de fem trasé-forslagene
- fotrute_jotunheimen.geojson: fotruter i utsnittet, forenklet til 10 m
- nokkeltall.json: tallene som vises i panelet
Hver fil holdes under 25 MB (Cloudflare Pages), helst under 5 MB for rask lasting.
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
J = DATA / "jotunheimen"
UT = ROT / "nettkart" / "data"


def skriv(gdf: gpd.GeoDataFrame, navn: str) -> None:
    sti = UT / navn
    sti.write_text(gdf.to_crs(4326).to_json(drop_id=True, to_wgs84=False, ensure_ascii=False)
                   .replace(", ", ","), encoding="utf-8")
    # Rund av koordinater: les og skriv på nytt med 5 desimaler
    d = json.loads(sti.read_text(encoding="utf-8"))

    def rund(c):
        return [rund(x) for x in c] if isinstance(c[0], list) else [round(c[0], 5), round(c[1], 5)]

    for f in d["features"]:
        f["geometry"]["coordinates"] = rund(f["geometry"]["coordinates"])
    sti.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{navn}: {len(d['features'])} objekter, {sti.stat().st_size / 1e6:.1f} MB")


FARGER = [(11, 61, 46), (47, 122, 74), (127, 176, 105), (230, 194, 41), (224, 122, 47), (178, 58, 72)]


def lag_gangtid_bilde() -> None:
    """Gangtidsflaten klassifisert i bånd og reprojisert til EPSG:3857, lagret som PNG med palett."""
    import numpy as np
    import rasterio
    from PIL import Image
    from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_bounds

    with rasterio.open(J / "gangtid_20m.tif") as src:
        tr, w, h = calculate_default_transform(src.crs, "EPSG:3857", src.width, src.height, *src.bounds,
                                               resolution=80)
        dst = np.full((h, w), np.nan, dtype="float32")
        reproject(rasterio.band(src, 1), dst, dst_transform=tr, dst_crs="EPSG:3857", resampling=Resampling.min)
    klasse = np.digitize(np.nan_to_num(dst, nan=-1), [0, 1, 2, 3, 4, 5])  # 0 = ingen data
    pal = [0, 0, 0] + [v for f in FARGER for v in f]
    img = Image.fromarray(klasse.astype("uint8"), mode="P")
    img.putpalette(pal + [0] * (768 - len(pal)))
    img.save(UT / "gangtid.png", optimize=True, transparency=0)
    v, s_, o, n = transform_bounds("EPSG:3857", "EPSG:4326", tr.c, tr.f + tr.e * h, tr.c + tr.a * w, tr.f)
    (UT / "gangtid.json").write_text(json.dumps({"hjorner": [[v, n], [o, n], [o, s_], [v, s_]]}), encoding="utf-8")
    print(f"gangtid.png: {w}×{h}, {(UT / 'gangtid.png').stat().st_size / 1e6:.1f} MB")


def main() -> None:
    UT.mkdir(parents=True, exist_ok=True)

    topper = gpd.read_parquet(DATA / "topper_4326.parquet")[["fid", "navn", "hoyde", "geometry"]]
    avst = pd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "alle_m", "fylke"])
    kontroll = pd.read_parquet(DATA / "toppkontroll.parquet",
                               columns=["fid", "avvik_dem_m", "avvik_ssr_m", "flagg_ssr", "dem_maks", "dem_i_punkt"])
    gang = pd.read_parquet(J / "topper_gangtid.parquet", columns=["fid", "gangtid_t", "i_seks_kommuner"])
    t = topper.merge(avst, on="fid").merge(kontroll, on="fid", how="left").merge(gang, on="fid", how="left")
    t["avstand_m"] = t["alle_m"].round().astype(int)
    t["gangtid_t"] = t["gangtid_t"].where(t["i_seks_kommuner"].fillna(False).astype(bool)).round(1)
    # Flagg i kartet: avvik mot SSR over 200 m, eller et tydelig høyere punkt i høydemodellen 200–280 m unna.
    # Når terrenget stiger helt ut til 300 m-kanten, er punktet en skulder på et større fjell, ikke en
    # feilplassert topp. De 249 tilfellene telles i kvalitetsrapporten, men flagges ikke i kartet.
    dem_ekte = (t["avvik_dem_m"].between(200, 280, inclusive="neither")
                & ((t["dem_maks"] - t["dem_i_punkt"]) > 20))
    t["flagg"] = (dem_ekte.fillna(False) | t["flagg_ssr"].fillna(False)).astype(int)
    t["avvik_dem_m"] = t["avvik_dem_m"].round()
    t["avvik_ssr_m"] = t["avvik_ssr_m"].round()
    t = t[["fid", "navn", "hoyde", "fylke", "avstand_m", "gangtid_t", "flagg", "avvik_dem_m", "avvik_ssr_m",
           "geometry"]]
    skriv(t, "topper.geojson")

    lag_gangtid_bilde()

    trase = gpd.read_file(J / "trase_forslag.geojson")
    for k in ["gangtid_naa_t", "ny_gangtid_t", "gevinst_t", "ny_sti_km"]:
        trase[k] = trase[k].round(1)
    skriv(trase[["navn", "hoyde", "kommune", "gangtid_naa_t", "ny_gangtid_t", "gevinst_t", "ny_sti_km", "geometry"]],
          "trase.geojson")

    with open(J / "gangtid_sammendrag.json", encoding="utf-8") as f:
        g = json.load(f)
    B = g["bounds_utm33"]
    ruter = gpd.read_parquet(DATA / "fotrute.parquet", columns=["geometry"]).cx[B[0]:B[2], B[1]:B[3]]
    ruter["geometry"] = ruter.geometry.simplify(10)
    skriv(ruter, "fotrute_jotunheimen.geojson")

    with open(DATA / "avstand_sammendrag.json", encoding="utf-8") as f:
        a = json.load(f)
    nokkel = {
        "topper": a["antall_topper"],
        "andel_innen_1km": a["varianter"]["alle"]["andel_innen"]["1000"],
        "median_avstand_m": a["varianter"]["alle"]["median_m"],
        "jotunheimen_topper": g["topper_seks_kommuner"],
        "jotunheimen_innen_3t": g["andel_innen_t"]["3"],
        "flaggede_posisjoner": int(t["flagg"].sum()),
    }
    (UT / "nokkeltall.json").write_text(json.dumps(nokkel, ensure_ascii=False), encoding="utf-8")
    print(nokkel)


if __name__ == "__main__":
    main()
