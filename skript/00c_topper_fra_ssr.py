"""Steg 0c: toppdatasettet bygges fra SSR-kandidatene (steg 0b) og Copernicus DEM GLO-30.

Regel (skrives slik i rapporten):
  Et navngitt sted i SSR med type fjell, topp, høyde, haug eller ås er en topp i datasettet når det
  finnes en topp i høydemodellen innen 300 m (600 m hvis terrenget stiger ut til 300 m) fra
  navnepunktet, og den ligger 1 000 moh. eller høyere.
  Toppunktet flyttes dit, og høyden er høydemodellens verdi der.

1. Grovsiling per 1°-flis: leser en oversikt av flisen (ca. 120 m), tar maks innen ca. 600 m og
   beholder kandidater over 950 m. Sparer nedlasting av hele flisene.
2. Finsiling per kandidat: høyeste 30 m-celle innen 300 m (samme metode som steg 4).
3. Flere SSR-navn kan peke på samme toppunkt (f.eks. et fjell og toppen på det). Navn med toppunkt
   nærmere enn 90 m fra hverandre slås sammen. Vi beholder etter type (topp, fjell, høyde, haug, ås)
   og deretter kortest flytting.
2b. Ligger høyeste punkt på kanten av sirkelen (mer enn 270 m unna), stiger terrenget videre, og
   navnepunktet står i en lisida. Da søkes det på nytt innen 600 m. Er høyeste punkt fortsatt på kanten
   (over 570 m unna), er det ingen topp nær navnet, og stedet tas ut (typisk et fjellnavn plassert midt
   på en slakk side, eller en haug i en li).
4. Flagg: toppunktet er flyttet mer enn 200 m fra navnepunktet. Da kan toppen i datasettet være en annen
   enn den navnet egentlig gjelder.

Copernicus er en overflatemodell (30 m). Over 1 000 moh. er det lite skog, så den er nær terrenget,
men spisse tinder blir lavere enn den målte høyden (cellen er et snitt).

Skriver data/topper_4326.parquet (fid, navn, hoyde, kommunenr, sprak, navneobjekttype, stedsnummer,
flytting_m, flagg, geometry) og data/topper_ssr_sammendrag.json. Det gamle datasettet tas vare på
som data/topper_gammel_4326.parquet første gang.
Kjør: python skript/00c_topper_fra_ssr.py
"""
import json
import math
import os
import shutil
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from scipy.ndimage import maximum_filter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from importlib import import_module  # noqa: E402

kontroll = import_module("04_toppkontroll")  # flis_url og dem_topp (samme metode som toppkontrollen)

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
GROV_TERSKEL = 950
GRENSE = 1000
SAMMENSLAA_M = 90
SKULDER_M = 270
RADIUS2_M = 600
KANT2_M = 570
FLAGG_M = 200
TYPE_RANG = {"Topp": 0, "Fjell": 1, "Høyde": 2, "Haug": 3, "Ås": 4}


def ett_navn_per_sprak(navn: str, sprak: str) -> tuple[str, str]:
    """SSR kan ha flere godkjente skrivemåter på samme språk (Glittertinden / Glittertind).
    Vi beholder den første (prioriterte) per språk, men tar med navn på alle språk."""
    sett, n_ut, s_ut = set(), [], []
    for n, sp in zip(navn.split(" / "), sprak.split(" / ")):
        if sp not in sett:
            sett.add(sp)
            n_ut.append(n)
            s_ut.append(sp)
    return " / ".join(n_ut), " / ".join(s_ut)


def grovsil(flis, punkter: pd.DataFrame) -> pd.Series:
    lon0, lat0 = flis
    try:
        with rasterio.open(kontroll.flis_url(lon0 + 0.5, lat0 + 0.5)) as src:
            f = 4
            a = src.read(1, out_shape=(src.height // f, src.width // f)).astype("float32")
            t = src.transform * src.transform.scale(src.width / a.shape[1], src.height / a.shape[0])
    except Exception:  # noqa: BLE001  (hav, ingen flis)
        return pd.Series(False, index=punkter.index)
    a[a < -1000] = np.nan
    m = maximum_filter(np.nan_to_num(a, nan=-9999), size=11)
    r, c = rasterio.transform.rowcol(t, punkter.lon.values, punkter.lat.values)
    r = np.clip(np.asarray(r), 0, a.shape[0] - 1)
    c = np.clip(np.asarray(c), 0, a.shape[1] - 1)
    return pd.Series(m[r, c] >= GROV_TERSKEL, index=punkter.index)


def main() -> None:
    k = gpd.read_parquet(DATA / "ssr_kandidater.parquet")
    k["lon"], k["lat"] = k.geometry.x, k.geometry.y
    k["flis"] = list(zip(np.floor(k.lon).astype(int), np.floor(k.lat).astype(int)))
    grupper = dict(tuple(k.groupby("flis")))
    print(f"{len(k)} kandidater i {len(grupper)} fliser", file=sys.stderr)
    with ThreadPoolExecutor(8) as ex:
        beholdt = pd.concat(ex.map(lambda kv: grovsil(kv[0], kv[1]), grupper.items()))
    k = k[beholdt.reindex(k.index).fillna(False)].copy()
    print(f"{len(k)} etter grovsiling (≥ {GROV_TERSKEL} m innen ca. 600 m)", file=sys.stderr)

    k = k.rename(columns={"stedsnummer": "fid"})
    with ThreadPoolExecutor(16) as ex:
        dem = pd.DataFrame(list(ex.map(kontroll.dem_topp, k.itertuples())))
    k = k.merge(dem, on="fid", how="left")
    kant = k["avvik_dem_m"] > SKULDER_M
    kontroll.RADIUS_M = RADIUS2_M
    with ThreadPoolExecutor(16) as ex:
        dem2 = pd.DataFrame(list(ex.map(kontroll.dem_topp, k[kant][["fid", "lon", "lat"]].itertuples())))
    kontroll.RADIUS_M = 300
    k = k.set_index("fid")
    dem2 = dem2.set_index("fid")
    k.update(dem2[["dem_lon", "dem_lat", "dem_maks", "avvik_dem_m"]])
    k = k.reset_index()
    uten_topp = int((k["avvik_dem_m"] > KANT2_M).sum())
    print(f"{int(kant.sum())} på kanten innen 300 m, {uten_topp} uten topp innen 600 m (tas ut)", file=sys.stderr)
    k = k[k["avvik_dem_m"] <= KANT2_M].copy()
    feil = int(k["dem_maks"].isna().sum())
    k = k[k["dem_maks"] >= GRENSE].copy()
    print(f"{len(k)} med høyeste punkt ≥ {GRENSE} m ({feil} uten DEM-verdi)", file=sys.stderr)

    # Slå sammen navn som peker på samme toppunkt (UTM 33 for meter)
    k = gpd.GeoDataFrame(k, geometry=gpd.points_from_xy(k.dem_lon, k.dem_lat), crs=4326)
    xy = k.to_crs(25833).geometry
    k["x"], k["y"] = xy.x.values, xy.y.values
    k["rang"] = k["navneobjekttype"].map(TYPE_RANG).fillna(9)
    k = k.sort_values(["rang", "avvik_dem_m"]).reset_index(drop=True)
    celle = defaultdict(list)
    behold = []
    for i, (x, y) in enumerate(zip(k.x, k.y)):
        cx, cy = int(x // SAMMENSLAA_M), int(y // SAMMENSLAA_M)
        naer = [j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in celle[(cx + dx, cy + dy)]
                if math.hypot(k.x[j] - x, k.y[j] - y) < SAMMENSLAA_M]
        if not naer:
            behold.append(i)
            celle[(cx, cy)].append(i)
    t = k.loc[behold].copy()
    slaatt_sammen = len(k) - len(t)

    t["flagg"] = (t["avvik_dem_m"] > FLAGG_M).astype("int8")
    t = t.sort_values("dem_maks", ascending=False).reset_index(drop=True)
    t["navn"], t["sprak"] = zip(*[ett_navn_per_sprak(n, sp) for n, sp in zip(t["navn"], t["sprak"])])
    ut = gpd.GeoDataFrame({
        "fid": np.arange(1, len(t) + 1), "navn": t["navn"], "hoyde": t["dem_maks"].round().astype(int),
        "kommunenr": t["kommunenr"].str.split(",").str[0], "kommuner": t["kommunenr"],
        "sprak": t["sprak"], "navneobjekttype": t["navneobjekttype"], "stedsnummer": t["fid"],
        "flytting_m": t["avvik_dem_m"].round().astype(int), "flagg": t["flagg"],
    }, geometry=t.geometry.values, crs=4326)

    gammel = DATA / "topper_gammel_4326.parquet"
    if not gammel.exists():
        shutil.copy(DATA / "topper_4326.parquet", gammel)
    ut.to_parquet(DATA / "topper_4326.parquet")
    ut.to_parquet(DATA / "topper_alle_4326.parquet")  # steg 0f filtrerer topper_4326 på primærfaktor

    s = {
        "kilde": "SSR (ws.geonorge.no/stedsnavn/v1, hentet " + pd.Timestamp.now().strftime("%Y-%m-%d") + ")"
                 " + Copernicus DEM GLO-30",
        "regel": f"SSR-type fjell/topp/høyde/haug/ås, topp i høydemodellen innen 300 m (600 m ved stigning til kanten) ≥ {GRENSE} moh.",
        "ssr_kandidater": int(len(pd.read_parquet(DATA / "ssr_kandidater.parquet", columns=["stedsnummer"]))),
        "over_grensen_for_sammenslaaing": int(len(k)), "slaatt_sammen": int(slaatt_sammen),
        "paa_kanten_300m": int(kant.sum()), "uten_topp_600m": uten_topp,
        "topper": int(len(ut)), "flagg_flyttet_over_200m": int(ut["flagg"].sum()),
        "per_type": ut["navneobjekttype"].value_counts().to_dict(),
        "flytting_median_m": float(ut["flytting_m"].median()),
        "hoyeste": ut.head(5)[["navn", "hoyde"]].to_dict(orient="records"),
        "sprak": ut["sprak"].value_counts().head(8).to_dict(),
    }
    (DATA / "topper_ssr_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
