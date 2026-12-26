"""Milestone 2 test: when OMMAS records say a road was surfaced, do the satellite images change then?

Inputs
  - the OMMAS events table (scripts/ommas/layer_events.py), which gives month-by-month layer lengths;
  - one or more profile files from 06_surface_timelines.py.

What it measures
  For every 200 m piece and season it takes the road strip (the pixels within 5 m of the mapped line)
  minus the sides (30-50 m away), then the median over the road's pieces. The same number for all roads
  in that season is subtracted, so weather, crops and sensor changes common to the whole district
  cancel. Several measures are tried: red, SWIR, overall brightness and a bare-soil index
  (SWIR16 - blue) / (SWIR16 + blue). Earth and gravel are bright in SWIR; bitumen is dark and flat.

When was the work done (from the records)
  The month a road's surface layer length first rose, to the month it reached 90% of its final value.
  Roads whose surface layer stays at 0 but whose completed length rises (most PMGSY-III upgrades,
  "MRL" roads) use the completed length instead. Roads with no rise of at least 30% of the sanctioned
  length inside 2017-2025 are "no recorded work" roads.

The test
  Per road: the change from the seasons before the work to the seasons after it (dry with dry,
  post-monsoon with post-monsoon), divided by how much that road normally varies from year to year (z).
  The same z is computed at made-up dates for the "no recorded work" roads, and at made-up dates at
  least two years away from the real one for the other roads. If z at the real dates is no more often
  "darker" than at made-up dates, the images cannot confirm the records for these roads.

Usage: python scripts/07_records_vs_images.py data/ommas/begusarai_layer_events.csv results/m2_matches.json \
         results/m2_records_vs_images.json results/m2_profiles.npz [more profile files]
"""
import csv
import json
import sys
from collections import defaultdict

import numpy as np

CORE_M, SIDE_M = 5, 30
MIN_RISE = 0.3      # of sanctioned length
Z_CHANGE = 2.0
GAP_MONTHS = 24     # made-up dates are at least this far from the real one

MEASURES = {
    "soil index": lambda x: (x[..., 4] - x[..., 0]) / (x[..., 4] + x[..., 0] + 1e-6),
    "swir16": lambda x: x[..., 4],
    "swir22": lambda x: x[..., 5],
    "red": lambda x: x[..., 2],
    "brightness": lambda x: x[..., [0, 1, 2, 4, 5]].mean(-1),
}


def load_profiles(files):
    V, road, season, names = [], [], [], []
    for f in files:
        d = np.load(f)
        V.append(d["values"] / 10000)
        road.append(d["road"] + len(names))
        season.append(d["season"])
        names += [str(n) for n in d["road_names"]]
        offsets, seasons = d["offsets"], [str(s) for s in d["seasons"]]
    return np.concatenate(V), np.concatenate(road), np.concatenate(season), names, offsets, seasons


def residuals(V, road, season, R, T, offsets, fn):
    """[road, season] median over pieces of core-minus-sides, minus the all-road median that season."""
    vals = fn(V)
    c = vals[:, np.abs(offsets) <= CORE_M].mean(1) - vals[:, np.abs(offsets) >= SIDE_M].mean(1)
    out = np.full((R, T), np.nan)
    for ri in range(R):
        for si in range(T):
            k = (road == ri) & (season == si)
            if k.sum() >= 2:
                out[ri, si] = np.median(c[k])
    return out - np.nanmedian(out, 0)


def month(ym):
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1


def season_months(s):
    y = int(s[:4]) * 12
    return (y + 1, y + 3) if s.endswith("dry") else (y + 9, y + 11)


def recorded_work(events):
    """(layer used, first month it rose, month it reached 90%) or None."""
    e = sorted(events, key=lambda r: r["ym"])
    km = float(e[0]["sanctioned_km"])
    for col in ("surface_km", "completed_km"):
        v = [float(r[col]) for r in e]
        m = [month(r["ym"]) for r in e]
        if max(v) - v[0] >= MIN_RISE * km:
            v0, vf = v[0], max(v)
            start = next(mm for mm, x in zip(m, v) if x > v0 + 0.05)
            end = next(mm for mm, x in zip(m, v) if x >= v0 + 0.9 * (vf - v0))
            return col, start, end
    return None


def z_step(a, seasons, start, end):
    """Change after vs before, in units of the road's own season-to-season spread; also the raw step."""
    steps, spreads = [], []
    for t in ("dry", "post"):
        b = [a[i] for i, s in enumerate(seasons) if s.endswith(t) and season_months(s)[1] < start and not np.isnan(a[i])]
        f = [a[i] for i, s in enumerate(seasons) if s.endswith(t) and season_months(s)[0] > end and not np.isnan(a[i])]
        if len(b) >= 1 and len(f) >= 1 and len(b) + len(f) >= 3:
            steps.append(np.mean(f) - np.mean(b))
            dev = np.concatenate([np.array(b) - np.mean(b), np.array(f) - np.mean(f)])
            sd = np.sqrt((dev ** 2).sum() / max(len(dev) - 2, 1))
            spreads.append(sd * np.sqrt(1 / len(b) + 1 / len(f)))
    if not steps:
        return np.nan, np.nan
    step = float(np.mean(steps))
    se = float(np.sqrt(np.sum(np.square(spreads))) / len(spreads))
    return step, step / max(se, 1e-4)


def event_study(A, seasons, work, k_max=4, n_boot=2000, seed=0):
    """Average over roads of the residual, lined up by seasons before (-) / after (+) the recorded work.

    Each road's own dry and post-monsoon levels are removed first (its mean over all seasons of that
    type), so only change over time is left. Returns {k: (mean, low, high)} with a 90% bootstrap band.
    """
    rows = []  # (road, k, value)
    for ri, w in work.items():
        if not w:
            continue
        _, start, end = w
        a = A[ri].copy()
        for t in ("dry", "post"):
            idx = [i for i, s in enumerate(seasons) if s.endswith(t)]
            a[idx] -= np.nanmean(a[idx])
        before = [i for i, s in enumerate(seasons) if season_months(s)[1] < start]
        after = [i for i, s in enumerate(seasons) if season_months(s)[0] > end]
        for j, i in enumerate(reversed(before)):
            rows.append((ri, -(j + 1), a[i]))
        for j, i in enumerate(after):
            rows.append((ri, j + 1, a[i]))
    rows = [r for r in rows if abs(r[1]) <= k_max and not np.isnan(r[2])]
    roads = sorted({r[0] for r in rows})
    by_road = {ri: [(k, v) for r_, k, v in rows if r_ == ri] for ri in roads}
    ks = [k for k in range(-k_max, k_max + 1) if k != 0]

    def means(sample):
        out = {}
        for k in ks:
            v = [val for ri in sample for kk, val in by_road[ri] if kk == k]
            out[k] = np.mean(v) if v else np.nan
        return out

    est = means(roads)
    rng = np.random.default_rng(seed)
    boots = [means(rng.choice(roads, len(roads))) for _ in range(n_boot)]
    return {k: (round(float(est[k]), 4), round(float(np.nanpercentile([b[k] for b in boots], 5)), 4),
                round(float(np.nanpercentile([b[k] for b in boots], 95)), 4),
                sum(1 for ri in roads if any(kk == k for kk, _ in by_road[ri]))) for k in ks}


def main(events_csv, matches_json, out_json, *profile_files):
    V, road, season, names, offsets, seasons = load_profiles(profile_files)
    R, T = len(names), len(seasons)
    ev = defaultdict(list)
    for r in csv.DictReader(open(events_csv, encoding="utf-8")):
        ev[r["road_name"]].append(r)
    matches = {r["road_name"]: r for r in json.load(open(matches_json)) if r["matched"]}
    work = {ri: recorded_work(ev[n]) for ri, n in enumerate(names)}
    first_m, last_m = season_months(seasons[0])[0], season_months(seasons[-1])[1]
    fake_dates = range(first_m + 12, last_m - 6, 3)

    summary, per_road = {}, {n: dict(road_name=n, block=matches.get(n, {}).get("block"),
                                     sanctioned_km=matches.get(n, {}).get("sanctioned_km")) for n in names}
    for mname, fn in MEASURES.items():
        A = residuals(V, road, season, R, T, offsets, fn)
        real, fake_work, fake_none = [], [], []
        for ri, n in enumerate(names):
            w = work[ri]
            if w:
                col, s, e = w
                step, z = z_step(A[ri], seasons, s, e)
                if not np.isnan(z):
                    real.append(z)
                for f in fake_dates:
                    if abs(f - s) >= GAP_MONTHS and abs(f - e) >= GAP_MONTHS:
                        _, zf = z_step(A[ri], seasons, f, f)
                        if not np.isnan(zf):
                            fake_work.append(zf)
                if mname == "soil index":
                    per_road[n].update(work_layer=col, work_from=f"{s // 12}-{s % 12 + 1:02d}",
                                       work_to=f"{e // 12}-{e % 12 + 1:02d}",
                                       soil_step=None if np.isnan(step) else round(step, 4),
                                       soil_z=None if np.isnan(z) else round(z, 2))
            else:
                for f in fake_dates:
                    _, zf = z_step(A[ri], seasons, f, f)
                    if not np.isnan(zf):
                        fake_none.append(zf)
                if mname == "soil index":
                    per_road[n].update(work_layer=None)
            if mname == "soil index":
                per_road[n]["soil_by_season"] = [None if np.isnan(x) else round(float(x), 4) for x in A[ri]]
        real, fake_work, fake_none = map(np.array, (real, fake_work, fake_none))
        es = event_study(A, seasons, work)
        summary[mname] = dict(
            event_study={str(k): dict(mean=m, low=lo, high=hi, roads=n) for k, (m, lo, hi, n) in es.items()},
            roads_tested=int(len(real)),
            share_darker_at_record_date=round(float(np.mean(real <= -Z_CHANGE)), 3) if len(real) else None,
            share_darker_at_made_up_dates_same_roads=round(float(np.mean(fake_work <= -Z_CHANGE)), 3) if len(fake_work) else None,
            share_darker_at_made_up_dates_no_work_roads=round(float(np.mean(fake_none <= -Z_CHANGE)), 3) if len(fake_none) else None,
            median_z_at_record_date=round(float(np.median(real)), 2) if len(real) else None,
        )
        s = summary[mname]
        print(f"{mname:11} roads {s['roads_tested']:2}  darker (z<=-2) at record date {s['share_darker_at_record_date']}"
              f"  | made-up dates: same roads {s['share_darker_at_made_up_dates_same_roads']}"
              f", no-work roads {s['share_darker_at_made_up_dates_no_work_roads']}  | median z {s['median_z_at_record_date']}")
        print("            seasons from work: " + "  ".join(f"{k:+d}:{m * 1000:+5.1f} [{lo * 1000:+.1f},{hi * 1000:+.1f}] n{n}"
                                                       for k, (m, lo, hi, n) in es.items()) + "  (x1000)")

    for r in per_road.values():
        z = r.get("soil_z")
        if r.get("work_layer") is None:
            r["reading"] = "no recorded work in 2017-2025"
        elif z is None:
            r["reading"] = "work recorded, but too few seasons before or after it to compare"
        elif z <= -Z_CHANGE:
            r["reading"] = "work recorded; images changed the expected way at that time"
        elif z >= Z_CHANGE:
            r["reading"] = "work recorded; images changed the other way"
        else:
            r["reading"] = "work recorded; no clear change in the images"
    json.dump(dict(seasons=seasons, measures=summary, z_threshold=Z_CHANGE, roads=list(per_road.values())),
              open(out_json, "w"), indent=1)
    counts = defaultdict(int)
    for r in per_road.values():
        counts[r["reading"]] += 1
    print("\nsoil-index reading per road:")
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {v:3}  {k}")
    print(f"-> {out_json}")


if __name__ == "__main__":
    main(*sys.argv[1:])
