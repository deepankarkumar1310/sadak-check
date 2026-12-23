"""Print a per-road table: OMMAS record next to the satellite timeline.

"Visible" pieces are 200 m pieces whose NDVI contrast is below -0.03 (the road strip is clearly less
green than the land beside it). The threshold is a first guess; it will be tuned on labelled roads.
Usage: python scripts/04_summary.py results/m1_matches.json results/m1_timelines.json > results/m1_summary.md
"""
import json
import sys

import numpy as np

VISIBLE_BELOW = -0.03


def main(matches_json, timelines_json):
    matches = json.load(open(matches_json))
    by_road = {}
    for r in json.load(open(timelines_json)):
        by_road.setdefault(r["sr"], {})[r["year"]] = r
    years = sorted({y for v in by_road.values() for y in v})

    print("## Matching\n")
    print(f'{sum(m["matched"] for m in matches)} of {len(matches)} OMMAS roads matched to a map line.\n')
    print("| # | OMMAS road | Map road | Score | Map km | OMMAS km |")
    print("|---|---|---|---|---|---|")
    for m in matches:
        print(f'| {m["sr"]} | {m["name"]} | {m.get("map_name", "unmatched")} | {m["score"]} | '
              f'{m.get("map_km", "")} | {m["sanctioned_km"]} |')

    print("\n## Share of each road's 200 m pieces visible, by dry season\n")
    print("| # | Sanctioned | Surfaced by Dec 2020 (km) | " + " | ".join(map(str, years)) + " |")
    print("|---|---|---|" + "---|" * len(years))
    for m in matches:
        if m["sr"] not in by_road:
            continue
        cells = []
        for y in years:
            r = by_road[m["sr"]].get(y)
            cells.append(f'{np.mean(np.array(r["ndvi_contrast"]) < VISIBLE_BELOW) * 100:.0f}%' if r else "–")
        print(f'| {m["sr"]} | {m["sanction_year"]} | {m["surface_km_dec2020"]} of {m["sanctioned_km"]} | ' + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(*sys.argv[1:3])
