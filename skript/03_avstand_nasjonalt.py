"""Steg 3: avstand i luftlinje fra hver topp til nærmeste fotrute (hele landet).

Leser data/topper_4326.parquet og data/fotrute.parquet (EPSG:25833).
Skriver data/topp_avstand.parquet, data/avstand_sammendrag.json og figur avstand_kurve.png.

Avstand regnes i EPSG:25833. Utenfor sone 33 (vest for 12°Ø og øst for 18°Ø) gir
UTM-skalaen en liten feil (under 0,1 % i Norge), som er uten betydning for terskler i hele 100 m.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"

FYLKER = {
    "03": "Oslo", "11": "Rogaland", "15": "Møre og Romsdal", "18": "Nordland",
    "31": "Østfold", "32": "Akershus", "33": "Buskerud", "34": "Innlandet",
    "39": "Vestfold", "40": "Telemark", "42": "Agder", "46": "Vestland",
    "50": "Trøndelag", "55": "Troms", "56": "Finnmark",
}
TERSKLER = [250, 500, 1000, 2000]


def naermeste(topper: gpd.GeoDataFrame, ruter: gpd.GeoDataFrame, prefiks: str) -> pd.DataFrame:
    """Nærmeste rute og avstand for hver topp."""
    j = gpd.sjoin_nearest(topper[["fid", "geometry"]], ruter[["lokalid", "geometry"]],
                          how="left", distance_col="d")
    j = j.sort_values("d").drop_duplicates("fid")  # likt avstand til flere ruter
    return j[["fid", "d", "lokalid"]].rename(columns={"d": f"{prefiks}_m", "lokalid": f"{prefiks}_lokalid"})


def main() -> None:
    topper = gpd.read_parquet(DATA / "topper_4326.parquet").to_crs(25833)
    ruter = gpd.read_parquet(DATA / "fotrute.parquet")
    if ruter.crs is None or ruter.crs.to_epsg() != 25833:
        sys.exit(f"Uventet CRS på fotrute: {ruter.crs}")

    # Hovedvariant: alle fotruter (beslutning Q7/Q8)
    res = topper[["fid", "navn", "hoyde", "kommunenr", "geometry"]].copy()
    res = res.merge(naermeste(topper, ruter, "alle"), on="fid")

    # Følsomhet: bare merkede, og bare merkede som ikke følger bilvei/traktorvei/skogsbilvei
    merket = ruter[ruter["merking"] == "JA"]
    res = res.merge(naermeste(topper, merket, "merket"), on="fid")
    vei = merket["rute_folger"].fillna("").str.contains(r"\b(?:BV|TR|SB|TV)\b", regex=True)
    res = res.merge(naermeste(topper, merket[~vei], "merket_ikke_vei"), on="fid")

    res["fylkenr"] = res["kommunenr"].str[:2]
    res["fylke"] = res["fylkenr"].map(FYLKER)
    res.to_parquet(DATA / "topp_avstand.parquet")

    n = len(res)
    sammendrag = {"antall_topper": n, "terskler_m": TERSKLER, "varianter": {}}
    for v in ["alle", "merket", "merket_ikke_vei"]:
        d = res[f"{v}_m"]
        sammendrag["varianter"][v] = {
            "andel_innen": {t: round(float((d <= t).mean()), 4) for t in TERSKLER},
            "median_m": round(float(d.median())),
            "p90_m": round(float(d.quantile(0.9))),
            "maks_m": round(float(d.max())),
        }

    per_fylke = (res.assign(uten=res["alle_m"] > 1000)
                 .groupby("fylke")
                 .agg(topper=("fid", "size"), uten_rute_1km=("uten", "sum"), median_m=("alle_m", "median")))
    per_fylke["andel_uten"] = (per_fylke["uten_rute_1km"] / per_fylke["topper"]).round(3)
    per_fylke["median_m"] = per_fylke["median_m"].round()
    per_fylke = per_fylke.sort_values("uten_rute_1km", ascending=False)
    sammendrag["per_fylke"] = per_fylke.reset_index().to_dict(orient="records")
    sammendrag["lengst_unna"] = (res.nlargest(10, "alle_m")[["navn", "hoyde", "fylke", "alle_m"]]
                                 .round({"alle_m": 0}).to_dict(orient="records"))

    (DATA / "avstand_sammendrag.json").write_text(
        json.dumps(sammendrag, ensure_ascii=False, indent=2, default=float), encoding="utf-8")

    # Kumulativ kurve 0–5 km
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    x = np.linspace(0, 5000, 501)
    for v, etikett, stil in [("alle", "Alle fotruter", "-"),
                             ("merket", "Bare merkede", "--"),
                             ("merket_ikke_vei", "Merkede, ikke på vei", ":")]:
        d = np.sort(res[f"{v}_m"].to_numpy())
        ax.plot(x / 1000, np.searchsorted(d, x, side="right") / n * 100, stil, label=etikett, color="#1f4e79")
    for t in TERSKLER:
        ax.axvline(t / 1000, color="#999", lw=0.6)
    ax.set_xlabel("Avstand i luftlinje fra topp til nærmeste fotrute (km)")
    ax.set_ylabel(f"Andel av {n:,} topper (%)".replace(",", " "))
    ax.set_xlim(0, 5)
    ax.set_ylim(0, 100)
    ax.grid(alpha=0.2)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Topper over 1 000 moh. etter avstand til fotrute i Turrutebasen")
    fig.tight_layout()
    fig.savefig(ROT / "avstand_kurve.png")

    print(json.dumps(sammendrag, ensure_ascii=False, indent=1, default=float))


if __name__ == "__main__":
    main()
