"""Steg 8: data til nettkartet (statiske filer, beslutning Q18).

Skriver til nettkart/data/:
- topper.geojson (EPSG:4326, 5 desimaler ≈ 1 m): alle toppene (SSR + høydemodell) med avstand til fotrute,
  fylke, posisjonsflagg, avstand til nærmeste gamle topp og modellert gangtid der toppen ligger i et analyseområde
- topper_gammel.geojson: det gamle datasettet (2 997 topper, ukjent opphav) med nærmeste nye topp, til sammenligning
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
GAMMEL_TREFF_M = 300  # gammel topp regnes som funnet når en ny topp ligger innen 300 m (samme grense som steg 4)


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
    kontroll = pd.read_parquet(DATA / "toppkontroll.parquet", columns=["fid", "flytting_m", "flagg", "gammel_m"])
    # Gangtid fra hvert område, bare for topper i områdets kjerne (omrader.py)
    gang = pd.concat([
        pd.read_parquet(DATA / o / "topper_gangtid.parquet", columns=["fid", "gangtid_t", "i_kjerne"])
        .query("i_kjerne").assign(omrade=OMRADER[o]) for o in omrader])
    gang = gang.sort_values("gangtid_t").drop_duplicates("fid")[["fid", "gangtid_t", "omrade"]]
    t = topper.merge(avst, on="fid").merge(kontroll, on="fid", how="left").merge(gang, on="fid", how="left")
    t["avstand_m"] = t["alle_m"].round().astype(int)
    t["gangtid_t"] = t["gangtid_t"].round(1)
    # Flagg i kartet: toppunktet i høydemodellen ligger mer enn 200 m fra navnepunktet i SSR (steg 0c)
    t["flagg"] = t["flagg"].fillna(0).astype(int)
    t["gammel_m"] = t["gammel_m"].round().astype("Int64")
    t = t[["fid", "navn", "hoyde", "fylke", "avstand_m", "gangtid_t", "omrade", "flagg", "flytting_m",
           "gammel_m", "geometry"]]
    skriv(t, "topper.geojson")

    # Det gamle datasettet med nærmeste nye topp, så de to kan sammenlignes i kartet (avstand i UTM 33)
    gml = gpd.read_parquet(DATA / "topper_gammel_4326.parquet")[["fid", "navn", "hoyde", "geometry"]].to_crs(25833)
    ny = t[["navn", "hoyde", "geometry"]].to_crs(25833).rename(columns={"navn": "ny_navn", "hoyde": "ny_hoyde"})
    j = gpd.sjoin_nearest(gml, ny, distance_col="ny_m").drop_duplicates("fid")
    j["ny_m"] = j["ny_m"].round().astype(int)
    j["funnet"] = (j["ny_m"] <= GAMMEL_TREFF_M).astype(int)
    skriv(j[["fid", "navn", "hoyde", "ny_m", "ny_navn", "ny_hoyde", "funnet", "geometry"]], "topper_gammel.geojson")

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
        "gammel_topper": int(len(j)), "gammel_funnet": int(j["funnet"].sum()), "gammel_treff_m": GAMMEL_TREFF_M,
        "omrader": omr_info,
    }
    (UT / "nokkeltall.json").write_text(json.dumps(nokkel, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(nokkel, ensure_ascii=False)[:600])


if __name__ == "__main__":
    main()
