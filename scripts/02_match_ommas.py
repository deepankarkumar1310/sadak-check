"""Match OMMAS road records to road lines by name.

OMMAS names and map names differ in spelling ("BAKHARI-BALLIA" vs "BAKHRI BALIA"), so names are
compared as letters only, and a matching tag such as "(VR10)" or "(TRACK20)" raises the score.
Matches below --min-score are reported as unmatched instead of guessed.
Usage: python scripts/02_match_ommas.py data/ommas/begusarai_layerwise_dec2020.csv data/roads/begusarai.csv results/m1_matches.json
"""
import csv
import difflib
import json
import re
import sys

from pyproj import Geod
from shapely import wkt
from shapely.ops import linemerge, unary_union

MIN_SCORE = 0.8
csv.field_size_limit(10**9)
geod = Geod(ellps="WGS84")


def compact(name):
    s = name.upper()
    s = re.sub(r"\bMRL\d+\s*-\s*", "", s).replace("TO1", "T01")
    s = re.sub(r"^\s*L\d+\s*-\s*", "", s)
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"\b(ROAD|RD|TO|VIA|THE)\b", " ", s)
    s = s.replace("BAKHARI", "BAKHRI").replace("BALLIA", "BALIA")
    return re.sub(r"[^A-Z0-9]", "", s)


def tag(name):
    m = re.search(r"\((VR|TRACK|ODR|MDR)\s*(\d+)\)", name.upper())
    return m.group(1) + m.group(2) if m else None


def score(a, b):
    r = difflib.SequenceMatcher(None, compact(a), compact(b)).ratio()
    ta, tb = tag(a), tag(b)
    if ta and tb:
        r += 0.15 if ta == tb else -0.15
    return r


def main(ommas_csv, roads_csv, out_json):
    roads = list(csv.DictReader(open(roads_csv)))
    out = []
    for rec in csv.DictReader(open(ommas_csv)):
        s, best = max(((score(rec["name"], r["RoadName"]), r) for r in roads), key=lambda t: t[0])
        row = dict(rec, score=round(s, 2), matched=s >= MIN_SCORE)
        if row["matched"]:
            parts = unary_union([wkt.loads(r["wkt"]) for r in roads if r["ER_ID"] == best["ER_ID"]])
            line = linemerge(parts) if parts.geom_type == "MultiLineString" else parts
            row.update(map_name=best["RoadName"], map_code=best["DRRP_ROAD_"], er_id=best["ER_ID"],
                       map_km=round(abs(geod.geometry_length(line)) / 1000, 2), wkt=line.wkt)
        out.append(row)
        shown = row.get("map_name", "UNMATCHED")
        print(f'{rec["sr"]:>2}  {s:.2f}  {rec["name"][:44]:44} -> {shown[:44]:44} '
              f'{row.get("map_km", ""):>6} km (OMMAS {rec["sanctioned_km"]})')
    json.dump(out, open(out_json, "w"), indent=1)
    print(f'{sum(r["matched"] for r in out)} of {len(out)} matched -> {out_json}')


if __name__ == "__main__":
    main(*sys.argv[1:4])
