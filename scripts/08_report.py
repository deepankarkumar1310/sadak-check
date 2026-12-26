"""Milestone 2 results page: two figures and a per-road table.

Usage: python scripts/08_report.py results/m2_records_vs_images.json data/ommas/begusarai_layer_events.csv \
         results results/m2_profiles.npz [more profile files]
Writes results/m2_event_study.png, results/m2_cross_profile.png and results/m2_summary.md.
"""
import csv
from collections import defaultdict
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, INK2, GRID, SERIES = "#191919", "#666666", "#e5e5e5", "#257de0"


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def event_study(res, out):
    panels = [("soil index", "Bare-soil index\n(SWIR16 - blue) / (SWIR16 + blue)"), ("swir16", "SWIR 1.6 µm reflectance")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), dpi=150)
    for ax, (key, label) in zip(axes, panels):
        es = res["measures"][key]["event_study"]
        ks = sorted(int(k) for k in es)
        m = np.array([es[str(k)]["mean"] for k in ks]) * 1000
        lo = np.array([es[str(k)]["low"] for k in ks]) * 1000
        hi = np.array([es[str(k)]["high"] for k in ks]) * 1000
        x = np.array([k if k < 0 else k - 1 for k in ks]) + 0.5  # leave no gap where the work happened
        ax.fill_between(x, lo, hi, color=SERIES, alpha=0.15, lw=0)
        ax.plot(x, m, color=SERIES, lw=2, marker="o", ms=5)
        ax.axhline(0, color=INK2, lw=1)
        ax.axvline(0, color=INK, lw=1, ls=(0, (3, 3)))
        style(ax)
        ax.set_xticks(x, [f"{k:+d}" for k in ks])
        ax.set_xlabel("seasons before (−) and after (+) the work recorded in OMMAS", color=INK2, fontsize=9)
        ax.set_title(label, color=INK, fontsize=10, loc="left")
        ax.set_ylabel("road minus sides, change ×1000", color=INK2, fontsize=9)
    lim = max(abs(np.array(ax.get_ylim())).max() for ax in axes)
    lim = max(lim, 12)
    for ax in axes:
        ax.set_ylim(-lim, lim)
        ax.annotate("work recorded", xy=(0, lim * 0.92), xytext=(0.25, lim * 0.92), color=INK, fontsize=8, va="center")
    n = max(v["roads"] for v in res["measures"]["soil index"]["event_study"].values())
    fig.suptitle(f"No clear step in the images when the records say a road was surfaced (up to {n} roads per point; "
                 "line = average, band = 90% range)",
                 color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def cross_profile(files, out):
    vals, seasons_all = [], None
    for f in files:
        d = np.load(f)
        s = np.array([str(x) for x in d["seasons"]])
        dry = np.isin(d["season"], np.where(np.char.endswith(s, "dry"))[0])
        vals.append(d["values"][dry][..., 2] / 10000)
        off = d["offsets"]
    v = np.concatenate(vals)
    mean = v.mean(0)
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
    ax.axvspan(-1.875, 1.875, color=INK2, alpha=0.12, lw=0)
    ax.axvspan(-5, 5, color=SERIES, alpha=0.06, lw=0)
    ax.plot(off, mean, color=SERIES, lw=2, marker="o", ms=4)
    style(ax)
    ax.set_xlabel("distance from the mapped road line (m)", color=INK2, fontsize=9)
    ax.set_ylabel("red reflectance, dry season", color=INK2, fontsize=9)
    top = mean.max()
    ax.annotate("3.75 m carriageway", xy=(0, mean.min() + 0.002), ha="center", color=INK, fontsize=8)
    ax.annotate("one 10 m pixel", xy=(5, top - 0.0015), xytext=(12, top - 0.0015), color=INK2, fontsize=8,
                va="center", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_title(f"The road shows up only as a faint band ~40 m wide ({len(v):,} piece-seasons)",
                 color=INK, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def records_only_completed(events_csv):
    """Roads whose 'completed' length rose while the surface-layer column stayed at 0 the whole time."""
    ev = defaultdict(list)
    for r in csv.DictReader(open(events_csv, encoding="utf-8")):
        ev[(r["block"], r["road_name"])].append(r)
    out = {}
    for (b, n), rows in ev.items():
        km = float(rows[0]["sanctioned_km"])
        if max(float(r["surface_km"]) for r in rows) == 0 and max(float(r["completed_km"]) for r in rows) >= 0.3 * km:
            out[n] = rows[0]["sanction_year"]
    return out, len(ev)


def summary_md(res, events_csv, out):
    only_completed, n_roads = records_only_completed(events_csv)
    m = res["measures"]
    L = ["# Milestone 2: do the images change when the records say a road was surfaced?", "",
         "Begusarai district, Bihar. OMMAS layer report for every month January 2017 - December 2025; "
         "Sentinel-2 dry-season (Feb-Apr) and post-monsoon (late Oct-Dec) medians 2017-2025.", "",
         "## The test, measure by measure", "",
         f"A road counts as \"darker\" when its road-minus-sides value fell by at least {res['z_threshold']:g} times its "
         "usual year-to-year spread. If the images could confirm surfacing, roads would look darker at the "
         "recorded date far more often than at made-up dates.", "",
         "| measure | roads tested | darker at the recorded date | darker at made-up dates (same roads) | darker at made-up dates (roads with no recorded work) |",
         "|---|---|---|---|---|"]
    for name, s in m.items():
        pct = lambda x: "-" if x is None else f"{x:.0%}"
        L.append(f"| {name} | {s['roads_tested']} | {pct(s['share_darker_at_record_date'])} | "
                 f"{pct(s['share_darker_at_made_up_dates_same_roads'])} | {pct(s['share_darker_at_made_up_dates_no_work_roads'])} |")
    L += ["", "![event study](m2_event_study.png)", "", "![cross-road profile](m2_cross_profile.png)", "",
          "## Road by road (bare-soil index)", "",
          "`z` is the change after vs before the recorded work, in units of that road's usual spread "
          "(negative = less bare soil, as expected after surfacing).", "",
          "| block | road | km | work recorded | layer used | z | reading |", "|---|---|---|---|---|---|---|"]
    for r in sorted(res["roads"], key=lambda r: (r["block"] or "", r["road_name"])):
        work = f"{r['work_from']} to {r['work_to']}" if r.get("work_layer") else "-"
        layer = {"surface_km": "surface", "completed_km": "completed"}.get(r.get("work_layer"), "-")
        z = "-" if r.get("soil_z") is None else f"{r['soil_z']:+.1f}"
        L.append(f"| {r['block']} | {r['road_name']} | {r['sanctioned_km']} | {work} | {layer} | {z} | {r['reading']} |")
    L += ["", "## A note on the records", "",
          f"{len(only_completed)} of the {n_roads} roads in the monthly reports show their completed length rising while "
          "the surface-layer column stays at 0 km throughout. All of them were sanctioned in "
          f"{min(only_completed.values())} or later (PMGSY-III upgrades), so this looks like how the report is "
          "filled in for that scheme rather than anything about the roads. For these roads the test uses the "
          "completed length to date the work.", ""]
    open(out, "w").write("\n".join(L))


def main(res_json, events_csv, out_dir, *profile_files):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    res = json.load(open(res_json))
    event_study(res, out / "m2_event_study.png")
    cross_profile(profile_files, out / "m2_cross_profile.png")
    summary_md(res, events_csv, out / "m2_summary.md")
    print("figures and summary ->", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
