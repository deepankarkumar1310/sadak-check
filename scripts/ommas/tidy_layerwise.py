"""Combine the raw OMMAS Layer Wise exports into one tidy table (one row per road per month).

Drops the report's repeated district-total columns and names the columns plainly.
Usage: python scripts/ommas/tidy_layerwise.py "data/ommas/raw/layerwise_s5_d62_*.csv" --out data/ommas/begusarai_layerwise_dec2017_2025.csv
"""
import argparse
import csv
import glob
import io
import re
from pathlib import Path

KEEP = {  # OMMAS export column -> our name
    "MAST_STATE_NAME1": "state", "MAST_DISTRICT_NAME": "district", "MAST_BLOCK_NAME": "block",
    "Road_Name1": "road_name", "SANCTIONED_YEAR": "sanction_year", "SANCTIONED_LENGTH": "sanctioned_km",
    "PREPARATORY_WORK": "preparatory_km", "EARTHWORK_SUBGRADE": "earthwork_km", "SUBBASE_PREPRATION": "subbase_km",
    "BASE_COURSE": "base_km", "SURFACE_COURSE": "surface_km", "MISCELANEOUS": "misc_km",
    "EXEC_ISCOMPLETED1": "status_now", "IMS_IS_STAGED": "complete_or_staged",
    "EXEC_COMPLETED": "completed_km", "BALANCE_LENGTH": "balance_km",
}


def rows(path):
    year, month = map(int, re.search(r"_(\d{4})_(\d{2})\.csv$", path).groups())
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("MAST_STATE_NAME1,"))
    for r in csv.DictReader(io.StringIO("\n".join(lines[start:]))):
        if r.get("Road_Name1"):
            yield dict(report_year=year, report_month=month, **{new: r[old].strip() for old, new in KEEP.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    paths = sorted(p for f in a.files for p in glob.glob(f))
    out = [r for p in paths for r in rows(p)]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} road-month rows from {len(paths)} files -> {a.out}")
    print("distinct roads:", len({r["road_name"] for r in out}))


if __name__ == "__main__":
    main()
