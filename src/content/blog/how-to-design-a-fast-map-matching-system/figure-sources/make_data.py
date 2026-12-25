"""Data for the map figures of the map-matching post. Writes hero.json and niteroi.json into the current folder.

hero.json    a real GeoLife car trace in Beijing, OpenStreetMap roads around it, and snapped positions from the
             small HMM matcher below. The matcher only exists to draw the picture; it is not the system in the post.
niteroi.json a real driving route in Niteroi (OSRM demo server) with INVENTED GPS noise. Not NetMob data.

    uv run --with pyarrow --with pandas --with numpy --with networkx python make_data.py
"""
import json, math, os, time, urllib.parse, urllib.request
import numpy as np, networkx as nx, pyarrow.parquet as pq, pyarrow.compute as pc, pandas as pd

GEOLIFE = os.path.expanduser("~/Documents/repos/fastkit_mobility/archive/geolife-gap-profile/data/geolife_sorted_full.parquet")
USER, START, STEP, N = 2, "2009-03-07 12:29:28", 15.0, 48
UA = {"User-Agent": "blog-figures/1.0"}


def get(url, data=None):
    for attempt in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=150))
        except Exception as ex:
            print("retry", ex); time.sleep(15)
    raise SystemExit(f"failed: {url}")


def overpass(bbox):
    b = ",".join(f"{v:.5f}" for v in bbox)
    q = (f'[out:json][timeout:120];('
         f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service)(_link)?$"]({b});'
         f'way["natural"="water"]({b});way["leisure"="park"]({b});way["landuse"~"^(grass|forest)$"]({b});way["building"]({b});'
         f');out body geom;')
    return get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode())["elements"]


def trace():
    t = pq.read_table(GEOLIFE, filters=[("user", "=", USER)]).to_pandas().sort_values("time")
    t0 = pd.Timestamp(START)
    t = t[(t.time >= t0 - pd.Timedelta("1s")) & (t.time <= t0 + pd.Timedelta("1h"))]
    sec = (t.time - t.time.iloc[0]).dt.total_seconds().values
    idx = np.unique(np.searchsorted(sec, np.arange(0, sec[-1], STEP)))[:N]
    return t.iloc[idx][["longitude", "latitude"]].values


def match(xy, ways, sigma=20.0, beta=20.0, radius=60.0):
    """Viterbi over road segments. xy: metres. ways: list of (node_ids, points in metres, oneway)."""
    g, segs = nx.DiGraph(), []
    for ids, pts, oneway in ways:
        for a, b, p, q in zip(ids, ids[1:], pts, pts[1:]):
            L = float(np.hypot(*(q - p)))
            g.add_edge(a, b, weight=L); segs.append((a, b, p, q, L))
            if not oneway:
                g.add_edge(b, a, weight=L); segs.append((b, a, q, p, L))
    pos = {}
    for a, b, p, q, L in segs:
        pos[a], pos[b] = p, q
    P = np.array([s[2] for s in segs]); D = np.array([s[3] for s in segs]) - P
    L2 = np.maximum((D ** 2).sum(1), 1e-9)
    cands = []
    for z in xy:
        u = np.clip(((z - P) * D).sum(1) / L2, 0, 1)
        proj = P + D * u[:, None]
        d = np.hypot(*(proj - z).T)
        best = [i for i in np.argsort(d)[:60] if d[i] <= radius][:12] or [int(np.argmin(d))]
        cands.append([(int(i), proj[i], float(d[i]), float(u[i])) for i in best])

    def route(c1, c2, cutoff):
        a1, b1, _, _, L1 = segs[c1[0]]; a2, b2, _, _, Ln = segs[c2[0]]
        if c1[0] == c2[0] and c2[3] >= c1[3]:
            return (c2[3] - c1[3]) * L1, []
        try:
            length, path = nx.single_source_dijkstra(g, b1, a2, cutoff=cutoff)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None
        return (1 - c1[3]) * L1 + length + c2[3] * Ln, [pos[n] for n in path]

    score = [-0.5 * (c[2] / sigma) ** 2 for c in cands[0]]
    back = []
    for k in range(1, len(xy)):
        straight = float(np.hypot(*(xy[k] - xy[k - 1])))
        new, ptr = [], []
        for c2 in cands[k]:
            opts = []
            for j, c1 in enumerate(cands[k - 1]):
                r = route(c1, c2, straight * 3 + 400)
                opts.append((score[j] - (abs(r[0] - straight) / beta if r else 1e4), j, r[1] if r else []))
            s, j, path = max(opts, key=lambda o: o[0])
            new.append(s - 0.5 * (c2[2] / sigma) ** 2); ptr.append((j, path))
        score, _ = new, back.append(ptr)
    j = int(np.argmax(score)); chosen, paths = [j], []
    for ptr in reversed(back):
        j, path = ptr[chosen[0]]; chosen.insert(0, j); paths.insert(0, path)
    snapped = [cands[k][j][1] for k, j in enumerate(chosen)]
    legs = [[snapped[k], *paths[k], snapped[k + 1]] for k in range(len(snapped) - 1)]
    return snapped, legs, cands, chosen


def hero():
    ll = trace()
    lo0, la0 = ll.mean(0)
    kx, ky = 111320 * math.cos(math.radians(la0)), 110940
    xy = lambda lon, lat: np.array([(lon - lo0) * kx, (la0 - lat) * ky])   # metres, y down
    raw = np.array([xy(*p) for p in ll])
    pad = 0.012
    els = overpass((ll[:, 1].min() - pad, ll[:, 0].min() - pad, ll[:, 1].max() + pad, ll[:, 0].max() + pad))
    roads, areas, ways = [], {"water": [], "green": [], "building": []}, []
    for w in els:
        t = w.get("tags", {}); pts = np.array([xy(q["lon"], q["lat"]) for q in w["geometry"]])
        r = pts.round(1).tolist()
        if "highway" in t:
            h = t["highway"].replace("_link", "")
            cls = "major" if h in ("motorway", "trunk", "primary") else "mid" if h in ("secondary", "tertiary") else "minor"
            roads.append({"c": cls, "p": r})
            oneway = t.get("oneway") == "yes" or t["highway"] in ("motorway", "motorway_link")
            ways.append((w["nodes"], pts, oneway))
        elif "building" in t: areas["building"].append(r)
        elif t.get("natural") == "water": areas["water"].append(r)
        else: areas["green"].append(r)
    snapped, legs, cands, chosen = match(raw, ways)
    off = [float(np.hypot(*(a - b))) for a, b in zip(raw, snapped)]
    print(f"hero: {len(raw)} points, snap offset median {np.median(off):.1f} m, max {max(off):.1f} m")
    rnd = lambda v: np.asarray(v).round(1).tolist()
    json.dump(dict(roads=roads, areas=areas, raw=rnd(raw), snapped=rnd(snapped), legs=[rnd(l) for l in legs],
                   candidates=[[rnd(c[1]) for c in cs] for cs in cands], chosen=chosen), open("hero.json", "w"), separators=(",", ":"))


def niteroi():
    via = [(-43.12370, -22.89440), (-43.10790, -22.90560), (-43.09560, -22.91870)]   # Centro, Icarai, Sao Francisco
    co = ";".join(f"{a},{b}" for a, b in via)
    line = np.array(get(f"https://router.project-osrm.org/route/v1/driving/{co}?geometries=geojson&overview=full")["routes"][0]["geometry"]["coordinates"])
    kx, ky = 111320 * math.cos(math.radians(-22.9)), 110940
    m = line * [kx, ky]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(m, axis=0).T))]
    at = np.arange(0, d[-1], 75.0)
    pts = np.c_[np.interp(at, d, m[:, 0]), np.interp(at, d, m[:, 1])]
    rng = np.random.default_rng(7)
    noise = np.zeros_like(pts); n = np.zeros(2)
    for i in range(len(pts)):
        n = 0.45 * n + rng.normal(0, 21, 2); noise[i] = n
    for i in rng.choice(np.arange(5, len(pts) - 5), 4, replace=False):     # a few multipath jumps
        noise[i] += rng.choice([-1, 1], 2) * rng.uniform(55, 90, 2)
    gps = (pts + noise) / [kx, ky]
    length = lambda p: float(np.hypot(*np.diff(p * [kx, ky], axis=0).T).sum())
    print(f"niteroi: {len(gps)} points, road {length(line) / 1000:.2f} km, noisy trace {length(gps) / 1000:.2f} km")
    json.dump(dict(road=line.tolist(), gps=gps.round(6).tolist(), road_km=length(line) / 1000, gps_km=length(gps) / 1000), open("niteroi.json", "w"))


if __name__ == "__main__":
    hero(); niteroi()
