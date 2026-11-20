"""Analyseområdene for gangtid og trasé-forslag (steg 5–8).

Velg område med miljøvariabelen OMRADE (standard «jotunheimen»), f.eks.
  OMRADE=setesdal python 06_gangtid.py <mappe med DTM 10-fliser>

- bounds: rutenettet i UTM 33 (kjerneområdet + ca. 15 km, så veier utenfor kan være startpunkt)
- kjerne: hvilke topper som telles i resultatene. Jotunheimen avgrenses med seks kommuner
  (Lom, Vågå, Vang, Skjåk, Luster, Årdal). Setesdalsheiene følger ikke kommune- eller fylkesgrenser,
  så der brukes et rektangel over heiene mellom Setesdal, Ryfylke og Vest-Telemark.
"""
import os
from pathlib import Path

from pyproj import Transformer

OMRADER = {
    "jotunheimen": {
        "navn": "Jotunheimen",
        "bounds": (56000, 6763000, 219000, 6931000),
        "kjerne_kommuner": {"3433", "3434", "3435", "3454", "4643", "4644"},
        "kjerne_boks": None,
    },
    "setesdal": {
        "navn": "Setesdalsheiene",
        "bounds": (-20000, 6505000, 125000, 6675000),
        "kjerne_kommuner": None,
        "kjerne_boks": (-5000, 6520000, 110000, 6660000),
    },
}
KOMMUNENAVN = {
    "3433": "Skjåk", "3434": "Lom", "3435": "Vågå", "3454": "Vang", "4643": "Årdal", "4644": "Luster",
    "1108": "Sandnes", "1122": "Gjesdal", "1133": "Hjelmeland", "1134": "Suldal", "1135": "Sauda",
    "4032": "Fyresdal", "4034": "Tokke", "4036": "Vinje", "4220": "Bygland", "4221": "Valle", "4222": "Bykle",
    "4228": "Sirdal", "4611": "Etne", "4618": "Ullensvang",
}

NOKKEL = os.environ.get("OMRADE", "jotunheimen")
O = OMRADER[NOKKEL]
NAVN = O["navn"]
BOUNDS = O["bounds"]
MAPPE = Path(__file__).resolve().parents[1] / "data" / NOKKEL


def i_kjerne(topper) -> "pd.Series":
    """True for topper som telles i områdets resultater (topper i UTM 33)."""
    if O["kjerne_kommuner"] is not None:
        return topper["kommunenr"].isin(O["kjerne_kommuner"])
    v, s, o, n = O["kjerne_boks"]
    x, y = topper.geometry.x, topper.geometry.y
    return (x >= v) & (x <= o) & (y >= s) & (y <= n)


def bbox_lonlat(margin: float = 0.02) -> tuple:
    """Rutenettet som lon/lat-rektangel (for Overture-filteret)."""
    t = Transformer.from_crs(25833, 4326, always_xy=True)
    v, s, o, n = BOUNDS
    xs, ys = t.transform([v, v, o, o, (v + o) / 2, (v + o) / 2], [s, n, s, n, s, n])
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
