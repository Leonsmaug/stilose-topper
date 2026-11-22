"""Steg 0f: beholder bare topper med primærfaktor ≥ 30 m (Oles valg 22.11.2026).

Alle 10 569 toppene fra steg 0c ligger i data/topper_alle_4326.parquet.
data/topper_4326.parquet skrives på nytt med kolonnen primaer_m og bare toppene over grensen.
fid beholdes, så resultater fra steg 0d/0e kan kobles på. Kjør steg 03 og videre etterpå.

Grensen gjelder primærfaktor regnet fra Copernicus (steg 0d). Kontroll mot DTM 10 (steg 0e) viser
at antallet over grensen blir nesten det samme, men 9–12 % av enkelttoppene havner på hver sin side.
Kjør: python skript/00f_filtrer_primaer.py
"""
import json
import shutil
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROT = Path(__file__).resolve().parents[1]
DATA = ROT / "data"
GRENSE_M = 30


def main() -> None:
    alle = DATA / "topper_alle_4326.parquet"  # skrives av steg 0c
    if not alle.exists():
        shutil.copy(DATA / "topper_4326.parquet", alle)
    t = gpd.read_parquet(alle)
    p = pd.read_parquet(DATA / "primaerfaktor.parquet", columns=["fid", "primaer_m", "eksakt"])
    t = t.drop(columns=[c for c in ["primaer_m"] if c in t]).merge(p[["fid", "primaer_m"]], on="fid", how="left")
    ut = t[t["primaer_m"] >= GRENSE_M].copy()
    ut.to_parquet(DATA / "topper_4326.parquet")
    s = {"grense_m": GRENSE_M, "alle": int(len(t)), "beholdt": int(len(ut)), "tatt_ut": int(len(t) - len(ut)),
         "per_type": ut["navneobjekttype"].value_counts().to_dict(),
         "tatt_ut_per_type": t[t["primaer_m"] < GRENSE_M]["navneobjekttype"].value_counts().to_dict(),
         "flagg_beholdt": int(ut["flagg"].sum())}
    (DATA / "topper_primaer_sammendrag.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False))


if __name__ == "__main__":
    main()
