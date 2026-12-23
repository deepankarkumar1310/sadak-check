"""Download one district's road lines from the PMGSY GeoSadak road network (open mirror on bharatlas).

Reads only the needed rows of the national Parquet file over HTTP, so nothing large is downloaded.
Usage: python scripts/01_fetch_roads.py --state 5 --district 62 --out data/roads/begusarai.csv
"""
import argparse
from pathlib import Path

import duckdb

SOURCE = "https://data.bharatlas.com/transport/pmgsy-roads/pmgsy_roads.parquet"

ap = argparse.ArgumentParser()
ap.add_argument("--state", type=int, required=True, help="STATE_ID in the road data (Bihar = 5)")
ap.add_argument("--district", type=int, required=True, help="DISTRICT_I in the road data (Begusarai = 62)")
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()

a.out.parent.mkdir(parents=True, exist_ok=True)
con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;")
con.execute(
    f"""COPY (SELECT ER_ID, BLOCK_ID, DRRP_ROAD_, RoadCatego, RoadName, RoadOwner, ST_AsText(geometry) AS wkt
              FROM '{SOURCE}' WHERE STATE_ID = {a.state} AND DISTRICT_I = {a.district})
        TO '{a.out}' (HEADER)"""
)
n, roads = con.execute(f"SELECT count(*), count(DISTINCT ER_ID) FROM '{a.out}'").fetchone()
print(f"{n} segments, {roads} roads -> {a.out}")
