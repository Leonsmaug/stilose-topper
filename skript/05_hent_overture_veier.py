"""Steg 5: veisegmenter og vann fra Overture Maps for analyseområdet (OMRADE, se omrader.py).

Henter transportation/segment (veier) og base/water (innsjøer, elver som flater), som brukes som
sperre i gangtidsflaten (DTM-et er flatt over vann, så uten vannmaske ville man «gått» over Gjende).

Leser GeoParquet rett fra S3 (s3://overturemaps-us-west-2, anonymt) og henter bare radgruppene
der bbox-statistikken overlapper utsnittet. Det er hele poenget med skybaserte formater:
vi leser noen titalls MB av en 70 GB stor tabell.

Overture-katalogen (stac.overturemaps.org) er sperret i sandkassen, så releasen settes her.
Kjør: OMRADE=setesdal AWS_CA_BUNDLE=/root/.ccr/ca-bundle.crt python 05_hent_overture_veier.py
Skriver data/<område>/overture_vei.parquet, overture_vann.parquet og nve_bre.parquet (EPSG:25833).
Breflatene kommer fra NVE Breatlas (kart.nve.no), ikke Overture.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))  # omrader.py (også med python -I)
import omrader  # noqa: E402

RELEASE = "2026-11-18.0"
BBOX = omrader.bbox_lonlat()  # lon/lat-rektangel rundt rutenettet
TYPER = {
    "segment": ("transportation", ["id", "geometry", "bbox", "subtype", "class", "subclass", "names",
                                   "access_restrictions", "road_surface"], "overture_vei.parquet"),
    "water": ("base", ["id", "geometry", "bbox", "subtype", "class", "names"], "overture_vann.parquet"),
}
UTMAPPE = omrader.MAPPE
UTMAPPE.mkdir(parents=True, exist_ok=True)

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


def hent_bre() -> None:
    """Breflater fra NVE Breatlas (2018–2019) i rutenettet, som sperre i trasé-forslagene (steg 7)."""
    import json
    import urllib.parse
    import urllib.request

    v, s, o, n = omrader.BOUNDS
    flater, offset = [], 0
    while True:
        q = urllib.parse.urlencode({
            "where": "1=1", "geometry": f"{v},{s},{o},{n}", "geometryType": "esriGeometryEnvelope",
            "inSR": 25833, "outSR": 25833, "spatialRel": "esriSpatialRelIntersects", "outFields": "*",
            "f": "geojson", "resultOffset": offset, "resultRecordCount": 1000})
        url = "https://kart.nve.no/enterprise/rest/services/Bre2/FeatureServer/9/query?" + q
        with urllib.request.urlopen(url, timeout=120) as r:
            d = json.load(r)
        flater += d["features"]
        if len(d["features"]) < 1000:
            break
        offset += 1000
    bre = gpd.GeoDataFrame.from_features(flater, crs=25833) if flater else gpd.GeoDataFrame(geometry=[], crs=25833)
    bre.to_parquet(UTMAPPE / "nve_bre.parquet")
    print(f"{len(bre)} breflater, {bre.area.sum() / 1e6:.0f} km², skrevet til {UTMAPPE / 'nve_bre.parquet'}")


def main() -> None:
    for typ in sys.argv[1:] or [*TYPER, "bre"]:
        hent_bre() if typ == "bre" else hent(typ)


if __name__ == "__main__":
    main()
