"""Match every road in the tidy OMMAS table to a GeoSadak road line.

Three clues, strongest first:
  1. Block: OMMAS block codes are the same as BLOCK_ID in the road lines, so only roads in the same
     block are candidates.
  2. Road code: OMMAS names often start with a link code such as "L030", and the same road carries
     DRRP code "RR(VR)L030" in that block.
  3. Name: letters-only similarity, plus a bonus when tags like "(VR10)" or "(TRACK20)" agree.
A match must also have a plausible length (map length between 0.4x and 2.5x the sanctioned length).
Anything below the bar is left unmatched rather than guessed.

Usage: python scripts/05_match_roads.py data/ommas/begusarai_layerwise_dec2017_2025.csv \
         data/ommas/begusarai_blocks.csv data/roads/begusarai.csv results/m2_matches.json
"""
import csv
import difflib
import json
import re
import sys
from collections import defaultdict

from pyproj import Geod
from shapely import wkt
from shapely.ops import linemerge, unary_union

csv.field_size_limit(10**9)
geod = Geod(ellps="WGS84")
MIN_NAME = 0.55          # name similarity needed when the road code agrees
MIN_NAME_NO_CODE = 0.80  # ... and when it does not
LEN_OK = (0.4, 2.5)


def compact(name):
    s = name.upper()
    s = re.sub(r"\bMRL\d+\s*-\s*", "", s).replace("TO1", "T01")
    s = re.sub(r"^\s*L\d+\s*-\s*", "", s)
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"\b(ROAD|RD|TO|VIA|THE|SE)\b", " ", s)
    s = s.replace("BAKHARI", "BAKHRI").replace("BALLIA", "BALIA")
    return re.sub(r"[^A-Z0-9]", "", s)


def tag(name):
    m = re.search(r"\((VR|TRACK|ODR|MDR)\s*(\d+)\)", name.upper())
    return m.group(1) + m.group(2) if m else None


def link_code(ommas_name):
    m = re.match(r"\s*(L\d{3})\b", ommas_name.upper())
    return m.group(1) if m else None


def name_score(a, b):
    r = difflib.SequenceMatcher(None, compact(a), compact(b)).ratio()
    ta, tb = tag(a), tag(b)
    if ta and tb:
        r += 0.15 if ta == tb else -0.15
    return r


def main(ommas_csv, blocks_csv, roads_csv, out_json):
    block_code = {r["block"].strip().lower(): r["block_code"] for r in csv.DictReader(open(blocks_csv))}
    lines = defaultdict(list)  # ER_ID -> segments
    for r in csv.DictReader(open(roads_csv)):
        lines[r["ER_ID"]].append(r)
    by_block = defaultdict(list)
    for er_id, segs in lines.items():
        geom = unary_union([wkt.loads(s["wkt"]) for s in segs])
        geom = linemerge(geom) if geom.geom_type == "MultiLineString" else geom
        by_block[segs[0]["BLOCK_ID"]].append(dict(er_id=er_id, name=segs[0]["RoadName"], code=segs[0]["DRRP_ROAD_"],
                                                  km=abs(geod.geometry_length(geom)) / 1000, wkt=geom.wkt))

    roads = {}
    for r in csv.DictReader(open(ommas_csv)):
        roads.setdefault((r["block"], r["road_name"]), r)

    out = []
    for (block, name), r in sorted(roads.items()):
        bcode = block_code.get(block.strip().lower())
        km = float(r["sanctioned_km"])
        code = link_code(name)
        best = None
        for c in by_block.get(bcode, []):
            s = name_score(name, c["name"])
            code_hit = bool(code) and c["code"].upper().endswith(code)
            len_ok = LEN_OK[0] <= c["km"] / km <= LEN_OK[1] if km else False
            ok = len_ok and (s >= MIN_NAME if code_hit else s >= MIN_NAME_NO_CODE)
            rank = (ok, code_hit, s)
            if best is None or rank > best[0]:
                best = (rank, c, s, code_hit, len_ok)
        row = dict(block=block, block_code=bcode, road_name=name, sanction_year=r["sanction_year"],
                   sanctioned_km=km, matched=False)
        if best:
            (ok, code_hit, s), c, s, code_hit, len_ok = best
            row.update(candidate=c["name"], candidate_code=c["code"], candidate_km=round(c["km"], 2),
                       name_score=round(s, 2), code_hit=code_hit, length_ok=len_ok, matched=ok)
            if ok:
                row.update(er_id=c["er_id"], wkt=c["wkt"])
        out.append(row)
        flag = "OK " if row["matched"] else "-- "
        print(f'{flag}{block[:14]:14} {name[:46]:46} -> {row.get("candidate", "")[:40]:40} '
              f'{row.get("candidate_km", "")!s:>5}/{km:<6} s={row.get("name_score", "")} code={row.get("code_hit", "")}')
    json.dump(out, open(out_json, "w"), indent=1)
    n = sum(r["matched"] for r in out)
    print(f"\n{n} of {len(out)} roads matched -> {out_json}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
