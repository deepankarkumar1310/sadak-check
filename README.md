# Sadak Check

**Do PMGSY rural roads show up in satellite images the way the government's records say they should?**

Sadak Check compares the Pradhan Mantri Gram Sadak Yojana (PMGSY) records in OMMAS with free
Sentinel-2 satellite images, road by road and year by year. It is meant as a **triage tool**: it
points to roads worth a closer look on the ground. It cannot judge construction quality, and a road it
cannot see is not evidence of wrongdoing (trees, clouds, narrow roads and misplaced map lines all hide
real roads).

> Status: **milestone 2 done** (Begusarai district, Bihar: 100 roads in the records, 69 matched to the
> map). Main finding: free 10 m images show *where* these village roads run, but not *when* they were
> surfaced. Results below.

## How it works

1. **Records.** OMMAS "Layer Wise Length – In-progress Road (Workwise)" report: one row per road with
   sanction year, sanctioned length, and how many km of each layer (earthwork, sub-base, base, surface)
   were done by a chosen month.
2. **Road lines.** The PMGSY GeoSadak road network (open mirror on bharatlas), read straight from a
   Parquet file over HTTP. OMMAS roads are matched to lines by name, allowing for spelling differences
   and using tags like `(VR10)` / `(TRACK20)` that both sources share.
3. **Satellite timeline.** For each dry season (Feb–Apr) 2017–2025, a median of the clearest Sentinel-2
   scenes. Each road is cut into 200 m pieces, and each piece is compared with the land 50 m to either
   side. A road strip is less green than the fields beside it, so it stands out; seasons and crops affect
   both sides alike and cancel out.

## Milestone 1 results (Begusarai, 12 roads)

**Matching works.** 10 of 12 OMMAS roads matched a map line, and the matched map lengths are close to
the OMMAS lengths (e.g. 1.90 vs 1.871 km, 3.42 vs 3.485 km). The two misses are a 2000-01 road with no
similar name on the map and a "major rural link" (MRL) that joins several roads.

**Roads are visible.** Every matched road stands out from the land beside it in every year, typically in
60–100% of its 200 m pieces. Earlier tests on many roads gave the same picture: 71–81% of 656 village
roads in Bihar farmland stood out, against about 9% of lines moved 150 m off the road (no road there).
In forested Jharkhand the figure fell to 57%.

**But nothing "appears".** All 10 roads were already visible in 2017, the first year the free archive
covers. In these Gangetic plains PMGSY roads mostly follow tracks that already existed (the map names
even say `TRACK20`, `VR10`), and most were sanctioned in 2012–14. So the change to detect here is a
**dirt track being surfaced**, not a new road appearing. The current measure (greenness) does not show
that change.

Full table: [`results/m1_summary.md`](results/m1_summary.md).

## Milestone 2 results (Begusarai, 69 roads)

**Question.** When OMMAS says a road was surfaced, does the satellite image of that road change then?

**Records.** The OMMAS layer report for every month from January 2017 to December 2025 (108 reports).
Monthly reports catch roads that started and finished between two Decembers, so they cover **100
roads** instead of 60. Kept as one row per change: [`data/ommas/begusarai_layer_events.csv`](data/ommas/begusarai_layer_events.csv)
(380 rows). 69 of the 100 roads matched a map line, using the block code that OMMAS and the map share,
the `L0xx` road codes, and the names. Most of the 31 misses (23) are upgrades sanctioned in 2019-20 or
later, whose names do not match the older map lines.

**Images.** For each road, 200 m pieces, two seasons a year (dry Feb–Apr and post-monsoon late
Oct–Dec), 2017–2025: 21,222 cross-road profiles from 15 points between 50 m left and 50 m right of
the road line, in six bands. Five measures were tried, including a bare-soil index (earth and gravel are
bright in short-wave infrared; bitumen is dark).

**The test.** For each road, the change from the seasons before the recorded work to the seasons after
it, against that road's normal year-to-year spread. Then the same thing at made-up dates. If the
images could confirm surfacing, roads would look darker at the real dates much more often.

| measure | roads tested | darker at the recorded date | darker at made-up dates |
|---|---|---|---|
| bare-soil index | 32 | 16% (5 roads) | 7–10% |
| SWIR 1.6 µm | 32 | 6% | 3–10% |
| red | 32 | 9% | 4–9% |

**Result: the images cannot confirm or contradict the records, road by road.** 5 of 32 roads got
darker at the recorded date where 2–3 would by chance. A gap that small happens by luck about
1 time in 5 to 1 time in 20, and it is nowhere near enough to judge a single road. Lined up on the
work date and averaged over up to 46 roads, there is no clear step either. At most there is a slight
darkening two years later (about 0.002 in SWIR reflectance). That is about 25 times smaller than the
roughly 0.05 drop expected if a 3.75 m strip inside a 10 m pixel went from gravel to fresh bitumen.

![event study](results/m2_event_study.png)

**Why.** The road is narrower than a pixel. A single-lane PMGSY road is 3.75 m wide and a Sentinel-2
pixel is 10 m. What the images show is a faint band about 40 m wide: the road together with the houses,
trees and bare earth along it. That band is what made roads "visible" in milestone 1, and it hardly
changes when the 3.75 m strip in its middle is surfaced. New bitumen also greys under dust within months.
After the monsoon even the band nearly disappears.

![cross-road profile](results/m2_cross_profile.png)

**A note on the records.** 22 of the 100 roads show their *completed* length rising while the surface
column stays at 0 km throughout. All 22 were sanctioned in 2020-21 or later (PMGSY-III), so this looks
like how the report is filled in for that scheme, not anything about the roads. For these the test dates
the work by completed length.

Full table, road by road: [`results/m2_summary.md`](results/m2_summary.md).

## What this changes

- **Free 10 m images can answer "is there a road corridor here?" but not "was this road surfaced, and
  when?"** for single-lane village roads. Sadak Check should not claim to check surfacing with them.
- What they can still do at scale: flag roads where the records say a road exists but no corridor shows
  up at all. In milestone 1, 71–81% of real roads in Bihar farmland stood out, against about 9% of lines
  moved off the road.
- Checking surfacing needs sharper images (about 1–3 m), even for a sample of roads, or a ground check.
  The monthly records are ready to test any such source against.

## Run it

```bash
pip install -r requirements.txt
python scripts/01_fetch_roads.py --state 5 --district 62 --out data/roads/begusarai.csv
python scripts/02_match_ommas.py data/ommas/begusarai_layerwise_dec2020.csv data/roads/begusarai.csv results/m1_matches.json
python scripts/03_timelines.py results/m1_matches.json results/m1_timelines.json
python scripts/04_summary.py results/m1_matches.json results/m1_timelines.json > results/m1_summary.md
```

Step 3 reads satellite images over the internet and takes a few minutes.

Milestone 2:

```bash
python scripts/05_match_roads.py data/ommas/begusarai_layer_events.csv data/ommas/begusarai_blocks.csv data/roads/begusarai.csv results/m2_matches.json
python scripts/06_surface_timelines.py results/m2_matches.json results/m2_profiles.npz
python scripts/07_records_vs_images.py data/ommas/begusarai_layer_events.csv results/m2_matches.json results/m2_records_vs_images.json results/m2_profiles.npz
python scripts/08_report.py results/m2_records_vs_images.json data/ommas/begusarai_layer_events.csv results results/m2_profiles.npz
```

Step 6 reads about 1,240 road-seasons of images and takes over an hour.

To download OMMAS records for any district and year, see [`scripts/ommas/`](scripts/ommas/) (runs on a
computer in India; plain Python, no browser).

## Data and licences

| Data | Source | Licence |
|---|---|---|
| Road records | OMMAS, PMGSY (NRIDA), Layer Wise Length report, downloaded from pmgsy.dord.gov.in with `scripts/ommas/fetch_layerwise.py` | Government Open Data License – India |
| Road lines | PMGSY GeoSadak road network, via the bharatlas mirror | Government Open Data License – India |
| Satellite images | Copernicus Sentinel-2 L2A, via Earth Search (AWS open data) | Copernicus open licence |

`data/ommas/begusarai_layerwise_dec2020.csv` (used by milestone 1) was first typed from a screenshot;
it has since been checked against the official export and one typo fixed.

Code: MIT.
