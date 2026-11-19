"""Steg 7: forslag til trasé for nye stier i Jotunheimen (beslutning Q20, lokaliseringsdelen).

For hver topp i de seks kommunene med gangtid over 3 timer:
1. Minste-kostnadsvei *fra toppen* ut til alle celler med fotrute innenfor ±8 km, med kostnad som for
   en ny, merket sti: Tobler-fart uten terrengfaktor (sti-fart). Sperret: bre (NVE Breatlas),
   helning over 35° og vann. Innenfor 60 m fra toppunktet er bratt terreng tillatt (spisse tinder).
2. Ny gangtid = gangtid fra vei til rutecellen (fra steg 6) + tid på den nye stien.
   Vi velger rutecellen som gir lavest ny gangtid.
3. Tidsgevinst = gangtid i dag − ny gangtid.
De fem toppene med størst gevinst, minst 3 km fra hverandre, blir forslag.

Forslagene illustrerer metoden. De er ikke vurdert for skredfare, vern, eierforhold eller slitasje.

Kjør: python 07_trase.py <mappe med DTM 10-fliser>
Skriver data/jotunheimen/trase_kandidater.parquet og trase_forslag.geojson (EPSG:4326).
"""
import importlib.util
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from shapely.geometry import LineString
from skimage.graph import MCP_Geometric

HER = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gangtid", HER / "06_gangtid_jotunheimen.py")
g6 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g6)

UT = g6.UT
CELLE = g6.CELLE
VINDU_M = 8000
MAKS_HELNING = np.tan(np.radians(35))
TOPP_FRI_CELLER = 3
MIN_AVSTAND_M = 3000
ANTALL = 5


def main() -> None:
    dem, t = g6.les_dtm(sys.argv[1] if len(sys.argv) > 1 else "dtm10")
    form = dem.shape
    gy, gx = np.gradient(dem, CELLE)
    S = np.hypot(gx, gy)
    del gx, gy

    with rasterio.open(UT / "gangtid_20m.tif") as src:
        timer = src.read(1)
        assert src.transform == t and timer.shape == form, "gangtid_20m.tif passer ikke med DTM-rutenettet"

    B = g6.BOUNDS
    ruter = gpd.read_parquet(g6.DATA / "fotrute.parquet", columns=["geometry"]).cx[B[0]:B[2], B[1]:B[3]]
    vann = gpd.read_parquet(UT / "overture_vann.parquet", columns=["geometry"])
    bre = gpd.read_parquet(UT / "nve_bre.parquet", columns=["geometry"])

    def r(geom, alle=True):
        return rasterize(((x, 1) for x in geom if x is not None and not x.is_empty), out_shape=form,
                         transform=t, all_touched=alle, dtype="uint8").astype(bool)

    sti = r(ruter.geometry)
    sperre = r(vann.geometry, alle=False) | r(bre.geometry, alle=False) | (S > MAKS_HELNING) | np.isnan(dem)
    sperre &= ~sti
    kost_ny = (3.6 / (6.0 * np.exp(-3.5 * (np.nan_to_num(S, nan=10) + 0.05)))).astype("float64")  # s/m, sti-fart

    topper = gpd.read_parquet(UT / "topper_gangtid.parquet")
    kand = topper[topper["i_seks_kommuner"] & (topper["gangtid_t"] > 3)].copy()
    v = int(VINDU_M / CELLE)
    rader = []
    for i, p in enumerate(kand.itertuples()):
        r0, c0 = rasterio.transform.rowcol(t, p.geometry.x, p.geometry.y)
        ra, rb, ca, cb = max(r0 - v, 0), min(r0 + v + 1, form[0]), max(c0 - v, 0), min(c0 + v + 1, form[1])
        k = kost_ny[ra:rb, ca:cb].copy()
        sp = sperre[ra:rb, ca:cb].copy()
        yy, xx = np.ogrid[ra - r0:rb - r0, ca - c0:cb - c0]
        sp[(yy ** 2 + xx ** 2) <= TOPP_FRI_CELLER ** 2] = False
        k[sp] = np.inf
        st = sti[ra:rb, ca:cb]
        if not st.any():
            continue
        mcp = MCP_Geometric(k, fully_connected=True)
        sek, _ = mcp.find_costs([(r0 - ra, c0 - ca)])
        ny_sti_t = sek * CELLE / 3600
        total = np.where(st, timer[ra:rb, ca:cb] + ny_sti_t, np.inf)
        if not np.isfinite(total).any():
            continue
        j = np.unravel_index(np.argmin(total), total.shape)
        sti_celler = mcp.traceback(j)
        xy = [rasterio.transform.xy(t, a + ra, b + ca) for a, b in sti_celler]
        linje = LineString(xy) if len(xy) > 1 else None
        rader.append({
            "fid": p.fid, "navn": p.navn, "hoyde": p.hoyde, "kommune": p.kommune,
            "gangtid_naa_t": float(p.gangtid_t), "ny_gangtid_t": float(total[j]),
            "gevinst_t": float(p.gangtid_t - total[j]),
            "ny_sti_t": float(ny_sti_t[j]), "ny_sti_km": (linje.length / 1000) if linje else 0.0,
            "stigning_m": float(p.hoyde - dem[j[0] + ra, j[1] + ca]),
            "geometry": linje,
        })
        if i % 25 == 0:
            print(f"{i}/{len(kand)}", file=sys.stderr)

    res = gpd.GeoDataFrame(rader, geometry="geometry", crs=25833).sort_values("gevinst_t", ascending=False)
    res.to_parquet(UT / "trase_kandidater.parquet")

    valgt = []
    for row in res.itertuples():
        pkt = topper.loc[topper["fid"] == row.fid, "geometry"].iloc[0]
        if all(pkt.distance(topper.loc[topper["fid"] == f, "geometry"].iloc[0]) >= MIN_AVSTAND_M for f in valgt):
            valgt.append(row.fid)
        if len(valgt) == ANTALL:
            break
    forslag = res[res["fid"].isin(valgt)].copy()
    forslag["geometry"] = forslag.geometry.simplify(CELLE / 2)
    forslag.to_crs(4326).to_file(UT / "trase_forslag.geojson", driver="GeoJSON")

    s = {
        "kandidater": int(len(kand)), "beregnet": int(len(res)),
        "gevinst_median_t": round(float(res["gevinst_t"].median()), 2),
        "forslag": forslag.drop(columns="geometry").round(2).to_dict(orient="records"),
    }
    (UT / "trase_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2, default=float),
                                              encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
