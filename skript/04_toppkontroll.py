"""Steg 4: kontroll av toppenes posisjon (ISO 19157, posisjonsnøyaktighet).

To uavhengige sjekker per topp:
1. SSR: avstand til stedsnavnet i Sentralt stedsnavnregister (fra Toppatlas, data/topper_navn.csv,
   koblet på navn via ws.geonorge.no). SSR-punktet er ofte plassert ved navnet, ikke på selve toppen.
2. Høydemodell: høyeste celle i Copernicus DEM 30 m innen 300 m fra punktet. Avstanden dit sier
   om punktet ligger på toppen eller i en skråning. DEM-et er en overflatemodell, men over tregrensen
   er det nesten det samme som terrenget.

Flagg: avstand til DEM-toppen > 200 m, eller SSR-avstand > 200 m.
Til slutt regnes avstanden til nærmeste fotrute på nytt fra DEM-toppen, som følsomhetstest for steg 3.

Skriver data/toppkontroll.parquet og data/toppkontroll_sammendrag.json.
"""
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
SSR_CSV = Path("/mnt/project-files/cloudflare/topper-3d/data/topper_navn.csv")
RADIUS_M = 300
FLAGG_M = 200

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
if Path("/root/.ccr/ca-bundle.crt").exists():
    os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")


def flis_url(lon: float, lat: float) -> str:
    la, lo = math.floor(lat), math.floor(lon)
    ns = f"N{la:02d}" if la >= 0 else f"S{-la:02d}"
    ew = f"E{lo:03d}" if lo >= 0 else f"W{-lo:03d}"
    navn = f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"
    return f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{navn}/{navn}.tif"


def dem_topp(rad) -> dict:
    lon, lat = rad.lon, rad.lat
    dlat = RADIUS_M / 111320
    dlon = RADIUS_M / (111320 * math.cos(math.radians(lat)))
    try:
        with rasterio.open(flis_url(lon, lat)) as src:
            w = from_bounds(lon - dlon, lat - dlat, lon + dlon, lat + dlat, src.transform)
            a = src.read(1, window=w, boundless=True, fill_value=-9999).astype(float)
            t = src.window_transform(w)
    except Exception as e:  # noqa: BLE001
        return {"fid": rad.fid, "dem_feil": str(e)[:120]}
    a[a < -1000] = np.nan
    # Bare celler innenfor sirkelen
    rr, cc = np.indices(a.shape)
    xs, ys = rasterio.transform.xy(t, rr, cc)
    xs, ys = np.asarray(xs).reshape(a.shape), np.asarray(ys).reshape(a.shape)
    d = np.hypot((ys - lat) * 111320, (xs - lon) * 111320 * math.cos(math.radians(lat)))
    a[d > RADIUS_M] = np.nan
    if np.all(np.isnan(a)):
        return {"fid": rad.fid, "dem_feil": "tomt vindu"}
    i = np.nanargmax(a)
    r0, c0 = np.unravel_index(i, a.shape)
    r_p, c_p = rasterio.transform.rowcol(t, lon, lat)
    h_punkt = a[r_p, c_p] if 0 <= r_p < a.shape[0] and 0 <= c_p < a.shape[1] else np.nan
    return {"fid": rad.fid, "dem_lon": float(xs[r0, c0]), "dem_lat": float(ys[r0, c0]),
            "dem_maks": float(a[r0, c0]), "dem_i_punkt": float(h_punkt), "avvik_dem_m": float(d[r0, c0])}


def main() -> None:
    topper = gpd.read_parquet(DATA / "topper_4326.parquet")
    topper["lon"], topper["lat"] = topper.geometry.x, topper.geometry.y

    with ThreadPoolExecutor(16) as ex:
        dem = pd.DataFrame(list(ex.map(dem_topp, topper.itertuples())))
    ssr = pd.read_csv(SSR_CSV, dtype={"stedsnummer": "string"})[["fid", "treff", "avstand_m"]]
    ssr = ssr.rename(columns={"avstand_m": "avvik_ssr_m", "treff": "ssr_treff"})

    res = topper[["fid", "navn", "hoyde", "kommunenr"]].merge(dem, on="fid", how="left").merge(ssr, on="fid", how="left")
    res["hoydeavvik_m"] = res["dem_maks"] - res["hoyde"]
    res["flagg_dem"] = res["avvik_dem_m"] > FLAGG_M
    res["flagg_ssr"] = res["avvik_ssr_m"] > FLAGG_M
    res["flagg"] = res["flagg_dem"] | res["flagg_ssr"]

    # Følsomhet: avstand til fotrute fra DEM-toppen
    ok = res.dropna(subset=["dem_lon"])
    pkt = gpd.GeoDataFrame(ok[["fid"]], geometry=gpd.points_from_xy(ok.dem_lon, ok.dem_lat), crs=4326).to_crs(25833)
    ruter = gpd.read_parquet(DATA / "fotrute.parquet", columns=["lokalid", "geometry"])
    j = gpd.sjoin_nearest(pkt, ruter, distance_col="rute_fra_dem_m").drop_duplicates("fid")
    res = res.merge(j[["fid", "rute_fra_dem_m"]], on="fid", how="left")
    avst = pd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "alle_m"])
    res = res.merge(avst, on="fid", how="left")
    res.to_parquet(DATA / "toppkontroll.parquet")

    n = len(res)
    s = {
        "antall": n,
        "dem_feil": int(res["dem_feil"].notna().sum()) if "dem_feil" in res else 0,
        "avvik_dem_median_m": round(float(res["avvik_dem_m"].median())),
        "avvik_dem_p90_m": round(float(res["avvik_dem_m"].quantile(0.9))),
        "flagg_dem": int(res["flagg_dem"].sum()),
        "flagg_ssr": int(res["flagg_ssr"].sum()),
        "flagg_begge": int((res["flagg_dem"] & res["flagg_ssr"]).sum()),
        "flagg_totalt": int(res["flagg"].sum()),
        "hoydeavvik_median_m": round(float(res["hoydeavvik_m"].median()), 1),
        "hoydeavvik_abs_over_50m": int((res["hoydeavvik_m"].abs() > 50).sum()),
        "andel_innen_1km_registrert": round(float((res["alle_m"] <= 1000).mean()), 4),
        "andel_innen_1km_dem_topp": round(float((res["rute_fra_dem_m"] <= 1000).mean()), 4),
        "bytter_klasse_1km": int(((res["alle_m"] <= 1000) != (res["rute_fra_dem_m"] <= 1000)).sum()),
        "verste": res.nlargest(10, "avvik_dem_m")[["navn", "hoyde", "dem_maks", "avvik_dem_m", "avvik_ssr_m"]]
                     .round(0).to_dict(orient="records"),
    }
    (DATA / "toppkontroll_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2, default=float),
                                                       encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
