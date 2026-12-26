"""Turn the monthly tidy OMMAS table into a short "events" table: one row each time a road first
appears in the report, any of its layer lengths changes, or it last appears.

Between events nothing changed, so this keeps all the layer history in far fewer rows.
Usage: python scripts/ommas/layer_events.py data/ommas/begusarai_layerwise_monthly.csv --out data/ommas/begusarai_layer_events.csv
"""
import argparse
import csv
from collections import defaultdict

LAYERS = ["preparatory_km", "earthwork_km", "subbase_km", "base_km", "surface_km", "misc_km", "completed_km"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("monthly_csv")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    by_road = defaultdict(list)
    for r in csv.DictReader(open(a.monthly_csv, encoding="utf-8")):
        r["ym"] = f'{int(r["report_year"]):04d}-{int(r["report_month"]):02d}'
        by_road[(r["block"], r["road_name"])].append(r)
    out = []
    for (block, name), rows in sorted(by_road.items()):
        rows.sort(key=lambda r: r["ym"])
        prev = None
        for i, r in enumerate(rows):
            vals = [r[k] for k in LAYERS]
            first, last = i == 0, i == len(rows) - 1
            if first or last or vals != prev:
                out.append(dict(block=block, road_name=name, sanction_year=r["sanction_year"],
                                sanctioned_km=r["sanctioned_km"], ym=r["ym"],
                                event="first" if first else ("last" if last and vals == prev else "change"),
                                **{k: r[k] for k in LAYERS}, status_now=r["status_now"]))
            prev = vals
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} events for {len(by_road)} roads -> {a.out}")


if __name__ == "__main__":
    main()
