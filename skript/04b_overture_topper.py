"""Steg 4b: topper over 1 000 moh. fra Overture Maps (base/land, class = peak) til kontroll av SSR-toppene.

Overture-toppene er OpenStreetMap-noder (natural=peak) med høyde fra OSM-taggen ele. De brukes som
uavhengig kilde i ISO 19157-kontrollen (fullstendighet), ikke som grunnlag.
Leser bare radgruppene som overlapper Norge (samme teknikk som steg 5) og klipper mot kommunene.

Kjør: AWS_CA_BUNDLE=/root/.ccr/ca-bundle.crt python skript/04b_overture_topper.py
Skriver data/overture_topper.parquet (EPSG:4326).
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from importlib import import_module  # noqa: E402

vei = import_module("05_hent_overture_veier")  # fs, statistikk, RELEASE
BBOX = (4.0, 57.9, 32.0, 71.3)


def les(sti: str) -> pa.Table | None:
    with vei.fs.open(sti, "rb", block_size=2**20) as f:
        pf = pq.ParquetFile(f)
        md = pf.metadata
        treff = []
        for rg in range(md.num_row_groups):
            s = [vei.statistikk(md, rg, f"bbox.{k}") for k in ("xmin", "ymin", "xmax", "ymax")]
            if None in s:
                continue
            if s[0][0] <= BBOX[2] and s[2][1] >= BBOX[0] and s[1][0] <= BBOX[3] and s[3][1] >= BBOX[1]:
                treff.append(rg)
        if not treff:
            return None
        t = pf.read_row_groups(treff, columns=["id", "geometry", "bbox", "subtype", "class", "names", "elevation"])
    t = t.filter(pa.compute.equal(t.column("class"), "peak"))
    return t if t.num_rows else None


def main() -> None:
    sti = f"overturemaps-us-west-2/release/{vei.RELEASE}/theme=base/type=land/"
    filer = sorted(x for x in vei.fs.ls(sti) if x.endswith(".parquet"))
    deler = [t for t in map(les, filer) if t is not None]
    t = pa.concat_tables(deler).to_pandas()
    t = t[t["elevation"].fillna(-1) >= 1000]
    g = gpd.GeoDataFrame({"overture_id": t["id"].values,
                          "navn": [n.get("primary") if isinstance(n, dict) else None for n in t["names"]],
                          "ele": t["elevation"].values},
                         geometry=shapely.from_wkb(t["geometry"].values), crs=4326)
    g = g.cx[BBOX[0]:BBOX[2], BBOX[1]:BBOX[3]]
    land = gpd.read_parquet(DATA / "kommuner.parquet").to_crs(4326)
    g = gpd.sjoin(g, land[["geometry"]], predicate="within").drop(columns="index_right").drop_duplicates("overture_id")
    g.to_parquet(DATA / "overture_topper.parquet")
    print(f"{len(g)} Overture-topper ≥ 1 000 moh. i Norge (release {vei.RELEASE})")


if __name__ == "__main__":
    main()
