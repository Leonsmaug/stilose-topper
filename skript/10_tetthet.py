"""Steg 10: tetthet av fotruter per kommune (pensum 3.2, tetthet per sone).

Kommunegrenser fra Overture divisions (division_area, subtype county, class land: 357 kommuner),
lest rett fra S3 med filter på country = NO. For hver kommune:
- km fotrute og km merket fotrute i Turrutebasen, og km per 100 km² landareal (normalisert, ikke antall)
- antall topper over 1 000 moh. og andel med fotrute innen 1 km i luftlinje
Fotrutene klippes mot kommunen (overlay), så en rute som krysser en grense deles og telles bare én gang.

Kjør: AWS_CA_BUNDLE=/root/.ccr/ca-bundle.crt python 10_tetthet.py
Skriver data/kommuner.parquet, data/tetthet_kommune.json og nettkart/data/kommuner_tetthet.geojson.
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import s3fs
import shapely

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
RELEASE = "2026-11-18.0"


def hent_kommuner() -> gpd.GeoDataFrame:
    sti = DATA / "kommuner.parquet"
    if sti.exists():
        return gpd.read_parquet(sti)
    fs = s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-west-2"})
    mappe = f"overturemaps-us-west-2/release/{RELEASE}/theme=divisions/type=division_area/"
    deler = []
    for fil in sorted(x for x in fs.ls(mappe) if x.endswith(".parquet")):
        with fs.open(fil, "rb", block_size=2**20) as f:
            t = pq.read_table(f, columns=["id", "geometry", "subtype", "class", "names", "region"],
                              filters=[("country", "=", "NO"), ("subtype", "=", "county"), ("class", "=", "land")])
        if t.num_rows:
            deler.append(t)
    df = pa.concat_tables(deler).to_pandas()
    k = gpd.GeoDataFrame({"kommune": df["names"].map(lambda n: n["primary"]), "region": df["region"]},
                         geometry=shapely.from_wkb(df["geometry"]), crs=4326).to_crs(25833)
    k.to_parquet(sti)
    return k


def main() -> None:
    k = hent_kommuner()
    k["areal_km2"] = k.area / 1e6
    print(f"{len(k)} kommuner, {k['areal_km2'].sum():,.0f} km²")

    r = gpd.read_parquet(DATA / "fotrute.parquet", columns=["merking", "geometry"])
    deler = gpd.overlay(r, k[["kommune", "geometry"]], how="intersection", keep_geom_type=True)
    deler["km"] = deler.length / 1000
    km = deler.groupby("kommune")["km"].sum()
    km_merket = deler[deler["merking"] == "JA"].groupby("kommune")["km"].sum()

    t = gpd.read_parquet(DATA / "topp_avstand.parquet", columns=["fid", "alle_m", "geometry"])
    t = gpd.sjoin(t, k[["kommune", "geometry"]], predicate="within", how="left")
    topp = t.groupby("kommune").agg(topper=("fid", "size"), innen_1km=("alle_m", lambda s: (s < 1000).mean()))

    k = k.set_index("kommune")
    k["km_rute"] = km.reindex(k.index).fillna(0)
    k["km_merket"] = km_merket.reindex(k.index).fillna(0)
    k["km_per_100km2"] = k["km_rute"] / k["areal_km2"] * 100
    k = k.join(topp)
    k["topper"] = k["topper"].fillna(0).astype(int)
    k = k.reset_index()

    m = k[k["topper"] >= 10].sort_values("km_per_100km2")

    def poster(df):
        return df[["kommune", "topper", "km_per_100km2", "innen_1km"]].round(2).astype(object) \
            .where(df[["kommune", "topper", "km_per_100km2", "innen_1km"]].notna(), None).to_dict(orient="records")

    ut = {
        "kilde_grenser": f"Overture divisions {RELEASE} (division_area, county, land)",
        "km_rute_totalt": round(float(k["km_rute"].sum())),
        "median_km_per_100km2": round(float(k["km_per_100km2"].median()), 1),
        "fjellkommuner_min_10_topper": int(len(m)),
        "tynnest_fjellkommuner": poster(m.head(10)),
        "tettest_fjellkommuner": poster(m.tail(10)),
        "korrelasjon_tetthet_innen_1km": round(float(m["km_per_100km2"].corr(m["innen_1km"], method="spearman")), 2),
        "utvalgte": poster(k[k["kommune"].isin(["Bykle", "Valle", "Sirdal", "Lom", "Vang", "Luster", "Kristiansand"])]),
    }
    (DATA / "tetthet_kommune.json").write_text(json.dumps(ut, ensure_ascii=False, indent=2),
                                                              encoding="utf-8")
    print(json.dumps(ut, ensure_ascii=False, indent=1)[:2500])

    kart = k[["kommune", "areal_km2", "km_rute", "km_per_100km2", "topper", "innen_1km", "geometry"]].copy()
    kart["geometry"] = kart.geometry.simplify(250)
    for c, d in [("areal_km2", 0), ("km_rute", 0), ("km_per_100km2", 1), ("innen_1km", 2)]:
        kart[c] = kart[c].round(d)
    sti = ROT / "nettkart" / "data" / "kommuner_tetthet.geojson"
    tekst = kart.to_crs(4326).to_json(drop_id=True, ensure_ascii=False)
    d = json.loads(tekst)

    def rund(c):
        return [rund(x) for x in c] if isinstance(c[0], list) else [round(c[0], 4), round(c[1], 4)]

    for f in d["features"]:
        f["geometry"]["coordinates"] = rund(f["geometry"]["coordinates"])
    sti.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{sti.name}: {sti.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
