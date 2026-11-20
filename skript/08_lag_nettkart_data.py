"""Steg 8: data til nettkartet (statiske filer, beslutning Q18).

Skriver til nettkart/data/:
- topper.geojson (EPSG:4326, 5 desimaler ≈ 1 m): alle 2 997 topper med avstand til fotrute, fylke,
  posisjonsflagg og modellert gangtid der toppen ligger i et analyseområde
- gangtid_<område>.png: gangtidsbånd 1–5 t som fargebilde i UTM 33 (40 m), ett per område.
  Som GeoJSON ble båndene 16 MB for Jotunheimen alene.
- trase.geojson: trasé-forslagene i alle områdene
- nokkeltall.json: tallene i panelet, med utstrekning og sammendrag per analyseområde
Hele Turrutebasen lages som fliser i steg 9 (09_fotrute_fliser.py).
Hver fil holdes under 25 MB (Cloudflare), helst under 5 MB for rask lasting.
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
UT = ROT / "nettkart" / "data"
OMRADER = {"jotunheimen": "Jotunheimen", "setesdal": "Setesdalsheiene"}  # se omrader.py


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


def lag_gangtid_bilde(omrade: str) -> list:
    """Gangtidsflaten klassifisert i bånd og lagret som PNG med palett, i UTM 33 som rutenettet.

    Kartet er i EPSG:25833, så bildet trenger ingen omprojisering. 20 m-cellene slås sammen 2×2
    med minste verdi (40 m), slik at bildet holder seg under 1 MB.
    """
    import numpy as np
    import rasterio
    from PIL import Image

    with rasterio.open(DATA / omrade / "gangtid_20m.tif") as src:
        a = src.read(1).astype("float32")
        if src.nodata is not None:
            a[a == src.nodata] = np.nan
        tr = src.transform
    f = 2
    h, w = a.shape[0] // f, a.shape[1] // f
    a = np.fmin.reduce(np.fmin.reduce(a[: h * f, : w * f].reshape(h, f, w, f), axis=3), axis=1)
    klasse = np.digitize(np.nan_to_num(a, nan=-1), [0, 1, 2, 3, 4, 5])  # 0 = ingen data
    pal = [0, 0, 0] + [v for c in FARGER for v in c]
    img = Image.fromarray(klasse.astype("uint8"), mode="P")
    img.putpalette(pal + [0] * (768 - len(pal)))
    navn = f"gangtid_{omrade}.png"
    img.save(UT / navn, optimize=True, transparency=0)
    v, n = tr.c, tr.f
    o, s_ = v + tr.a * w * f, n + tr.e * h * f
    print(f"{navn}: {w}×{h}, {(UT / navn).stat().st_size / 1e6:.1f} MB, utstrekning {[v, s_, o, n]}")
    return [v, s_, o, n]


def main() -> None:
    UT.mkdir(parents=True, exist_ok=True)
    for gammel in ["gangtid.png", "gangtid.json", "fotrute_jotunheimen.geojson"]:
        (UT / gammel).unlink(missing_ok=True)

    omrader = [o for o in OMRADER if (DATA / o / "gangtid_sammendrag.json").exists()]
    topper = gpd.read_parquet(DATA / "topper_4326.parquet")[["fid", "navn", "hoyde", "geometry"]]
    avst = pd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "alle_m", "fylke"])
    kontroll = pd.read_parquet(DATA / "toppkontroll.parquet",
                               columns=["fid", "avvik_dem_m", "avvik_ssr_m", "flagg_ssr", "dem_maks", "dem_i_punkt"])
    # Gangtid fra hvert område, bare for topper i områdets kjerne (omrader.py)
    gang = pd.concat([
        pd.read_parquet(DATA / o / "topper_gangtid.parquet", columns=["fid", "gangtid_t", "i_kjerne"])
        .query("i_kjerne").assign(omrade=OMRADER[o]) for o in omrader])
    gang = gang.sort_values("gangtid_t").drop_duplicates("fid")[["fid", "gangtid_t", "omrade"]]
    t = topper.merge(avst, on="fid").merge(kontroll, on="fid", how="left").merge(gang, on="fid", how="left")
    t["avstand_m"] = t["alle_m"].round().astype(int)
    t["gangtid_t"] = t["gangtid_t"].round(1)
    # Flagg i kartet: avvik mot SSR over 200 m, eller et tydelig høyere punkt i høydemodellen 200–280 m unna.
    # Når terrenget stiger helt ut til 300 m-kanten, er punktet en skulder på et større fjell, ikke en
    # feilplassert topp. De 249 tilfellene telles i kvalitetsrapporten, men flagges ikke i kartet.
    dem_ekte = (t["avvik_dem_m"].between(200, 280, inclusive="neither")
                & ((t["dem_maks"] - t["dem_i_punkt"]) > 20))
    t["flagg"] = (dem_ekte.fillna(False) | t["flagg_ssr"].fillna(False)).astype(int)
    t["avvik_dem_m"] = t["avvik_dem_m"].round()
    t["avvik_ssr_m"] = t["avvik_ssr_m"].round()
    t = t[["fid", "navn", "hoyde", "fylke", "avstand_m", "gangtid_t", "omrade", "flagg", "avvik_dem_m",
           "avvik_ssr_m", "geometry"]]
    skriv(t, "topper.geojson")

    trase, omr_info = [], []
    for o in omrader:
        utstrekning = lag_gangtid_bilde(o)
        g = json.loads((DATA / o / "gangtid_sammendrag.json").read_text(encoding="utf-8"))
        omr_info.append({
            "nokkel": o, "navn": OMRADER[o], "bilde": f"gangtid_{o}.png", "utstrekning": utstrekning,
            "topper": g["topper_kjerne"], "innen_3t": g["andel_innen_t"]["3"], "median_t": g["median_t"],
            "per_kommune": g["per_kommune"],
        })
        if (DATA / o / "trase_forslag.geojson").exists():
            tr = gpd.read_file(DATA / o / "trase_forslag.geojson")
            tr["omrade"] = OMRADER[o]
            trase.append(tr)
    trase = pd.concat(trase, ignore_index=True)
    for k in ["gangtid_naa_t", "ny_gangtid_t", "gevinst_t", "ny_sti_km"]:
        trase[k] = trase[k].round(1)
    skriv(gpd.GeoDataFrame(trase[["navn", "hoyde", "kommune", "omrade", "gangtid_naa_t", "ny_gangtid_t",
                                  "gevinst_t", "ny_sti_km", "geometry"]], crs=trase.crs), "trase.geojson")

    with open(DATA / "avstand_sammendrag.json", encoding="utf-8") as f:
        a = json.load(f)
    nokkel = {
        "topper": a["antall_topper"],
        "andel_innen_1km": a["varianter"]["alle"]["andel_innen"]["1000"],
        "median_avstand_m": a["varianter"]["alle"]["median_m"],
        "flaggede_posisjoner": int(t["flagg"].sum()),
        "omrader": omr_info,
    }
    (UT / "nokkeltall.json").write_text(json.dumps(nokkel, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(nokkel, ensure_ascii=False)[:600])


if __name__ == "__main__":
    main()
