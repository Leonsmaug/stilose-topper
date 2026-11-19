"""Steg 5: veisegmenter og vann fra Overture Maps for Jotunheimen-utsnittet.

Henter transportation/segment (veier) og base/water (innsjøer, elver som flater), som brukes som
sperre i gangtidsflaten (DTM-et er flatt over vann, så uten vannmaske ville man «gått» over Gjende).

Leser GeoParquet rett fra S3 (s3://overturemaps-us-west-2, anonymt) og henter bare radgruppene
der bbox-statistikken overlapper utsnittet. Det er hele poenget med skybaserte formater:
vi leser noen titalls MB av en 70 GB stor tabell.

Overture-katalogen (stac.overturemaps.org) er sperret i sandkassen, så releasen settes her.
Kjør: AWS_CA_BUNDLE=/root/.ccr/ca-bundle.crt python 05_hent_overture_veier.py
Skriver data/jotunheimen/overture_vei.parquet og overture_vann.parquet (EPSG:25833).
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import s3fs
import shapely

RELEASE = "2026-11-18.0"
BBOX = (6.43, 60.75, 9.82, 62.41)  # lon/lat, Jotunheimen-utsnittet (E 56–219 km, N 6763–6931 km i UTM 33)
TYPER = {
    "segment": ("transportation", ["id", "geometry", "bbox", "subtype", "class", "subclass", "names",
                                   "access_restrictions", "road_surface"], "overture_vei.parquet"),
    "water": ("base", ["id", "geometry", "bbox", "subtype", "class", "names"], "overture_vann.parquet"),
}
UTMAPPE = Path(__file__).resolve().parents[1] / "data" / "jotunheimen"

fs = s3fs.S3FileSystem(anon=True, client_kwargs={"region_name": "us-west-2"})


def statistikk(md, rg: int, navn: str):
    """Min/maks for en bbox-kolonne i en radgruppe."""
    rad = md.row_group(rg)
    for i in range(rad.num_columns):
        k = rad.column(i)
        if k.path_in_schema == navn and k.statistics is not None and k.statistics.has_min_max:
            return k.statistics.min, k.statistics.max
    return None


def les_fil(sti: str, kolonner: list[str]) -> pa.Table | None:
    with fs.open(sti, "rb", block_size=2**20) as f:
        pf = pq.ParquetFile(f)
        md = pf.metadata
        treff = []
        for rg in range(md.num_row_groups):
            xmin = statistikk(md, rg, "bbox.xmin")
            ymin = statistikk(md, rg, "bbox.ymin")
            xmax = statistikk(md, rg, "bbox.xmax")
            ymax = statistikk(md, rg, "bbox.ymax")
            if None in (xmin, ymin, xmax, ymax):
                continue
            if xmin[0] <= BBOX[2] and xmax[1] >= BBOX[0] and ymin[0] <= BBOX[3] and ymax[1] >= BBOX[1]:
                treff.append(rg)
        if not treff:
            return None
        t = pf.read_row_groups(treff, columns=kolonner)
    b = t.column("bbox").combine_chunks()
    xmin, ymin = b.field("xmin").to_numpy(), b.field("ymin").to_numpy()
    xmax, ymax = b.field("xmax").to_numpy(), b.field("ymax").to_numpy()
    m = (xmin <= BBOX[2]) & (xmax >= BBOX[0]) & (ymin <= BBOX[3]) & (ymax >= BBOX[1])
    t = t.filter(pa.array(m))
    return t if t.num_rows else None


def hent(typ: str) -> None:
    tema, kolonner, filnavn = TYPER[typ]
    sti = f"overturemaps-us-west-2/release/{RELEASE}/theme={tema}/type={typ}/"
    filer = sorted(x for x in fs.ls(sti) if x.endswith(".parquet"))
    print(f"{typ}: {len(filer)} filer i {RELEASE}", file=sys.stderr)
    with ThreadPoolExecutor(16) as ex:
        deler = [t for t in ex.map(lambda f: les_fil(f, kolonner), filer) if t is not None]
    t = pa.concat_tables(deler)
    df = t.drop(["bbox"]).to_pandas()
    geo = gpd.GeoDataFrame(df.drop(columns="geometry"),
                           geometry=shapely.from_wkb(df["geometry"]), crs=4326)
    if typ == "segment":
        geo = geo[geo["subtype"] == "road"]
    else:
        geo = geo[geo.geom_type.isin(["Polygon", "MultiPolygon"])]
    # Nested kolonner lagres som tekst for å holde filen enkel
    for k in ["names", "access_restrictions", "road_surface"]:
        if k in geo:
            geo[k] = geo[k].map(lambda v: None if v is None else str(v))
    geo = geo.to_crs(25833)
    UTMAPPE.mkdir(parents=True, exist_ok=True)
    geo.to_parquet(UTMAPPE / filnavn)
    print(geo["class"].value_counts().head(15).to_string())
    print(f"{len(geo)} objekter skrevet til {UTMAPPE / filnavn}")


def main() -> None:
    for typ in sys.argv[1:] or list(TYPER):
        hent(typ)


if __name__ == "__main__":
    main()
