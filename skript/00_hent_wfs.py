# Steg 0: henter et lag fra Turrutebasen-WFS (wfs.geonorge.no, turOgFriluftsruter) i parallell, 5000 per side, EPSG:25833.
# Kjør: uv run skript/00_hent_wfs.py <mappe>   (lagnavn er app:Fotrute; endre i URL-en for RuteInfoPunkt)
import os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
mappe=sys.argv[1]
U="https://wfs.geonorge.no/skwms1/wfs.turogfriluftsruter?service=WFS&version=2.0.0&request=GetFeature&typeNames=app:Fotrute&srsName=urn:ogc:def:crs:EPSG::25833&count=5000&startIndex=%d"
def hent(i):
    fn=f"{mappe}/{i:07d}.gml"
    if os.path.exists(fn): return i,"fantes"
    for f in range(5):
        try:
            d=urllib.request.urlopen(U%i,timeout=900).read()
            open(fn+".tmp","wb").write(d); os.replace(fn+".tmp",fn)
            return i,d.count(b"<wfs:member>")
        except Exception as e:
            print("feil",i,e,flush=True); time.sleep(15*(f+1))
    return i,"GA OPP"
with ThreadPoolExecutor(6) as ex:
    for i,n in ex.map(hent, range(0,140000,5000)): print(i,n,flush=True)
print("FERDIG",flush=True)
