"""Steg 0d: primærfaktor (prominens) for hver topp, regnet fra Copernicus DEM GLO-30.

Primærfaktoren er hvor mye toppen rager over det høyeste skaret man må ned i for å komme til
terreng som er høyere enn toppen. Toppen p har høyde h. Skaret er den høyeste verdien c slik at det
finnes en vei fra p til en høyere celle der ingen celle langs veien er lavere enn c. Da er
primærfaktoren h − c.

Metode, per topp:
1. Les et vindu på 5 km radius rundt toppunktet (flere fliser settes sammen ved behov).
2. Toppcellen er høyeste celle innen 1 celle fra toppunktet i steg 0c.
3. Morfologisk rekonstruksjon ved dilatasjon (skimage.morphology.reconstruction) med frø i alle
   celler høyere enn toppen og maske = høydemodellen gir i toppcellen nettopp skarhøyden c.
   Det er samme definisjon som «dynamikk» i morfologi og «prominens» i fjellsport.
4. Samme rekonstruksjon med frø langs kanten av vinduet gir det høyeste skaret ut av vinduet (c_kant).
   Er c ≥ c_kant, kan ingen vei ut av vinduet gi et høyere skar, og verdien er eksakt.
   Ellers er primærfaktoren minst h − c_kant. Da prøves 15 km og deretter 40 km. Er den fortsatt
   ikke eksakt (de høyeste fjellene), lagres bare nedre grense.

Copernicus er en overflatemodell på 30 m. Spisse topper blir lavere og smale skar blir høyere enn i
virkeligheten, så små primærfaktorer (under ca. 20 m) er usikre. Se kontroll mot DTM 10 i README.

Skriver data/primaerfaktor.parquet (fid, primaer_m, eksakt, radius_km, h_dem, skar_m) og
data/primaerfaktor_sammendrag.json. Kjør: python skript/00d_primaerfaktor.py [antall for test]
"""
import json
import math
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.merge import merge
from skimage.morphology import reconstruction

sys.path.insert(0, str(Path(__file__).resolve().parent))
from importlib import import_module  # noqa: E402

kontroll = import_module("04_toppkontroll")  # flis_url og GDAL-oppsett

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
RADIER_KM = (5, 15, 40)
GRENSER = (10, 20, 30, 50, 100, 150)
lokal = threading.local()


def flis(lon0: int, lat0: int):
    """Åpne fliser holdes per tråd, så GDAL kan gjenbruke blokkene den har hentet."""
    if not hasattr(lokal, "fliser"):
        lokal.fliser = {}
    k = (lon0, lat0)
    if k not in lokal.fliser:
        try:
            lokal.fliser[k] = rasterio.open(kontroll.flis_url(lon0 + 0.5, lat0 + 0.5))
        except Exception:  # noqa: BLE001  (hav: ingen flis)
            lokal.fliser[k] = None
    return lokal.fliser[k]


def vindu(lon: float, lat: float, r_m: float):
    dlat = r_m / 111320
    dlon = r_m / (111320 * math.cos(math.radians(lat)))
    b = (lon - dlon, lat - dlat, lon + dlon, lat + dlat)
    kilder = [f for lo in range(math.floor(b[0]), math.floor(b[2]) + 1)
              for la in range(math.floor(b[1]), math.floor(b[3]) + 1) if (f := flis(lo, la)) is not None]
    midt = flis(math.floor(lon), math.floor(lat))
    a, t = merge(kilder, bounds=b, res=midt.res, nodata=-9999, resampling=rasterio.enums.Resampling.nearest)
    a = a[0].astype("float32")
    a[a < -1000] = 0  # hav og manglende data regnes som havnivå
    return a, t


def primaer(rad) -> dict:
    for r_km in RADIER_KM:
        a, t = vindu(rad.lon, rad.lat, r_km * 1000)
        r, c = rasterio.transform.rowcol(t, rad.lon, rad.lat)
        r0, r1, c0, c1 = max(r - 1, 0), min(r + 2, a.shape[0]), max(c - 1, 0), min(c + 2, a.shape[1])
        blokk = a[r0:r1, c0:c1]
        i = np.unravel_index(np.argmax(blokk), blokk.shape)
        pr, pc = r0 + i[0], c0 + i[1]
        h = float(a[pr, pc])
        bunn = float(a.min())
        hoyere = a > h
        c_hoy = bunn
        if hoyere.any():
            c_hoy = float(reconstruction(np.where(hoyere, a, bunn), a, method="dilation")[pr, pc])
        kant = np.zeros_like(hoyere)
        kant[0, :] = kant[-1, :] = kant[:, 0] = kant[:, -1] = True
        c_kant = float(reconstruction(np.where(kant, a, bunn), a, method="dilation")[pr, pc])
        if hoyere.any() and c_hoy >= c_kant:
            return {"fid": rad.fid, "primaer_m": h - c_hoy, "eksakt": True, "radius_km": r_km,
                    "h_dem": h, "skar_m": c_hoy}
    return {"fid": rad.fid, "primaer_m": h - c_kant, "eksakt": False, "radius_km": r_km, "h_dem": h,
            "skar_m": np.nan}


def main() -> None:
    t = gpd.read_parquet(DATA / ("topper_alle_4326.parquet" if (DATA / "topper_alle_4326.parquet").exists() else "topper_4326.parquet"))
    t["lon"], t["lat"] = t.geometry.x, t.geometry.y
    if len(sys.argv) > 1:
        t = t.sample(int(sys.argv[1]), random_state=930)
    # Sorter etter flis, så trådene treffer de samme blokkene
    t = t.assign(fl=np.floor(t.lon) * 100 + np.floor(t.lat)).sort_values(["fl", "lat"])
    ut = []
    with ThreadPoolExecutor(8) as ex:
        for i, res in enumerate(ex.map(primaer, t[["fid", "lon", "lat"]].itertuples())):
            ut.append(res)
            if i % 500 == 0:
                print(i, res, file=sys.stderr, flush=True)
    p = pd.DataFrame(ut)
    p["primaer_m"] = p["primaer_m"].round(1)
    navn = "primaerfaktor" if len(sys.argv) == 1 else "primaerfaktor_test"
    p.to_parquet(DATA / f"{navn}.parquet")

    j = t[["fid", "navn", "hoyde"]].merge(p, on="fid")
    avst = pd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "alle_m"])
    j = j.merge(avst, on="fid", how="left")
    per_grense = {}
    for g in (0,) + GRENSER:
        u = j[j["primaer_m"] >= g]
        per_grense[str(g)] = {"topper": int(len(u)),
                              "andel_rute_innen_1km": round(float((u["alle_m"] <= 1000).mean()), 4),
                              "median_avstand_m": round(float(u["alle_m"].median()))}
    s = {
        "kilde": "Copernicus DEM GLO-30, vindu 5/15/40 km, morfologisk rekonstruksjon",
        "topper": int(len(p)), "eksakt": int(p["eksakt"].sum()),
        "radius_km": p["radius_km"].value_counts().sort_index().to_dict(),
        "median_primaer_m": float(p["primaer_m"].median()),
        "per_grense": per_grense,
        "storst": j.sort_values("primaer_m", ascending=False).head(10)[["navn", "hoyde", "primaer_m", "eksakt"]]
                  .to_dict(orient="records"),
    }
    (DATA / f"{navn}_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2, default=float),
                                                 encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
