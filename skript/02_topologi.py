# Steg 2: topologisjekk av fotrutenettet før ruteberegning.
# Teller noder (endepunkter), løse ender, nesten-møter (endepunkter som ligger nær hverandre uten å treffe),
# T-kryss uten node (endepunkt nær en annen linje, men ikke i et endepunkt) og sammenhengende komponenter
# ved ulike snappetoleranser. Avstander i meter (EPSG:25833).
# Kjør: uv run skript/02_topologi.py <fotrute.parquet>
import sys, json
import numpy as np, geopandas as gpd, networkx as nx
from shapely import get_point, get_num_geometries, get_geometry, line_merge, points, STRtree
from scipy.spatial import cKDTree

f = gpd.read_parquet(sys.argv[1])
g = f.geometry.values
# Endepunkter (MultiLineString finnes ikke her, men vi tar første og siste del for sikkerhets skyld)
start = get_point(g, 0); slutt = get_point(g, -1)
xy = np.vstack([np.c_[start.x, start.y] if hasattr(start,'x') else np.array([[p.x,p.y] for p in start]),
                np.array([[p.x, p.y] for p in slutt])])
n = len(f)
ut = {'segmenter': n, 'km': round(f.lengde_m.sum()/1000)}

def komponenter(tol):
    # Slår sammen endepunkter som ligger innen tol meter, bygger graf og teller komponenter
    tre = cKDTree(xy)
    if tol == 0:
        _, nid = np.unique(np.round(xy, 2), axis=0, return_inverse=True)
    else:
        par = tre.query_pairs(tol, output_type='ndarray')
        G0 = nx.Graph(); G0.add_nodes_from(range(len(xy))); G0.add_edges_from(par)
        nid = np.empty(len(xy), int)
        for k, c in enumerate(nx.connected_components(G0)):
            nid[list(c)] = k
    G = nx.Graph()
    G.add_weighted_edges_from(zip(nid[:n], nid[n:], f.lengde_m.values))
    grad = np.bincount(np.r_[nid[:n], nid[n:]])
    komp = sorted((sum(d['weight'] for _,_,d in G.subgraph(c).edges(data=True)) for c in nx.connected_components(G)), reverse=True)
    tot = sum(komp)
    return dict(noder=int(len(np.unique(nid))), lose_ender=int((grad == 1).sum()),
                komponenter=len(komp), storste_km=round(komp[0]/1000), andel_storste=round(100*komp[0]/tot,1),
                andel_10_storste=round(100*sum(komp[:10])/tot,1),
                komp_under_1km=sum(k < 1000 for k in komp))

for tol in (0, 1, 5, 20):
    ut[f'tol_{tol}m'] = komponenter(tol)
    print(tol, ut[f'tol_{tol}m'], flush=True)

# T-kryss uten node: løse ender (tol 1 m) som ligger innen 5 m fra en annen linje
_, nid = np.unique(np.round(xy, 0), axis=0, return_inverse=True)
grad = np.bincount(nid)
lose = np.where(grad[nid] == 1)[0]
pkt = points(xy[lose])
tre = STRtree(g)
i_p, i_l = tre.query(pkt, predicate='dwithin', distance=5)
seg = np.where(lose < n, lose, lose - n)
annen = i_l != seg[i_p]
ut['lose_ender_innen_5m_av_annen_linje'] = int(len(np.unique(i_p[annen])))
ut['segmenter_under_1m'] = int((f.lengde_m < 1).sum())
print(json.dumps(ut, ensure_ascii=False, indent=1, default=float))
json.dump(ut, open(sys.argv[1].replace('.parquet', '_topologi.json'), 'w'), ensure_ascii=False, indent=1, default=float)
