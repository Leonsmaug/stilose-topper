"""Steg 0e: kontroll av primærfaktoren fra steg 0d mot Kartverkets DTM 10 (terrengmodell, 10 m).

Samme metode som 0d (morfologisk rekonstruksjon i vindu på 5 og 15 km), men i UTM 33 på DTM 10.
Bare topper der hele 15 km-vinduet ligger innenfor DTM-flisene tas med. DTM 10 er en terrengmodell
med tre ganger finere oppløsning, så den viser hvor mye Copernicus (30 m overflatemodell) bommer
på små primærfaktorer.

Skriver data/<område>/primaerfaktor_dtm10.parquet og data/<område>/primaerfaktor_dtm10_sammendrag.json.
Kjør: OMRADE=jotunheimen python skript/00e_primaerfaktor_dtm10.py <mappe med DTM 10-fliser>
"""
import glob
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.windows
from rasterio.merge import merge
from shapely.geometry import box
from shapely.ops import unary_union
from scipy.ndimage import label
from skimage.morphology import reconstruction

sys.path.insert(0, str(Path(__file__).resolve().parent))
from omrader import NOKKEL as OMRADE  # noqa: E402

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
RADIER_M = (5000, 15000)
KLATRE_TOL_M = 3
FILER = sorted(glob.glob(f"{sys.argv[1]}/*.tif"))
DEKNING = unary_union([box(*rasterio.open(f).bounds) for f in FILER])


def primaer(rad) -> dict:
    for r_m in RADIER_M:
        # Vinduet skjæres ut av hele området, som er lest inn i minnet én gang (se main)
        rr_, cc_ = rasterio.transform.rowcol(T, [rad.x - r_m, rad.x + r_m], [rad.y + r_m, rad.y - r_m])
        a = A[None, max(rr_[0], 0):rr_[1], max(cc_[0], 0):cc_[1]]
        t = rasterio.windows.transform(rasterio.windows.Window(max(cc_[0], 0), max(rr_[0], 0), 1, 1), T)
        a = a[0].copy()
        a[a < -1000] = 0
        r, c = rasterio.transform.rowcol(t, rad.x, rad.y)
        # Toppunktet i 0c er midten av en 30 m-celle, og Copernicus kan være forskjøvet noen titalls meter.
        # Høyeste DTM 10-celle innen 90 m (samme avstand som sammenslåingen i 0c) er toppen her.
        # Klatring til nærmeste lokale maksimum ble prøvd først, men stoppet på små knauser i lisida.
        rr, cc = np.ogrid[-9:10, -9:10]
        sirkel = rr ** 2 + cc ** 2 <= 81
        r0, c0 = r - 9, c - 9
        blokk = np.where(sirkel, a[r0:r0 + 19, c0:c0 + 19], -np.inf)
        i = np.unravel_index(np.argmax(blokk), blokk.shape)
        pr, pc = r0 + i[0], c0 + i[1]
        # På slake kupler kan toppen i DTM 10 ligge lenger unna. Følg terrenget oppover så lenge det
        # henger sammen over (høyde − 3 m), så små knauser og trappetrinn i modellen ikke stopper oss.
        while True:
            lab, _ = label(a >= a[pr, pc] - KLATRE_TOL_M)
            komp = np.where(lab == lab[pr, pc], a, -np.inf)
            j = np.unravel_index(np.argmax(komp), komp.shape)
            if a[j] <= a[pr, pc]:
                break
            pr, pc = j
        h = float(a[pr, pc])
        bunn = float(a.min())
        hoyere = a > h
        c_hoy = float(reconstruction(np.where(hoyere, a, bunn), a)[pr, pc]) if hoyere.any() else bunn
        kant = np.zeros_like(hoyere)
        kant[0, :] = kant[-1, :] = kant[:, 0] = kant[:, -1] = True
        c_kant = float(reconstruction(np.where(kant, a, bunn), a)[pr, pc])
        if hoyere.any() and c_hoy >= c_kant:
            return {"fid": rad.fid, "primaer_dtm10_m": h - c_hoy, "eksakt_dtm10": True, "h_dtm10": h, "flyttet_m": float(np.hypot(pr - r, pc - c) * 10)}
    return {"fid": rad.fid, "primaer_dtm10_m": h - c_kant, "eksakt_dtm10": False, "h_dtm10": h, "flyttet_m": float(np.hypot(pr - r, pc - c) * 10)}


A, T = None, None


def main() -> None:
    global A, T
    with rasterio.Env(GDAL_CACHEMAX=512):
        kilder = [rasterio.open(f) for f in FILER]
        A, T = merge(kilder, nodata=-9999)
    A = A[0].astype("float32")
    print(f"DTM 10 lest inn: {A.shape}", file=sys.stderr, flush=True)
    t = gpd.read_parquet(DATA / ("topper_alle_4326.parquet" if (DATA / "topper_alle_4326.parquet").exists() else "topper_4326.parquet")).to_crs(25833)
    t = t[t.geometry.buffer(RADIER_M[-1], cap_style="square").within(DEKNING)].copy()
    t["x"], t["y"] = t.geometry.x, t.geometry.y
    print(f"{len(t)} topper med hele vinduet innenfor DTM 10 ({OMRADE})", file=sys.stderr)
    with ThreadPoolExecutor(4) as ex:
        p = pd.DataFrame(list(ex.map(primaer, t[["fid", "x", "y"]].itertuples())))
    ut = DATA / OMRADE
    p.to_parquet(ut / "primaerfaktor_dtm10.parquet")

    cop = pd.read_parquet(DATA / "primaerfaktor.parquet")
    j = p.merge(cop, on="fid")
    j = j[j["eksakt"] & j["eksakt_dtm10"]]
    d = j["primaer_m"] - j["primaer_dtm10_m"]
    s = {"omrade": OMRADE, "topper": int(len(j)),
         "copernicus_minus_dtm10_median_m": round(float(d.median()), 1),
         "abs_avvik_median_m": round(float(d.abs().median()), 1),
         "abs_avvik_p90_m": round(float(d.abs().quantile(0.9)), 1),
         "hoyde_copernicus_minus_dtm10_median_m": round(float((j["h_dem"] - j["h_dtm10"]).median()), 1),
         "samme_side_av_grense": {}}
    for g in (10, 20, 30, 50, 100, 150):
        a, b = j["primaer_m"] >= g, j["primaer_dtm10_m"] >= g
        s["samme_side_av_grense"][str(g)] = {
            "andel_enige": round(float((a == b).mean()), 3),
            "over_i_dtm10": int(b.sum()), "over_i_copernicus": int(a.sum())}
    (ut / "primaerfaktor_dtm10_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2),
                                                         encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
