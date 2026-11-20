"""Steg 4: kvalitetskontroll av toppdatasettet (ISO 19157).

Toppene bygges i steg 0c fra SSR og Copernicus DEM. Her kontrolleres de mot to uavhengige kilder:
1. Overture Maps (OSM-topper over 1 000 moh., steg 4b): fullstendighet begge veier (topp innen 200 m)
   og høydeavvik mot OSM-taggen ele.
2. Det gamle datasettet med 2 997 topper (ukjent opphav): hvor mange av dem finnes igjen innen 300 m,
   og hvor mye avviker høyden.
3. Posisjon: hvor langt toppunktet er flyttet fra navnepunktet i SSR (flagg over 200 m).
4. Følsomhet: andel topper med fotrute innen 1 km regnet fra navnepunktet i stedet for toppunktet.

dem_topp() og flis_url() brukes også av steg 0c.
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


def naermest(a: gpd.GeoDataFrame, b: gpd.GeoDataFrame, kol: str) -> pd.Series:
    j = gpd.sjoin_nearest(a[["geometry"]], b[["geometry"]], distance_col=kol)
    return j.groupby(level=0)[kol].min()


def main() -> None:
    t = gpd.read_parquet(DATA / "topper_4326.parquet").to_crs(25833)
    o = gpd.read_parquet(DATA / "overture_topper.parquet").to_crs(25833)
    g = gpd.read_parquet(DATA / "topper_gammel_4326.parquet").to_crs(25833)
    ruter = gpd.read_parquet(DATA / "fotrute.parquet", columns=["geometry"])
    avst = pd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "alle_m"])

    res = t[["fid", "navn", "hoyde", "kommunenr", "flytting_m", "flagg"]].copy()
    res["overture_m"] = naermest(t, o, "d")
    jo = gpd.sjoin_nearest(t[["hoyde", "geometry"]], o[["ele", "geometry"]], distance_col="d").groupby(level=0).first()
    res["overture_ele"] = jo["ele"].where(jo["d"] <= FLAGG_M)
    res["gammel_m"] = naermest(t, g, "d")

    # Navnepunktet i SSR (før flytting til toppunktet) for følsomhetstesten
    k = gpd.read_parquet(DATA / "ssr_kandidater.parquet", columns=["stedsnummer", "geometry"]).to_crs(25833)
    navnepkt = t[["fid", "stedsnummer"]].merge(k, on="stedsnummer")
    navnepkt = gpd.GeoDataFrame(navnepkt, geometry="geometry", crs=25833)
    res = res.merge(pd.DataFrame({"fid": navnepkt["fid"], "rute_fra_navnepunkt_m": naermest(navnepkt, ruter, "d").values}),
                    on="fid", how="left").merge(avst, on="fid", how="left")
    res.to_parquet(DATA / "toppkontroll.parquet")

    # Andre veien: Overture-topper og gamle topper uten SSR-topp i nærheten
    o_d = naermest(o, t, "d")
    g_d = naermest(g, t, "d")
    gj = gpd.sjoin_nearest(g[["hoyde", "geometry"]], t[["hoyde", "geometry"]], distance_col="d",
                           lsuffix="gammel", rsuffix="ny").groupby(level=0).first()
    gj = gj[gj["d"] <= 300]
    hoyde_ov = (res["hoyde"] - res["overture_ele"]).dropna()

    s = {
        "topper": int(len(res)),
        "flytting_median_m": round(float(res["flytting_m"].median())),
        "flytting_p90_m": round(float(res["flytting_m"].quantile(0.9))),
        "flagg_over_200m": int(res["flagg"].sum()),
        "overture_topper": int(len(o)),
        "ssr_topper_med_overture_innen_200m": round(float((res["overture_m"] <= 200).mean()), 4),
        "overture_topper_med_ssr_innen_200m": round(float((o_d <= 200).mean()), 4),
        "overture_uten_ssr_eksempler": o.loc[o_d.sort_values(ascending=False).index[:10], ["navn", "ele"]]
                                          .to_dict(orient="records"),
        "hoyde_mot_overture_median_m": round(float(hoyde_ov.median()), 1),
        "hoyde_mot_overture_abs_over_50m": int((hoyde_ov.abs() > 50).sum()),
        "gamle_topper": int(len(g)),
        "gamle_med_ny_innen_300m": round(float((g_d <= 300).mean()), 4),
        "gamle_uten_ny_eksempler": g.loc[g_d.sort_values(ascending=False).index[:10], ["navn", "hoyde"]]
                                     .to_dict(orient="records"),
        "hoyde_ny_minus_gammel_median_m": round(float((gj["hoyde_ny"] - gj["hoyde_gammel"]).median()), 1),
        "andel_innen_1km_toppunkt": round(float((res["alle_m"] <= 1000).mean()), 4),
        "andel_innen_1km_navnepunkt": round(float((res["rute_fra_navnepunkt_m"] <= 1000).mean()), 4),
        "bytter_klasse_1km": int(((res["alle_m"] <= 1000) != (res["rute_fra_navnepunkt_m"] <= 1000)).sum()),
    }
    (DATA / "toppkontroll_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2, default=float),
                                                       encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
