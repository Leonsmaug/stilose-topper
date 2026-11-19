"""Steg 6: gangtidsflate og isokroner for et analyseområde (beslutning Q13–Q15, Q19).

Området velges med OMRADE (jotunheimen eller setesdal, se omrader.py).

Kostnadsflate på 20 m rutenett fra Kartverkets DTM 10 (gjennomsnitt av 2×2 celler):
- Fart etter Toblers formel, v = 6·exp(−3,5·(|S| + 0,05)) km/t, der S er helningen (stigning).
  Vi bruker oppoverbakke-varianten for alle retninger (isotrop forenkling: turen fra vei til topp
  er stort sett oppover). Tobler gir 5 km/t på flatt.
- På fotrute: full Tobler-fart, men helningen tas høyst som 0,30. En sti går på skrå i lia,
  så terrengets bratteste helning overdriver stiens stigning.
- Utenfor sti: Tobler × 0,6 (Toblers egen faktor for terreng uten sti).
- Vann (Overture base/water, innsjøer, elver som flater, fjord) er sperret, unntatt der en fotrute
  eller vei krysser (bro, vad, båt).
- Start: alle celler med vei åpen for bil (Overture, filter i `bilvei()`).
Minste kostnad fra nærmeste startcelle regnes med skimage.graph.MCP_Geometric (8 naboer).

Gangtid til en topp er minste verdi innenfor 60 m (3 celler) fra punktet. Selve toppcellen på en
spiss tind får ellers urimelig høy helning (sentrale differanser over eggen), og ga opptil 156 timer.

Kjør: OMRADE=setesdal python 06_gangtid.py <mappe med DTM 10-fliser (*.tif)> [--gjenbruk] [--uten-isokroner]
--gjenbruk leser gangtid_20m.tif og isokroner fra forrige kjøring og regner bare toppene på nytt
(selve kostnadsflaten tar ca. 17 min på 4 kjerner).
Skriver til data/<område>/: gangtid_20m.tif (timer, float32), isokroner.geojson (EPSG:4326),
topper_gangtid.parquet og gangtid_sammendrag.json.
"""
import glob
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize, shapes
from rasterio.merge import merge
from rasterio.transform import from_origin
from shapely.geometry import shape
from skimage.graph import MCP_Geometric

sys.path.insert(0, str(Path(__file__).resolve().parent))  # omrader.py (også med python -I)
import omrader  # noqa: E402

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
UT = omrader.MAPPE
CELLE = 20.0
BOUNDS = omrader.BOUNDS  # UTM 33, kjerneområdet + ca. 15 km
BIL_KLASSER = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street"}
TERRENG_FAKTOR = 0.6
MAKS_STI_HELNING = 0.30
BAAND = [1, 2, 3, 4, 5]


def bilvei(v: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Veier åpne for vanlig bil. Begrunnelse i rapporten.

    Med: hovedveier til og med unclassified/residential, og service uten underklasse
    (seterveier, hyttefeltveier). Ute: track (traktorvei), path/footway, innkjørsler,
    parkeringsganger og segmenter der adgangen er begrenset til private, skogbruk eller gående.
    """
    k = v["class"].isin(BIL_KLASSER) | ((v["class"] == "service") & v["subclass"].isna())
    a = v["access_restrictions"].fillna("")
    stengt = (a.str.contains("as_private|for_forestry|at_destination", regex=True)
              | a.str.contains(r"'mode': array\(\['(?:foot|bicycle)'", regex=True)
              | (a.str.contains("'access_type': 'denied'") & a.str.contains("'heading': None")
                 & ~a.str.contains("'vehicle': array")))
    return v[k & ~stengt]


def les_dtm(mappe: str):
    filer = sorted(glob.glob(f"{mappe}/*.tif"))
    if not filer:
        sys.exit(f"Fant ingen DTM-fliser i {mappe}")
    kilder = [rasterio.open(f) for f in filer]
    dem, t = merge(kilder, bounds=BOUNDS, res=CELLE, resampling=Resampling.average, nodata=-32767)
    for k in kilder:
        k.close()
    dem = dem[0].astype("float32")
    dem[dem <= -1000] = np.nan
    return dem, t


TOPP_RADIUS_CELLER = 3


def topptid(timer: np.ndarray, rad: np.ndarray, kol: np.ndarray) -> np.ndarray:
    """Minste gangtid innenfor TOPP_RADIUS_CELLER fra hver topp."""
    k = TOPP_RADIUS_CELLER
    dy, dx = np.mgrid[-k:k + 1, -k:k + 1]
    inne = (dy ** 2 + dx ** 2) <= k * k
    ut = np.full(len(rad), np.nan, dtype="float32")
    for i, (r0, c0) in enumerate(zip(rad, kol)):
        rr, cc = r0 + dy[inne], c0 + dx[inne]
        ok = (rr >= 0) & (rr < timer.shape[0]) & (cc >= 0) & (cc < timer.shape[1])
        v = timer[rr[ok], cc[ok]]
        if np.isfinite(v).any():
            ut[i] = np.nanmin(v)
    return ut


def main() -> None:
    dtm_mappe = sys.argv[1] if len(sys.argv) > 1 else "dtm10"
    if "--gjenbruk" in sys.argv:
        with rasterio.open(UT / "gangtid_20m.tif") as src:
            timer, t = src.read(1), src.transform
        veier_alle = gpd.read_parquet(UT / "overture_vei.parquet")
        veier = bilvei(veier_alle)
        start = np.argwhere(rasterize(((g, 1) for g in veier.geometry), out_shape=timer.shape, transform=t,
                                      all_touched=True, dtype="uint8"))
        return oppsummer(timer, t, veier, veier_alle, start)
    dem, t = les_dtm(dtm_mappe)
    form = dem.shape
    print(f"Rutenett {form[1]}×{form[0]} celler à {CELLE:.0f} m", file=sys.stderr)

    # Helning (stigning som tan), sentrale differanser
    gy, gx = np.gradient(dem, CELLE)
    S = np.hypot(gx, gy)
    del gx, gy

    ruter = gpd.read_parquet(DATA / "fotrute.parquet", columns=["geometry"])
    ruter = ruter.cx[BOUNDS[0]:BOUNDS[2], BOUNDS[1]:BOUNDS[3]]
    veier_alle = gpd.read_parquet(UT / "overture_vei.parquet")
    veier = bilvei(veier_alle)
    vann = gpd.read_parquet(UT / "overture_vann.parquet", columns=["class", "geometry"])

    def r(geom, alle=True):
        return rasterize(((g, 1) for g in geom if g is not None and not g.is_empty), out_shape=form,
                         transform=t, all_touched=alle, dtype="uint8").astype(bool)

    sti = r(ruter.geometry)
    vei = r(veier.geometry)
    vannmaske = r(vann.geometry, alle=False)

    v = 6.0 * np.exp(-3.5 * (S + 0.05))
    v_sti = 6.0 * np.exp(-3.5 * (np.minimum(S, MAKS_STI_HELNING) + 0.05))
    fart = np.where(sti | vei, v_sti, v * TERRENG_FAKTOR)  # km/t
    kost = (3.6 / fart).astype("float64")  # sekunder per meter
    kost[vannmaske & ~sti & ~vei] = np.inf
    kost[np.isnan(dem)] = np.inf
    del v, v_sti, fart, S

    start = np.argwhere(vei)
    print(f"{len(start)} startceller (vei), {sti.sum()} sticeller, {vannmaske.sum()} vannceller", file=sys.stderr)
    mcp = MCP_Geometric(kost, fully_connected=True)
    sek, _ = mcp.find_costs(start)
    timer = (sek * CELLE / 3600).astype("float32")  # kost er per meter, avstand i celler × CELLE
    timer[~np.isfinite(timer)] = np.nan

    profil = dict(driver="GTiff", height=form[0], width=form[1], count=1, dtype="float32", crs="EPSG:25833",
                  transform=t, nodata=np.nan, compress="deflate", tiled=True, blockxsize=512, blockysize=512)
    with rasterio.open(UT / "gangtid_20m.tif", "w", **profil) as dst:
        dst.write(timer, 1)
        dst.build_overviews([2, 4, 8, 16], Resampling.average)

    if "--uten-isokroner" in sys.argv:
        return oppsummer(timer, t, veier, veier_alle, start)
    # Isokronbånd 0–1, 1–2, …, 4–5, >5 timer. Nettkartet bruker et bilde i stedet (steg 8).
    # I Setesdalsheiene gjør tusenvis av tjern vektoriseringen svært treg; bruk da --uten-isokroner.
    klasse = np.digitize(np.nan_to_num(timer, nan=99), BAAND).astype("uint8")  # 0 = under 1 t
    polys = [{"timer_til": int(BAAND[int(val)]) if int(val) < len(BAAND) else 99, "geometry": shape(g)}
             for g, val in shapes(klasse, transform=t) if int(val) < len(BAAND)]
    iso = gpd.GeoDataFrame(polys, crs=25833).dissolve("timer_til").reset_index()
    iso["geometry"] = iso.geometry.simplify(CELLE)
    iso.to_crs(4326).to_file(UT / "isokroner.geojson", driver="GeoJSON")
    oppsummer(timer, t, veier, veier_alle, start)


def oppsummer(timer, t, veier, veier_alle, start) -> None:
    # Topper
    topper = gpd.read_parquet(DATA / "topper_4326.parquet").to_crs(25833)
    topper = topper.cx[BOUNDS[0]:BOUNDS[2], BOUNDS[1]:BOUNDS[3]].copy()
    rad, kol = rasterio.transform.rowcol(t, topper.geometry.x, topper.geometry.y)
    topper["gangtid_toppcelle_t"] = timer[np.asarray(rad), np.asarray(kol)]
    topper["gangtid_t"] = topptid(timer, np.asarray(rad), np.asarray(kol))
    topper["i_kjerne"] = omrader.i_kjerne(topper)
    topper["kommune"] = topper["kommunenr"].map(omrader.KOMMUNENAVN)
    topper.to_parquet(UT / "topper_gangtid.parquet")

    j = topper[topper["i_kjerne"]]
    s = {
        "omrade": omrader.NAVN, "celle_m": CELLE, "bounds_utm33": BOUNDS, "startceller": int(len(start)),
        "veier_km_bil": round(float(veier.length.sum() / 1000)),
        "veier_km_alle_overture": round(float(veier_alle.length.sum() / 1000)),
        "topper_kjerne": int(len(j)),
        "andel_innen_t": {h: round(float((j["gangtid_t"] <= h).mean()), 4) for h in BAAND},
        "median_t": round(float(j["gangtid_t"].median()), 2),
        "maks_t": round(float(j["gangtid_t"].max()), 2),
        "uten_verdi": int(j["gangtid_t"].isna().sum()),
        "per_kommune": (j.groupby("kommune")["gangtid_t"]
                        .agg(antall="size", median="median", innen_3t=lambda x: (x <= 3).mean())
                        .round(2).reset_index().to_dict(orient="records")),
        "lengst_unna": j.nlargest(10, "gangtid_t")[["navn", "hoyde", "kommune", "gangtid_t"]]
                        .round(2).to_dict(orient="records"),
    }
    (UT / "gangtid_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2, default=float),
                                                encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
