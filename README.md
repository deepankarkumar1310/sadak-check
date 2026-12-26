# Sadak Check

**Do PMGSY rural roads show up in satellite images the way the government's records say they should?**

Sadak Check compares the Pradhan Mantri Gram Sadak Yojana (PMGSY) records in OMMAS with free
Sentinel-2 satellite images, road by road and year by year. It is meant as a **triage tool**: it
points to roads worth a closer look on the ground. It cannot judge construction quality, and a road it
cannot see is not evidence of wrongdoing (trees, clouds, narrow roads and misplaced map lines all hide
real roads).

> Status: **milestone 1 (feasibility) done** on 12 roads in Begusarai district, Bihar. Results below.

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

## What this changes

- The question becomes "**was this road surfaced when the records say it was?**". Surfacing should make
  the strip darker in visible and infrared light; that needs a new measure.
- The OMMAS layer report, downloaded for December 2017–2025 (60 roads, 118 road-years in
  [`data/ommas/begusarai_layerwise_dec2017_2025.csv`](data/ommas/begusarai_layerwise_dec2017_2025.csv)),
  shows in which year each road's layers were laid. That is the ground truth to test the new measure against.
- Roads sanctioned 2019-20 onward are mostly upgrades (MRL), which makes them good surfacing test cases.

## Run it

```bash
pip install -r requirements.txt
python scripts/01_fetch_roads.py --state 5 --district 62 --out data/roads/begusarai.csv
python scripts/02_match_ommas.py data/ommas/begusarai_layerwise_dec2020.csv data/roads/begusarai.csv results/m1_matches.json
python scripts/03_timelines.py results/m1_matches.json results/m1_timelines.json
python scripts/04_summary.py results/m1_matches.json results/m1_timelines.json > results/m1_summary.md
```

Step 3 reads satellite images over the internet and takes a few minutes.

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
