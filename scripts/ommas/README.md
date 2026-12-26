# OMMAS downloader

Downloads the OMMAS **Layer Wise Length – Inprogress Road (Workwise)** report at road level, for any
state, district, year and month. No browser and no extra packages: plain Python 3.

OMMAS has moved to **https://pmgsy.dord.gov.in** and only answers Indian networks, so run this on a
computer in India.

```bash
python scripts/ommas/fetch_layerwise.py --list-districts 5
```
```bash
python scripts/ommas/fetch_layerwise.py --state 5 --state-name Bihar --district 62 --years 2017-2025 --month 12
```
```bash
python scripts/ommas/tidy_layerwise.py "data/ommas/raw/layerwise_s5_d62_*.csv" --out data/ommas/begusarai_layerwise_dec2017_2025.csv
```

## How it works

The report is a SQL Server Reporting Services (SSRS) report shown through
`/MvcReportViewer.aspx?_r=/PMGSYCitizen/LayerWiseLength&Level=2&State=..&District=..&Year=..&Month=..`.
Road rows only appear after clicking the state and then the district inside the report. The script
makes those clicks itself (SSRS "Drillthrough" postbacks), then downloads the table through the
viewer's own CSV export link. It waits 2 seconds between requests.

OMMAS block codes are the same as `BLOCK_ID` in the GeoSadak road lines, which helps matching.

## Notes on the data

- This report lists roads that were **in progress** in the chosen month, with the km of each layer
  done by then. A road drops out of later months once it is finished, so one month is a snapshot;
  several months together give a timeline.
- `status_now` is the road's status **today**, not in the report month.
