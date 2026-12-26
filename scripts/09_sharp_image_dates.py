"""Milestone 3, step 1: which sharp (about 0.3-1 m) images exist for each road, and when were they taken?

Esri's World Imagery Wayback keeps every past version of its satellite basemap since 2014. This script
reads only the archive's index: which version of the image tile at a road point is distinct, and that
version's capture date, satellite and resolution from Esri's metadata service. It does not download
or analyse the images themselves; people look at them in Esri's Wayback app (see 10_check_page.py).

Capture dates are looked up at the middle of each road; the page also offers points a quarter and three
quarters along it to look at. Only roads with work recorded in OMMAS, plus roads already finished by
early 2017 (as a check that finished roads look finished), are included.

Usage: python scripts/09_sharp_image_dates.py results/m2_matches.json data/ommas/begusarai_layer_events.csv \
         results/m3_sharp_dates.json
"""
import csv
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request
from collections import defaultdict

from shapely import wkt

CONFIG = "https://s3-us-west-2.amazonaws.com/config.maptiles.arcgis.com/waybackconfig.json"
TILEMAP = "https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tilemap/{r}/{z}/{y}/{x}"
ZOOM = 17
PAUSE_S = 0.2
UA = {"User-Agent": "sadak-check research script (reads archive index only)"}


def get_json(url, timeout=30, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return json.load(urllib.request.urlopen(req, timeout=timeout))
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def tile(lon, lat, z=ZOOM):
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def versions_at(lon, lat, releases):
    """Walk back from the newest release; the tilemap 'select' field names the release a tile came from."""
    order = [r for r, _ in releases]  # newest first
    x, y = tile(lon, lat)
    found, i = [], 0
    while i < len(order):
        d = get_json(TILEMAP.format(r=order[i], z=ZOOM, y=y, x=x))
        time.sleep(PAUSE_S)
        if not d.get("data", [0])[0]:
            break
        sel = str(d["select"][0]) if d.get("select") else order[i]
        if sel not in found:
            found.append(sel)
        i = order.index(sel) + 1 if sel in order else i + 1
    return found


def capture(lon, lat, meta_url):
    q = dict(geometry=f"{lon},{lat}", geometryType="esriGeometryPoint", sr=4326, layers="all:3,4,5,6,7",
             tolerance=0, mapExtent=f"{lon - 0.01},{lat - 0.01},{lon + 0.01},{lat + 0.01}",
             imageDisplay="400,400,96", returnGeometry="false", f="json")
    try:
        d = get_json(meta_url + "/identify?" + urllib.parse.urlencode(q), timeout=25, tries=2)
    except Exception:
        return None
    for r in d.get("results", []):  # finest layer first
        a = r["attributes"]
        date = a.get("SRC_DATE")
        if date and date not in ("Null", ""):
            return dict(date=f"{date[:4]}-{date[4:6]}-{date[6:8]}", sensor=a.get("SRC_DESC"),
                        res_m=float(a["SRC_RES"]) if a.get("SRC_RES") not in (None, "Null", "") else None,
                        product=a.get("NICE_NAME"))
    return None


def recorded_work(events):
    """('surface' | 'completed', first month it rose, month it reached 90%), 'done-before-2017' or None."""
    e = sorted(events, key=lambda r: r["ym"])
    km = float(e[0]["sanctioned_km"])
    for col in ("surface_km", "completed_km"):
        v = [float(r[col]) for r in e]
        if max(v) - v[0] >= 0.3 * km:
            v0, vf = v[0], max(v)
            start = next(r["ym"] for r, x in zip(e, v) if x > v0 + 0.05)
            end = next(r["ym"] for r, x in zip(e, v) if x >= v0 + 0.9 * (vf - v0))
            return dict(layer=col.split("_")[0], first_rise=start, reached_90pct=end, km_before=v0, km_after=vf)
    if e[0]["ym"] <= "2017-02" and float(e[0]["surface_km"]) >= 0.9 * km:
        return dict(layer="surface", done_by=e[0]["ym"], km_before=float(e[0]["surface_km"]), km_after=float(e[0]["surface_km"]))
    return None


def road_dates(r, releases, cfg, rel_date):
    g = wkt.loads(r["wkt"])
    pts = [dict(at=f, lon=round(g.interpolate(f, normalized=True).x, 6), lat=round(g.interpolate(f, normalized=True).y, 6))
           for f in (0.25, 0.5, 0.75)]
    mid = pts[1]
    vs = versions_at(mid["lon"], mid["lat"], releases)  # newest first
    got = {}

    def meta(i):
        if i not in got:
            got[i] = capture(mid["lon"], mid["lat"], cfg[vs[i]]["metadataLayerUrl"])
            time.sleep(PAUSE_S)
        return got[i]

    def fill(lo, hi):
        """Capture dates only go back in time from newer to older versions, so if both ends show the
        same capture, every version between them does too."""
        a, b = meta(lo), meta(hi)
        if hi - lo <= 1 or (a and b and a["date"] == b["date"]):
            return
        m = (lo + hi) // 2
        fill(lo, m)
        fill(m, hi)

    if vs:
        fill(0, len(vs) - 1)
    caps = {}
    for i in sorted(got):
        c = got[i]
        key = (c or {}).get("date", "unknown-" + vs[i])
        if key not in caps:  # newest release showing this capture
            caps[key] = dict(release=vs[i], release_date=rel_date[vs[i]], **(c or {}))
    return pts, sorted(caps.values(), key=lambda c: c.get("date", "0"))


def main(matches_json, events_csv, out_json):
    cfg = get_json(CONFIG)
    releases = sorted(((k, v) for k, v in cfg.items()), key=lambda kv: kv[1]["itemTitle"], reverse=True)
    rel_date = {k: v["itemTitle"][-11:-1] for k, v in releases}
    ev = defaultdict(list)
    for r in csv.DictReader(open(events_csv, encoding="utf-8")):
        ev[r["road_name"]].append(r)
    roads = []
    for r in json.load(open(matches_json)):
        if r["matched"]:
            w = recorded_work(ev[r["road_name"]])
            if w:
                roads.append((r, w))
    out = [None] * len(roads)

    def job(i):
        r, w = roads[i]
        pts, caps = road_dates(r, releases, cfg, rel_date)
        out[i] = dict(road_name=r["road_name"], block=r["block"], sanctioned_km=r["sanctioned_km"],
                      sanction_year=r["sanction_year"], work=w, points=pts, captures=caps)
        return i

    done = []

    def run(i):
        job(i)
        done.append(i)
        o = out[i]
        print(f"{len(done)}/{len(roads)} {o['road_name'][:45]:45} " + ", ".join(c.get("date", "?") for c in o["captures"]), flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(run, range(len(roads))))
    json.dump(out, open(out_json, "w"), indent=1)
    print(f"-> {out_json}")

if __name__ == "__main__":
    main(*sys.argv[1:4])
