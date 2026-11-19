# Steg 1: leser Fotrute-sider fra Turrutebasen-WFS (GML 3.2, EPSG:25833) og skriver én GeoParquet.
# Én rad per segment (Fotrute-objekt). Et segment kan tilhøre flere ruter (flere fotruteInfo),
# derfor lagres rutenavn o.l. som tekst slått sammen med « | », og antall ruter i n_ruter.
# Kjør: uv run skript/01_les_fotruter.py <mappe med *.gml> <ut.parquet>
import glob, sys
import xml.etree.ElementTree as ET
import numpy as np, geopandas as gpd
from shapely import LineString, MultiLineString

A = '{http://skjema.geonorge.no/SOSI/produktspesifikasjon/TurOgFriluftsruter/20171210}'
G = '{http://www.opengis.net/gml/3.2}'

def tekst(el, sti):
    t = el.findtext(sti)
    return t if t not in (None, '') else None

def main(mappe, ut):
    rader, geom = [], []
    for fn in sorted(glob.glob(f'{mappe}/*.gml')):
        for _, el in ET.iterparse(fn):
            if el.tag != A + 'Fotrute':
                continue
            linjer = []
            for pl in el.iter(G + 'posList'):
                dim = int(pl.get('srsDimension', 2))
                xy = np.array(pl.text.split(), dtype=float).reshape(-1, dim)[:, :2]
                if len(xy) > 1:
                    linjer.append(LineString(xy))
            if not linjer:
                el.clear(); continue
            info = el.findall(f'{A}fotruteInfo/{A}FotruteInfo')
            def samle(felt):
                v = sorted({i.findtext(A + felt) for i in info} - {None, '', 'Ukjent'})
                return ' | '.join(v) if v else None
            rader.append(dict(
                lokalid=tekst(el, f'{A}identifikasjon/{A}Identifikasjon/{A}lokalId'),
                datafangstdato=tekst(el, A + 'datafangstdato'),
                oppdateringsdato=tekst(el, A + 'oppdateringsdato'),
                malemetode=tekst(el, f'.//{A}målemetode'),
                noyaktighet_cm=tekst(el, f'.//{A}nøyaktighet'),
                opphav=tekst(el, A + 'opphav'),
                informasjon=tekst(el, A + 'informasjon'),
                merking=tekst(el, A + 'merking'),
                rute_folger=tekst(el, A + 'ruteFølger'),
                underlagstype=tekst(el, A + 'underlagstype'),
                sesong=tekst(el, A + 'sesong'),
                n_ruter=len(info),
                rutenavn=samle('rutenavn'),
                vedlikeholdsansvarlig=samle('vedlikeholdsansvarlig'),
                gradering=samle('gradering'),
                rutetype=samle('rutetype'),
                rutebetydning=samle('rutebetydning'),
                spesialtype=samle('spesialFotrutetype'),
            ))
            geom.append(linjer[0] if len(linjer) == 1 else MultiLineString(linjer))
            el.clear()
    gdf = gpd.GeoDataFrame(rader, geometry=geom, crs='EPSG:25833')
    gdf['lengde_m'] = gdf.length.round(1)
    gdf.to_parquet(ut, compression='zstd')
    print(len(gdf), 'segmenter,', round(gdf.lengde_m.sum() / 1000), 'km')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
