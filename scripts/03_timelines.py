"""Yearly satellite timeline for each matched road.

For every dry season (February to April) from 2017 to 2025, this takes the clearest Sentinel-2 L2A
scenes (up to 6, under 10% cloud), makes a median image, cuts each road into 200 m pieces and, for
each piece, compares the road line with the land 50 m to each side:

    contrast = value on the road - mean(value 50 m left, value 50 m right)

for NDVI (greenness) and SWIR-1 (bright for bare soil). A road strip is usually less green than the
fields around it, so a clearly negative NDVI contrast means the road is visible.

Images come from the free Earth Search archive (AWS open data); no account is needed.
Usage: python scripts/03_timelines.py results/m1_matches.json results/m1_timelines.json
"""
import concurrent.futures as cf
import json
import sys

import numpy as np
import pystac_client
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import from_bounds
from shapely import wkt

STAC = "https://earth-search.aws.element84.com/v1"
YEARS = range(2017, 2026)  # the L2A archive has no dry-season scenes here before 2017
PIECE_M, SIDE_M, STEP_M = 200, 50, 10
MAX_SCENES, MAX_CLOUD = 6, 10

catalog = pystac_client.Client.open(STAC)


def crs_of(item):
    return item.properties.get("proj:code") or f"EPSG:{item.properties['proj:epsg']}"


def scenes(bbox, year):
    found = catalog.search(collections=["sentinel-2-l2a"], bbox=bbox, datetime=f"{year}-02-01/{year}-04-30",
                           query={"eo:cloud_cover": {"lt": MAX_CLOUD}}, max_items=100).items()
    covering = [i for i in found if i.bbox[0] <= bbox[0] and i.bbox[1] <= bbox[1]
                and i.bbox[2] >= bbox[2] and i.bbox[3] >= bbox[3]]
    covering.sort(key=lambda i: i.properties["eo:cloud_cover"])
    return [i for i in covering if crs_of(i) == crs_of(covering[0])][:MAX_SCENES] if covering else []


def read(item, band, bounds):
    with rasterio.open(item.assets[band].href) as src:
        win = from_bounds(*bounds, src.transform)
        arr = src.read(1, window=win, boundless=True, fill_value=0).astype("float32")
        tr = src.window_transform(win)
    if band == "swir16":  # 20 m band: repeat onto the 10 m grid
        arr = np.repeat(np.repeat(arr, 2, 0), 2, 1)
        tr = tr * tr.scale(0.5, 0.5)
    arr[arr <= 0] = np.nan  # 0 = no data
    return arr, tr


def median_image(items, bounds):
    out, transform = {}, None
    for band in ("red", "nir", "swir16"):
        arrs = []
        for it in items:
            a, t = read(it, band, bounds)
            arrs.append(a)
            if band == "red":
                transform = t
        h, w = min(a.shape[0] for a in arrs), min(a.shape[1] for a in arrs)
        out[band] = np.nanmedian(np.stack([a[:h, :w] for a in arrs]), 0)
    h = min(v.shape[0] for v in out.values())
    w = min(v.shape[1] for v in out.values())
    red, nir, swir = (out[k][:h, :w] for k in ("red", "nir", "swir16"))
    return (nir - red) / (nir + red + 1e-6), swir, transform


def piece_contrasts(line, ndvi, swir, transform):
    inv = ~transform

    def at(arr, x, y):
        c, r = inv * (x, y)
        r, c = int(r), int(c)
        return arr[r, c] if 0 <= r < arr.shape[0] and 0 <= c < arr.shape[1] else np.nan

    pieces = []
    for ln in (line.geoms if line.geom_type == "MultiLineString" else [line]):
        length = ln.length
        for start in np.arange(0, length, PIECE_M):
            dn, ds = [], []
            for d in np.arange(start + 5, min(start + PIECE_M, length) - 5, STEP_M):
                p, q = ln.interpolate(d), ln.interpolate(min(d + 5, length))
                v = np.array([q.x - p.x, q.y - p.y])
                n = np.linalg.norm(v)
                if n == 0:
                    continue
                nx, ny = -v[1] / n, v[0] / n
                for arr, acc in ((ndvi, dn), (swir, ds)):
                    sides = (at(arr, p.x + nx * SIDE_M, p.y + ny * SIDE_M) + at(arr, p.x - nx * SIDE_M, p.y - ny * SIDE_M)) / 2
                    acc.append(at(arr, p.x, p.y) - sides)
            if len(dn) >= 5:
                pieces.append((float(np.nanmean(dn)), float(np.nanmean(ds))))
    return pieces


def road_year(road, year):
    geom = wkt.loads(road["wkt"])
    x0, y0, x1, y1 = geom.bounds
    bbox = [x0 - 0.002, y0 - 0.002, x1 + 0.002, y1 + 0.002]
    items = scenes(bbox, year)
    if not items:
        return None
    tf = Transformer.from_crs("EPSG:4326", crs_of(items[0]), always_xy=True)
    line = shapely.transform(geom, lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1])))
    bx0, by0 = tf.transform(bbox[0], bbox[1])
    bx1, by1 = tf.transform(bbox[2], bbox[3])
    ndvi, swir, transform = median_image(items, (bx0, by0, bx1, by1))
    pieces = piece_contrasts(line, ndvi, swir, transform)
    return dict(sr=road["sr"], year=year, scenes=[i.id for i in items],
                ndvi_contrast=[p[0] for p in pieces], swir_contrast=[p[1] for p in pieces])


def main(matches_json, out_json):
    roads = [r for r in json.load(open(matches_json)) if r["matched"]]
    jobs = [(r, y) for r in roads for y in YEARS]
    results = []
    with cf.ThreadPoolExecutor(8) as ex:
        for res in ex.map(lambda job: road_year(*job), jobs):
            if res:
                results.append(res)
                print(res["sr"], res["year"], len(res["scenes"]), "scenes", len(res["ndvi_contrast"]), "pieces", flush=True)
    json.dump(results, open(out_json, "w"))
    print(f"{len(results)} road-years -> {out_json}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
