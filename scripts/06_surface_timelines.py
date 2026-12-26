"""Satellite profiles across every matched road, twice a year, 2017-2025.

For each road and season (dry: Feb-Apr; post-monsoon: Oct 20-Dec 31) this builds a cloud-masked
median of up to 6 clear Sentinel-2 L2A scenes, cuts the road into 200 m pieces and records, for each
piece, the mean value of 6 bands at 15 offsets across the road (-50 m ... +50 m). Saving the whole
cross-profile lets later steps try different "surfacing" measures without downloading again.

Output: an .npz file with
  values  float32 [n, 15 offsets, 6 bands]   reflectance x 10000 (NaN where cloudy / no data)
  road    int     [n]  index into the matches list (matched roads only, in file order)
  season  int     [n]  index into SEASONS
  piece   int     [n]  piece number along the road
plus OFFSETS, BANDS, SEASONS and the road names.

Usage: python scripts/06_surface_timelines.py results/m2_matches.json results/m2_profiles.npz
"""
import concurrent.futures as cf
import json
import sys
import threading

import numpy as np
import pystac_client
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import from_bounds
from shapely import wkt

STAC = "https://earth-search.aws.element84.com/v1"
BANDS = ["blue", "green", "red", "nir", "swir16", "swir22"]
TWENTY_M = {"swir16", "swir22", "scl"}
BAD_SCL = {0, 1, 3, 8, 9, 10, 11}  # no data, saturated, cloud shadow, clouds, cirrus, snow
OFFSETS = np.array([-50, -40, -30, -20, -15, -10, -5, 0, 5, 10, 15, 20, 30, 40, 50], float)
SEASONS = [(y, s) for y in range(2017, 2026) for s in ("dry", "post")]
WINDOWS = {"dry": ("02-01", "04-30"), "post": ("10-20", "12-31")}
PIECE_M, STEP_M, MAX_SCENES, MAX_CLOUD = 200, 10, 6, 20
GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", VSI_CACHE="TRUE")

catalog = pystac_client.Client.open(STAC)
_search_cache, _lock = {}, threading.Lock()


def crs_of(item):
    return item.properties.get("proj:code") or f"EPSG:{item.properties['proj:epsg']}"


def season_items(season, area_bbox):
    with _lock:
        if season not in _search_cache:
            y, s = season
            a, b = WINDOWS[s]
            _search_cache[season] = list(catalog.search(
                collections=["sentinel-2-l2a"], bbox=area_bbox, datetime=f"{y}-{a}/{y}-{b}",
                query={"eo:cloud_cover": {"lt": MAX_CLOUD}}, max_items=500).items())
        return _search_cache[season]


def pick_scenes(items, bbox):
    cover = [i for i in items if i.bbox[0] <= bbox[0] and i.bbox[1] <= bbox[1]
             and i.bbox[2] >= bbox[2] and i.bbox[3] >= bbox[3]]
    cover.sort(key=lambda i: i.properties["eo:cloud_cover"])
    return [i for i in cover if crs_of(i) == crs_of(cover[0])][:MAX_SCENES] if cover else []


def read(item, band, bounds):
    with rasterio.open(item.assets[band].href) as src:
        win = from_bounds(*bounds, src.transform)
        arr = src.read(1, window=win, boundless=True, fill_value=0)
        tr = src.window_transform(win)
    if band in TWENTY_M:
        arr = np.repeat(np.repeat(arr, 2, 0), 2, 1)
        tr = tr * tr.scale(0.5, 0.5)
    return arr, tr


def composite(items, bounds):
    stacks, transform = {b: [] for b in BANDS}, None
    for it in items:
        scl, _ = read(it, "scl", bounds)
        bad = np.isin(scl, list(BAD_SCL))
        for b in BANDS:
            a, t = read(it, b, bounds)
            if b == "red":
                transform = t
            h, w = min(a.shape[0], bad.shape[0]), min(a.shape[1], bad.shape[1])
            a = a[:h, :w].astype("float32")
            a[bad[:h, :w] | (a <= 0)] = np.nan
            stacks[b].append(a)
    h = min(a.shape[0] for v in stacks.values() for a in v)
    w = min(a.shape[1] for v in stacks.values() for a in v)
    with np.errstate(all="ignore"):
        img = np.stack([np.nanmedian(np.stack([a[:h, :w] for a in stacks[b]]), 0) for b in BANDS], -1)
    return img, transform


def profiles(line, img, transform):
    inv = ~transform
    out = []
    for ln in (line.geoms if line.geom_type == "MultiLineString" else [line]):
        length = ln.length
        for start in np.arange(0, length, PIECE_M):
            acc = []
            for d in np.arange(start + 5, min(start + PIECE_M, length) - 5, STEP_M):
                p, q = ln.interpolate(d), ln.interpolate(min(d + 5, length))
                v = np.array([q.x - p.x, q.y - p.y])
                n = np.linalg.norm(v)
                if n == 0:
                    continue
                nx, ny = -v[1] / n, v[0] / n
                xs, ys = p.x + nx * OFFSETS, p.y + ny * OFFSETS
                cols, rows = inv * (xs, ys)
                rows, cols = np.floor(rows).astype(int), np.floor(cols).astype(int)
                ok = (rows >= 0) & (rows < img.shape[0]) & (cols >= 0) & (cols < img.shape[1])
                prof = np.full((len(OFFSETS), len(BANDS)), np.nan, "float32")
                prof[ok] = img[rows[ok], cols[ok]]
                acc.append(prof)
            if len(acc) >= 5:
                with np.errstate(all="ignore"):
                    out.append(np.nanmean(np.stack(acc), 0))
    return out


def road_season(ri, road, si, area_bbox):
    geom = wkt.loads(road["wkt"])
    x0, y0, x1, y1 = geom.bounds
    bbox = [x0 - 0.002, y0 - 0.002, x1 + 0.002, y1 + 0.002]
    items = pick_scenes(season_items(SEASONS[si], area_bbox), bbox)
    if not items:
        return ri, si, [], 0
    tf = Transformer.from_crs("EPSG:4326", crs_of(items[0]), always_xy=True)
    line = shapely.transform(geom, lambda xy: np.column_stack(tf.transform(xy[:, 0], xy[:, 1])))
    bx0, by0 = tf.transform(bbox[0], bbox[1])
    bx1, by1 = tf.transform(bbox[2], bbox[3])
    with rasterio.Env(**GDAL_ENV):
        img, transform = composite(items, (bx0, by0, bx1, by1))
    return ri, si, profiles(line, img, transform), len(items)


def main(matches_json, out_npz):
    roads = [r for r in json.load(open(matches_json)) if r["matched"]]
    bounds = np.array([wkt.loads(r["wkt"]).bounds for r in roads])
    area = [bounds[:, 0].min() - 0.01, bounds[:, 1].min() - 0.01, bounds[:, 2].max() + 0.01, bounds[:, 3].max() + 0.01]
    jobs = [(ri, r, si) for si in range(len(SEASONS)) for ri, r in enumerate(roads)]
    vals, road_i, season_i, piece_i, scenes_used = [], [], [], [], {}
    done = 0
    with cf.ThreadPoolExecutor(16) as ex:
        futs = [ex.submit(road_season, ri, r, si, area) for ri, r, si in jobs]
        for f in cf.as_completed(futs):
            try:
                ri, si, profs, n = f.result()
            except Exception as e:
                print("job failed:", repr(e)[:200], flush=True)
                continue
            scenes_used[(ri, si)] = n
            for pi, p in enumerate(profs):
                vals.append(p); road_i.append(ri); season_i.append(si); piece_i.append(pi)
            done += 1
            if done % 25 == 0:
                print(f"{done}/{len(jobs)} road-seasons done", flush=True)
    np.savez_compressed(out_npz, values=np.stack(vals).astype("float32"), road=np.array(road_i),
                        season=np.array(season_i), piece=np.array(piece_i), offsets=OFFSETS,
                        bands=np.array(BANDS), seasons=np.array([f"{y}-{s}" for y, s in SEASONS]),
                        road_names=np.array([r["road_name"] for r in roads]),
                        scenes=np.array([[scenes_used.get((ri, si), 0) for si in range(len(SEASONS))]
                                         for ri in range(len(roads))]))
    print(f"saved {len(vals)} piece-profiles for {len(roads)} roads x {len(SEASONS)} seasons -> {out_npz}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
